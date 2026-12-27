import asyncpg
import os
import csv
from pathlib import Path
from dotenv import load_dotenv
from MLModels.VectorEmbedder import VectorEmbedder
from util.dbmanager import get_db_connection
import asyncio
load_dotenv()

# Database connection parameters
# Update 'your_password' with the password you set during installation
db_params = {
    "dbname": "postgres",
    "user": os.getenv("DB_Username"),
    "password": os.getenv("DB_Password"),
    "host": "localhost",
    "port": "5432"
}

async def create_autoapplier_db():
        # 1. Connect to default 'postgres' db to create new one
    conn = await asyncpg.connect(
            user=os.getenv("DB_Username"),
            password=os.getenv("DB_Password"),
            host=os.getenv("DB_Host"),
            database='postgres',  # Always connect to default first
        )
    
    db_name = "auto_applier"
    
    # 2. Execute DDL commands
    # Note: asyncpg doesn't use the same sql.Identifier helper as psycopg2,
    # so we use a safe f-string approach for the DB name since it's hardcoded.
    await conn.execute(f"DROP DATABASE IF EXISTS {db_name}")
    await conn.execute(f"CREATE DATABASE {db_name}")
    await conn.close()
    print(f"Database '{db_name}' created successfully.")

    conn = await asyncpg.connect(
        user=os.getenv("DB_Username"),
        password=os.getenv("DB_Password"),
        host=os.getenv("DB_Host"),
        database='auto_applier',  # Always connect to default first
    )
    await conn.execute("""
    CREATE EXTENSION IF NOT EXISTS vector;
    """)
    await conn.close()

async def create_enums(cur):
    await cur.execute("CREATE TYPE job_boards AS ENUM ('lever', 'ashbyhq','greenhouse');")
    await cur.execute("CREATE TYPE seniorities AS ENUM ('intern','junior','intermediate','senior','manager');")

    await cur.execute("""       
        CREATE TABLE job_categories(
        id SERIAL PRIMARY KEY,
        category TEXT not null,
        embedding VECTOR(768) not null
    );
    """)
    await cur.execute("""       
        CREATE TABLE seniority_categories(
        id SERIAL PRIMARY KEY,
        category seniorities not null,
        embedding VECTOR(768) not null
    );
    """)
async def create_locations_cache(cur):
    await cur.execute("""
    CREATE TABLE cached_locations(
        text TEXT,
        city TEXT,
        region TEXT,
        country TEXT NOT NULL,
        PRIMARY KEY (text)
    );""")
    await cur.execute("""
        INSERT INTO cached_locations 
        VALUES 
            ('', '', '', ''),
            ('EUROPEAN UNION', '', '', 'EUROPEAN UNION');
    """)
    await cur.execute("""
    CREATE TABLE bad_words(
        text TEXT,
        valid BOOLEAN DEFAULT FALSE NOT NULL,
        PRIMARY KEY (text)
    );
    """)
    words = ["OR", "REMOTE", "TIER", "OFFICE", "ONSITE", "HYBRID", "METRO", "AREA"]
    await cur.copy_records_to_table(
        'bad_words',
        records=[(word,True) for word in words],
    )

async def create_jobs(cur):
    await cur.execute("""
        CREATE TABLE companies (
            job_board job_boards,
            company_identifier TEXT,
            PRIMARY KEY (job_board,company_identifier)
        );
        """)

    await cur.execute("""
        CREATE TABLE jobs_data (
            job_board job_boards,
            company_identifier TEXT,
            job_id text,
            date_added DATE DEFAULT CURRENT_DATE,
            workplace_type text,
            seniority_id Integer,
            category_id Integer,
            job_title text,
            requirements text,
            requirements_vector VECTOR(768),
            PRIMARY KEY (job_board,company_identifier,job_id),
            Foreign Key (seniority_id) REFERENCES seniority_categories(id),
            Foreign Key (category_id) REFERENCES job_categories(id),
            FOREIGN KEY (job_board,company_identifier) References companies(job_board,company_identifier) ON DELETE CASCADE 
        );
    """)
    
    await cur.execute("""
        CREATE TABLE jobs_location(
            job_board job_boards,
            company_identifier TEXT,
            job_id text,
            location_city text,
            location_region text,
            location_country text,
            PRIMARY KEY (job_board,company_identifier,job_id,location_country,location_region,location_city),
            FOREIGN KEY (job_board,company_identifier,job_id) References jobs_data(job_board,company_identifier,job_id) ON DELETE CASCADE 
        );
    """)


async def setup_database():
    await create_autoapplier_db()
    async with get_db_connection() as cur:
        await create_enums(cur)
        await create_locations_cache(cur)
        await create_jobs(cur)
        await add_job_description(cur)

async def add_job_description(cur):
    embedder=VectorEmbedder()
    data_to_insert=[]
    """
    filename = Path(__file__).resolve().parent / 'All_Occupations.csv'
    with open(filename, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        for row in reader:
            if row[2]!="Occupation":
                data_to_insert.append((row[2],embedder.text_to_embedding(row[2])))
    """
    filename = Path(__file__).resolve().parent / 'summarized_occupations.csv'
    with open(filename, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        for row in reader:
            if row[0]!="Categories":
                data_to_insert.append((row[0],embedder.text_to_embedding(row[0])))
    await cur.copy_records_to_table(
    'job_categories',
    records=data_to_insert,
    columns=['category', 'embedding']
)
    seniority_embedding=[]
    for level in ['intern','junior','intermediate','senior','manager']:
        seniority_embedding.append((level,embedder.text_to_embedding(level)))

    await cur.copy_records_to_table(
    'seniority_categories',
    records=seniority_embedding,
    columns=['category', 'embedding']
)

if __name__ == "__main__":
    asyncio.run(setup_database())