from ashby.AshbyJobs import AshbyJobs
from lever.LeverJobs import LeverJobs
from greenhouse.GreenhouseJobs import GreenhouseJobs
from pathlib import Path
import asyncio
from util.dbmanager import get_db_connection
import re

async def setup_extra_table():
    async with get_db_connection() as cur:
        await cur.execute("""DROP TABLE IF EXISTS jobs2""")
        await cur.execute("""
            CREATE TABLE jobs2 (
                job_board job_boards,
                company_identifier TEXT,
                date_added DATE DEFAULT CURRENT_DATE,
                job_id text,
                job_title text,
                workplace_type text,
                requirements text,
                location text,
                location_city text,
                location_region text,
                location_country text,
                PRIMARY KEY (job_board,company_identifier,job_id,location)
            );
        """)

async def find_missing_jobs():
    async with get_db_connection() as cur:
        #If the job doesn't exist in our most recent one delete from prod
        await cur.execute("""
            Delete From jobs_data j
            Where Not Exists(
                Select 1 
                From jobs2 j2
                Where j2.job_id=j.job_id
                And j2.company_identifier=j.company_identifier
                And j2.job_board=j.job_board
                );""")
        #If the job exists in the previous one delete from temp
        await cur.execute("""
            Delete From jobs2 j2
            Where Exists(
                Select 1 
                From jobs_data j
                Where j.job_id=j2.job_id
                And j.company_identifier=j2.company_identifier
                And j.job_board=j2.job_board
                );
        """)
        await cur.execute("""
        Insert into jobs_data(job_board,company_identifier,job_id,job_title,requirements,workplace_type,date_added)
        Select Distinct j2.job_board, j2.company_identifier,j2.job_id,j2.job_title,j2.requirements,j2.workplace_type,j2.date_added
        From jobs2 j2                  
                          """)
        await cur.execute("""
        Alter table jobs2 Drop column job_title, Drop column requirements, Drop column workplace_type      
                          """)

async def save_missing_jobs():
    await setup_extra_table()
    await asyncio.gather(saveJobsInternal(AshbyJobs(),"ashbyhq"),saveJobsInternal(LeverJobs(),"lever"),saveJobsInternal(GreenhouseJobs(),"greenhouse"))
    await find_missing_jobs()
    
async def saveJobsInternal(retriever,board,):
    columns=retriever.get_columns()
    company_identifiers=[]
    async with get_db_connection() as cur:
        company_identifiers= await cur.fetch("""
        Select company_identifier
        From companies
        Where job_board=$1
        """,board)
        
        company_identifiers = [company_identifier['company_identifier'] for company_identifier in company_identifiers]
        output_jobs=[]
        columns_to_check=["job_title","workplace_type","location"]
        workplace_types=["REMOTE","HYBRID","ONSITE"]

        async for j in retriever.getJobs(company_identifiers):

            for workplace_type in workplace_types:
                adjustment=None
                for column_to_check in columns_to_check:
                    if column_to_check in columns and workplace_type in j[column_to_check].upper().replace("-", ""):
                        adjustment=workplace_type
                        break
                if adjustment:
                    j["workplace_type"]=adjustment
                    break

            if "location" in columns:
                locations=j["location"].upper()
                for location in re.split(r'\bOR\b|[^\w\s,\-\(\)]+', locations):
                # We split on anything that is NOT a word, space, comma, hyphen, or parenthesis.
                # Adding [^\w\s,-()]+ ensures we only break on things like ; / : etc.
                    temp={i:j[i] for i in columns}
                    temp["location"]=location.strip()
                    output_jobs.append(tuple(temp[i] for i in columns))
            else:
                output_jobs.append(tuple(j[i] for i in columns))

            if len(output_jobs)>100:
                await cur.copy_records_to_table('jobs2', records=output_jobs,columns=columns)
                output_jobs=[]

        await cur.copy_records_to_table('jobs2', records=output_jobs,columns=columns)

if __name__=="__main__":
    asyncio.run(save_missing_jobs())