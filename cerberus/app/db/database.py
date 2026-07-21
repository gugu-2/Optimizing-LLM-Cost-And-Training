import os
import asyncpg
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# We use the Cerberus postgres container
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://cerberus:cerberus_password@localhost:5432/cerberus_db")

class Database:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self):
        if not self.pool:
            try:
                self.pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=10)
                print("[DATABASE] Connected to PostgreSQL successfully.")
            except Exception as e:
                print(f"[DATABASE] Connection failed: {e}")
                self.pool = None

    async def disconnect(self):
        if self.pool:
            await self.pool.close()
            self.pool = None
            print("[DATABASE] PostgreSQL connection closed.")

    async def execute(self, query: str, *args):
        if not self.pool:
            return None
        async with self.pool.acquire() as connection:
            return await connection.execute(query, *args)

    async def fetch(self, query: str, *args):
        if not self.pool:
            return []
        async with self.pool.acquire() as connection:
            return await connection.fetch(query, *args)

    async def fetchrow(self, query: str, *args):
        if not self.pool:
            return None
        async with self.pool.acquire() as connection:
            return await connection.fetchrow(query, *args)

db = Database()
