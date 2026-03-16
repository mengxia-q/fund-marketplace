import asyncio
import importlib
from importlib import metadata
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import psycopg
from psycopg.rows import dict_row
from app.core.config import settings

DSN = settings.postgres_db_url  # e.g. postgresql://user:pass@host:5432/db

async def main():
    # Print installed versions to rule out import skew
    try:
        lg_ver = metadata.version("langgraph")
    except metadata.PackageNotFoundError:
        lg_ver = "NOT INSTALLED"
    try:
        lgpg_ver = metadata.version("langgraph-checkpoint-postgres")
    except metadata.PackageNotFoundError:
        lgpg_ver = "NOT INSTALLED"
    print(f"langgraph version: {lg_ver}")
    print(f"langgraph-checkpoint-postgres version: {lgpg_ver}")

    m1 = importlib.import_module("langgraph")
    m2 = importlib.import_module("langgraph.checkpoint.postgres.aio")
    print(f"langgraph module file: {getattr(m1, '__file__', 'N/A')}")
    print(f"checkpointer module file: {getattr(m2, '__file__', 'N/A')}")

    # Setup using the same DSN used at runtime
    print("Running LangGraph Postgres checkpointer setup() ...")
    async with AsyncPostgresSaver.from_conn_string(DSN) as checkpointer:
        await checkpointer.setup()
    print("LangGraph checkpointer tables set up successfully.")

    # Verify required tables (await connect, then use async context)
    conn = await psycopg.AsyncConnection.connect(
        DSN, autocommit=True, row_factory=dict_row
    )
    async with conn:
        async with conn.cursor() as cur:
            print("\nChecking for created tables...")
            await cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = current_schema()
                  AND table_name IN (
                      'checkpoints',
                      'checkpoint_blobs',
                      'checkpoint_writes',
                      'checkpoint_migrations'
                  )
                ORDER BY table_name;
                """
            )
            rows = await cur.fetchall()
            if not rows:
                print("No checkpoint tables found in current schema()!")
            else:
                print("Found checkpoint tables:")
                for row in rows:
                    print(f"- {row['table_name']}")

            await cur.execute(
                """
                SELECT
                  to_regclass(current_schema() || '.checkpoints')  AS checkpoints,
                  to_regclass(current_schema() || '.checkpoint_blobs') AS checkpoint_blobs,
                  to_regclass(current_schema() || '.checkpoint_writes') AS checkpoint_writes,
                  to_regclass(current_schema() || '.checkpoint_migrations') AS checkpoint_migrations
                """
            )
            exists = await cur.fetchone()
            print("\nExistence check (NULL means missing):")
            for k, v in exists.items():
                print(f"- {k}: {v}")

if __name__ == "__main__":
    asyncio.run(main())
