from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.db.database import db
from app.services.kafka_consumer import kafka_consumer
from app.api.routes import router, ws_router
from loguru import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up...")
    await db.connect()
    await kafka_consumer.start()
    yield
    # Shutdown
    logger.info("Shutting down...")
    await kafka_consumer.stop()
    await db.disconnect()

app = FastAPI(
    title="Customer Support Service",
    version="0.1.0",
    lifespan=lifespan
)

# CORS
# CORS - Disabled because Gateway handles it
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# Routes
app.include_router(router, prefix="/api/support")
app.include_router(ws_router) # No prefix for WebSockets to match Gateway config

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
