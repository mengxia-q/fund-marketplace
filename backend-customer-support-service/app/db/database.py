import asyncpg
from app.core.config import settings
from loguru import logger

class Database:
    pool: asyncpg.Pool = None

    async def connect(self):
        logger.info(f"Connecting to database: {settings.DB_URL}")
        self.pool = await asyncpg.create_pool(dsn=settings.DB_URL)
        logger.info("Database connected.")

    async def disconnect(self):
        if self.pool:
            await self.pool.close()
            logger.info("Database disconnected.")

    async def fetch_one(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def fetch_all(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)

    async def execute(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)

db = Database()
