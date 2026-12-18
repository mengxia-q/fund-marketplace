
import os
import shutil
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from loguru import logger
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

from app.core.config import settings # Import settings
from app.core.auth import Principal, require_authority
from datetime import datetime, timezone
from typing import Literal

from app.core.rag_access import AUDIENCES, STATUS_APPROVED, STATUS_PENDING, STATUS_REJECTED, customer_filter
from app.core.vector_store import (get_vector_store, get_all_documents_metadata, clear_vector_store, delete_document,
                                   safe_document_name, set_document_review, get_document_chunks)
from app.tools.tools import get_reranker_model

router = APIRouter(tags=["RAG"])

# Optional header of a TXT document: "Key: value" lines up to the first blank line. These become
# chunk metadata, so citations can name the document's title, fund and date.
HEADER_KEYS = {"title": "title", "fund code": "fund_code", "as of": "as_of", "publisher": "publisher"}


def document_header(text: str) -> dict:
    meta = {}
    for line in text.lstrip().splitlines():
        if not line.strip():
            break
        key, sep, value = line.partition(":")
        if not sep or key.strip().lower() not in HEADER_KEYS:
            break
        meta[HEADER_KEYS[key.strip().lower()]] = value.strip()
    return meta

# Knowledge-base management is an admin operation, gated by the platform's rag:* permissions.
MAX_UPLOAD_BYTES = 20 * 1024 * 1024

# Define the path for storing uploaded documents using settings
UPLOAD_DIR = settings.upload_dir


@router.post("/reports/upload", summary="Upload and process a document for RAG")
async def upload_report(file: UploadFile = File(...),
                        audience: str = Form(..., description="Who may read it: public, customer or internal"),
                        principal: Principal = Depends(require_authority("rag:upload"))):
    """
    Accepts a file upload (PDF or TXT), processes it, and adds it to the vector store.
    If a document with the same name already exists, it will be replaced.
    The audience is required: it decides whether the customer chat can retrieve the document.
    """
    logger.info(f"Received file upload: {file.filename!r} (audience={audience!r}, by {principal.username})")
    if audience not in AUDIENCES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"audience must be one of {', '.join(AUDIENCES)}")

    # Validate before touching anything: a plain file name with a supported type and size.
    try:
        filename = safe_document_name(file.filename or "")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if not filename.lower().endswith((".pdf", ".txt")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Unsupported file type. Please upload a PDF or TXT file.")
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"File is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    file.filename = filename

    # Ensure the upload directory exists
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    file_path = os.path.join(UPLOAD_DIR, filename)

    try:
        # Before saving the new file, check for and deleting existing document
        # with the same source name (both from Qdrant and physical file).
        logger.info(f"Checking for and deleting existing document with source: {file.filename}")
        # Call delete_document to remove old Qdrant entry and physical file if they exist
        # We wrap this in a try-except because delete_document might raise an exception
        # if the collection doesn't exist or other Qdrant issues, but we still want to proceed
        # with the upload of the new file.
        try:
            await delete_document(file.filename)
        except Exception as e:
            logger.warning(f"Attempted to delete existing document '{file.filename}' but encountered an error: {e}. Proceeding with upload.")

        # Save the newly uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.success(f"File saved to: {file_path}")

        # Determine the loader based on file extension
        if file.filename.lower().endswith(".pdf"):
            loader = PyPDFLoader(file_path)
        elif file.filename.lower().endswith(".txt"):
            loader = TextLoader(file_path, encoding="utf-8")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type. Please upload a PDF or TXT file."
            )

        # Load and split the document
        logger.info("Loading and splitting document...")
        documents = loader.load()
        header = document_header(documents[0].page_content) if filename.lower().endswith(".txt") and documents else {}
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200, add_start_index=True)
        chunks = text_splitter.split_documents(documents)
        logger.info(f"Document split into {len(chunks)} chunks.")

        # Pre-process chunks to clean up source metadata
        for chunk in chunks:
            if "source" in chunk.metadata:
                # Extract only the filename from the full path
                chunk.metadata["source"] = os.path.basename(chunk.metadata["source"])
            chunk.metadata.update(header)
            chunk.metadata["audience"] = audience
            chunk.metadata["uploaded_by"] = principal.username
            chunk.metadata["uploaded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            # Not retrievable by customers until a reviewer approves it.
            chunk.metadata["status"] = STATUS_PENDING
        logger.info("Extracted only filename for chunk sources.")

        # Get the vector store and add the chunks
        logger.info("Adding document chunks to vector store...")
        vector_store = get_vector_store()
        vector_store.add_documents(chunks)
        logger.success(f"Document '{file.filename}' successfully processed and indexed.")
        
        return {"message": f"File '{file.filename}' processed and indexed successfully. It is pending review.",
                "status": STATUS_PENDING}
    
    except Exception as e:
        logger.error(f"Failed to process and index file: {e}")
        # If an error occurs during processing, we should clean up the newly saved file
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Cleaned up newly saved file due to processing error: {file_path}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process and index file: {e}"
        )

@router.get("/reports", summary="List all indexed documents",
            dependencies=[Depends(require_authority("rag:view"))])
