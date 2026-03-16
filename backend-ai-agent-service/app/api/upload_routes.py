
import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from loguru import logger
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

from app.core.config import settings # Import settings
from app.core.vector_store import get_vector_store, get_all_documents_metadata, clear_vector_store, delete_document
from app.tools.tools import get_reranker_model

router = APIRouter(tags=["RAG"])

# Define the path for storing uploaded documents using settings
UPLOAD_DIR = settings.upload_dir


@router.post("/reports/upload", summary="Upload and process a document for RAG")
async def upload_report(file: UploadFile = File(...)):
    """
    Accepts a file upload (PDF or TXT), processes it, and adds it to the vector store.
    If a document with the same name already exists, it will be replaced.
    """
    logger.info(f"Received file upload: {file.filename}")

    # Ensure the upload directory exists
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    file_path = os.path.join(UPLOAD_DIR, file.filename)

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
            loader = TextLoader(file_path)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type. Please upload a PDF or TXT file."
            )

        # Load and split the document
        logger.info("Loading and splitting document...")
        documents = loader.load()
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = text_splitter.split_documents(documents)
        logger.info(f"Document split into {len(chunks)} chunks.")

        # Pre-process chunks to clean up source metadata
        for chunk in chunks:
            if "source" in chunk.metadata:
                # Extract only the filename from the full path
                chunk.metadata["source"] = os.path.basename(chunk.metadata["source"])
        logger.info("Extracted only filename for chunk sources.")

        # Get the vector store and add the chunks
        logger.info("Adding document chunks to vector store...")
        vector_store = get_vector_store()
        vector_store.add_documents(chunks)
        logger.success(f"Document '{file.filename}' successfully processed and indexed.")
        
        return {"message": f"File '{file.filename}' processed and indexed successfully."}
    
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

@router.get("/reports", summary="List all indexed documents")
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

@router.delete("/reports", summary="Clear all indexed documents")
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


@router.delete("/reports/{source:path}", summary="Delete a specific indexed document")
async def delete_report(source: str):
    """
    Deletes all chunks associated with a specific source document from the vector store.
    """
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


class VectorSearchRequest(BaseModel):
    query: str
    rerank: bool = False


@router.post("/reports/search", summary="Perform a vector similarity search on indexed documents")
async def search_reports(request: VectorSearchRequest):
    """
    Performs a vector similarity search against the indexed documents in the Qdrant store.
    Returns the most relevant document chunks based on the query.
    Includes an optional re-ranking step to improve relevance.
    """
    try:
        vector_store = get_vector_store()

        if not request.rerank:
            # Standard similarity search
            logger.info(f"Performing standard similarity search for query: '{request.query}'")
            results = vector_store.similarity_search_with_score(request.query, k=5)
            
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
            initial_docs = vector_store.similarity_search(request.query, k=10)
            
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
