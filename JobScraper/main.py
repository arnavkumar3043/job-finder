"""
pipeline is as follows
1) Save Missing Jobs generates us a table of only the jobs we don't already have ->done
2) add this to the job_data one as we have everything we need for the PK. ->done
3) For the ones that we have the location for: Parse the location and then add it to jobs table
and a temp table which contains the last batch of location processes. ->done
4) Go to jobs_data table where description and requirements vector is None do:
get_additional_data for each one and put the additional data in its required location
5) Run 3 again
6) Do vector embedding for everything in the jobs_data table
"""
from save_missing_jobs import save_missing_jobs
from JobScraper.get_locations import get_locations
from JobScraper.get_additional_job_info import get_additonal_jobs_info
from util.dbmanager import get_db_connection
import asyncio

async def get_table_update():
    async with get_db_connection() as cur:
        locations= await cur.fetch("""
        Select Distinct location
        From jobs2 j2
        Where j2.location_country is null and j2.location is not null
        Limit 1000
        """)
        locations = [row["location"] for row in locations]
        processed_locations=await get_locations(locations)
        insertions=[]
        if processed_locations:
            for i in range(0,len(locations)):
                insertions.append((locations[i],processed_locations[i]["city"],processed_locations[i]["region"],processed_locations[i]["country"]))
        return insertions
    
async def find_num_locations_to_be_processed():
    async with get_db_connection() as cur:
        count= await cur.fetch("""
            Select Count(Distinct location)
            From jobs2 j2
            Where j2.location_country is null and j2.location is not null
            """)
        count=count[0][0]
        print(f"There are {count} locations to process")
    return count

async def run_update_queries(insertions):
    async with get_db_connection() as cur:
        query = """
        Update jobs2 
        Set  location_city=$2, location_region=$3, location_country=$4
        Where location=$1
        """
        await cur.executemany(query, insertions)
        await cur.copy_records_to_table(
        'temp_location', 
        records=insertions
    )
        await cur.execute("""
            INSERT INTO jobs_location (job_board, company_identifier, job_id,location_city,location_region,location_country)
            SELECT Distinct job_board, company_identifier, job_id,location_city,location_region,location_country
            FROM jobs2
            Where location_country is not null
            ON CONFLICT DO NOTHING
        """)   
        await cur.execute("""
            Delete FROM jobs2
            Where location_country is not null
        """)   

async def save_locations():
        count=await find_num_locations_to_be_processed()
        for i in range(0,count//1000+1):
            insertions=await get_table_update()
            await run_update_queries(insertions)

async def main():
    async with get_db_connection() as cur:
        await save_missing_jobs()
        await cur.execute("""
        DROP TABLE IF EXISTS temp_location;
        CREATE TABLE temp_location (
        location TEXT, 
        location_city TEXT, 
        location_region TEXT, 
        location_country TEXT);""")

        await cur.execute("""
            DELETE FROM jobs_location j
            WHERE j.location_region = ''
            AND EXISTS (
                SELECT 1
                FROM jobs_location j2
                WHERE j2.job_board = j.job_board
                AND j2.company_identifier = j.company_identifier
                AND j2.job_id = j.job_id
                AND j2.location_country = j.location_country
                AND j2.location_region <> ''
            )
        """)

        await cur.execute("""
            DELETE FROM jobs_location j
            WHERE j.location_city = ''
            AND EXISTS (
                SELECT 1
                FROM jobs_location j2
                WHERE j2.job_board = j.job_board
                AND j2.company_identifier = j.company_identifier
                AND j2.job_id = j.job_id
                AND j2.location_region = j.location_region
                AND j2.location_city <> ''
            )
        """)

        await save_locations()
        await get_additonal_jobs_info()
        
if __name__=="__main__":
    asyncio.run(main())