async def list_reports():
    """
    Returns a list of metadata for all unique documents in the vector store.
    """
    try:
        metadata = await get_all_documents_metadata()
        return {"documents": metadata}
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list documents."
        )

@router.delete("/reports", summary="Clear all indexed documents",
               dependencies=[Depends(require_authority("rag:delete"))])
async def clear_reports():
    """
    Clears the entire vector store, deleting all indexed documents.
    """
    try:
        await clear_vector_store()
        return {"message": "All documents have been cleared from the vector store."}
    except Exception as e:
        logger.error(f"Failed to clear documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear documents."
        )


@router.delete("/reports/{source:path}", summary="Delete a specific indexed document",
               dependencies=[Depends(require_authority("rag:delete"))])
async def delete_report(source: str):
    """
    Deletes all chunks associated with a specific source document from the vector store.
    """
    try:
        safe_document_name(source)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    try:
        # The source path is URL-encoded by the frontend, and FastAPI decodes it automatically.
        await delete_document(source)
        return {"message": f"Document with source '{source}' has been successfully deleted."}
    except Exception as e:
        logger.error(f"Failed to delete document with source {source}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {e}"
        )


@router.get("/reports/{source:path}/content", summary="Read a document's indexed text (for review)",
            dependencies=[Depends(require_authority("rag:view"))])
async def report_content(source: str):
    try:
        safe_document_name(source)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    chunks = await get_document_chunks(source)
    if not chunks:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No document named {source!r}")
    return {"source": source, "chunks": chunks, "total": len(chunks)}


class ReviewRequest(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = ""


@router.post("/reports/{source:path}/review", summary="Approve or reject a pending document")
async def review_report(source: str, request: ReviewRequest,
                        principal: Principal = Depends(require_authority("rag:approve"))):
    """Approval makes the document retrievable in the customer chat (if its audience allows it);
    rejection keeps it out. With four-eyes review on, the uploader cannot review their own upload."""
    try:
        safe_document_name(source)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    docs = {d.get("source"): d for d in await get_all_documents_metadata()}
    doc = docs.get(source)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No document named {source!r}")
    if settings.rag_require_second_reviewer and doc.get("uploaded_by") == principal.username:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="A document must be reviewed by someone other than its uploader")
    new_status = STATUS_APPROVED if request.decision == "approve" else STATUS_REJECTED
    review = {"status": new_status, "reviewed_by": principal.username,
              "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "review_note": request.note.strip()[:500]}
    await set_document_review(source, review)
    logger.info(f"Document {source!r} {new_status} by {principal.username}")
    return {"source": source, **review}


class VectorSearchRequest(BaseModel):
    query: str
    rerank: bool = False
    # True: search only what the customer chat may retrieve (approved public/customer documents).
    customer_view: bool = False


@router.post("/reports/search", summary="Perform a vector similarity search on indexed documents",
             dependencies=[Depends(require_authority("rag:search"))])
async def search_reports(request: VectorSearchRequest):
    """
    Performs a vector similarity search against the indexed documents in the Qdrant store.
    Returns the most relevant document chunks based on the query.
    Includes an optional re-ranking step to improve relevance.
    """
    try:
        if request.customer_view:
            # Exactly what the customer chat retrieves: same candidate searches, re-ranking and top 4.
            from app.tools.tools import rank_customer_passages
            ranked = await rank_customer_passages(request.query)
            return {"results": [{"page_content": d.page_content, "metadata": d.metadata, "score": float(s)}
                                for d, s in ranked], "same_as_chat": True}

        vector_store = get_vector_store()

        if not request.rerank:
            # Standard similarity search
            logger.info(f"Performing standard similarity search for query: '{request.query}'")
            results = vector_store.similarity_search_with_score(
                request.query, k=5, filter=customer_filter() if request.customer_view else None)
            
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    "page_content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": score
                })
            
            return {"results": formatted_results}
        else:
            # Similarity search with re-ranking
            logger.info(f"Performing similarity search with re-ranking for query: '{request.query}'")
            
            # 1. Retrieve more documents initially for re-ranking
            initial_docs = vector_store.similarity_search(
                request.query, k=10, filter=customer_filter() if request.customer_view else None)
            
            if not initial_docs:
                return {"results": []}
            
            # 2. Prepare documents for re-ranking
            passages = [doc.page_content for doc in initial_docs]
            
            # 3. Get the re-ranker model
            reranker = get_reranker_model()
            
            # 4. Create pairs of (query, passage) for the re-ranker
            sentence_pairs = [[request.query, passage] for passage in passages]
            
            # 5. Score the pairs
            scores = reranker.predict(sentence_pairs)
            
            # 6. Combine documents with their new scores and sort
            scored_docs = sorted(zip(initial_docs, scores), key=lambda x: x[1], reverse=True)
            
            # 7. Select top results (e.g., top 5) and format them
            formatted_results = []
            for doc, score in scored_docs[:5]:
                formatted_results.append({
                    "page_content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": float(score) # score is numpy.float32, cast to float
                })
            
            return {"results": formatted_results}

    except Exception as e:
        logger.error(f"Failed to perform vector search for query '{request.query}': {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to perform vector search: {e}"
        )
