# app/main.py
from dotenv import load_dotenv

# Load environment variables from .env file before anything else
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.lifespan import lifespan
from app.core.config import settings
from app.api.query_routes import router as agent_router
from app.api.upload_routes import router as upload_router

from app.api.session_routes import router as session_router

from app.api.history_routes import router as history_router
from app.api.user_routes import router as user_router
from app.api.assist_routes import router as assist_router

from app.middleware import log_middleware

# Create FastAPI app with shared lifespan state (LLM + agent)
app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.middleware("http")(log_middleware)

# CORS configuration
# CORS configuration - handled by Gateway
# origins = [
#     "http://localhost:3000",  # Next.js frontend
#     "http://127.0.0.1:3000",
# ]

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # Allow all origins for debugging
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# Mount API routers
# Note: The frontend must call /api/v1/chat/stream
app.include_router(agent_router, prefix="/api/v1")
app.include_router(upload_router, prefix="/api/v1")
app.include_router(session_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(assist_router, prefix="/api/v1")

# Dev entrypoint
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)