import os
import asyncpg
from pgvector.asyncpg import register_vector
from dotenv import load_dotenv
from contextlib import asynccontextmanager
load_dotenv()

# This variable will hold our pool once initialized
_pool = None
_conns_alive=0

async def get_pool():
    global _pool
    global _conns_alive
    if _pool is None:
        # Initialize the pool only once
        async def init_connection(conn):
            await register_vector(conn)
        _pool = await asyncpg.create_pool(
            user=os.environ.get('DB_Username'),
            password=os.environ.get('DB_Password'),
            database='auto_applier',
            host=os.environ.get("DB_Host"),
            init=init_connection
        )
    _conns_alive+=1
    return _pool

async def close_pool():
    global _conns_alive
    global _pool
    if _pool:
        _conns_alive-=1
        if _conns_alive==0:
            print("Closing DB pool")
            await _pool.close()
            _pool = None

@asynccontextmanager
async def get_db_connection():
    pool = await get_pool()
    try:
        async with pool.acquire() as conn:
            yield conn
    finally:
        await close_pool()