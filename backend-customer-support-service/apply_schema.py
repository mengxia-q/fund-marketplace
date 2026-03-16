import asyncio
import psycopg
from psycopg.rows import dict_row

# Connection string from config
DSN = "postgresql://postgres:123456789@192.168.12.166:5432/financial_agent_db"
SCHEMA_FILE = "../sql-script/postgres-schema.sql"

async def main():
    print(f"Connecting to {DSN}...")
    try:
        conn = await psycopg.AsyncConnection.connect(DSN, autocommit=True)
        async with conn:
            async with conn.cursor() as cur:
                # Read SQL file
                print(f"Reading schema from {SCHEMA_FILE}...")
                with open(SCHEMA_FILE, "r") as f:
                    sql = f.read()
                
                # Execute SQL
                print("Executing schema...")
                await cur.execute(sql)
                print("Schema executed successfully.")
                
                # Verify tables
                print("Verifying tables...")
                await cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name IN ('sessions', 'chat_history');
                """)
                rows = await cur.fetchall()
                found_tables = [row[0] for row in rows]
                print(f"Found tables: {found_tables}")
                
                if "sessions" in found_tables and "chat_history" in found_tables:
                    print("SUCCESS: All tables created.")
                else:
                    print("ERROR: Some tables are missing.")
                    
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    asyncio.run(main())
