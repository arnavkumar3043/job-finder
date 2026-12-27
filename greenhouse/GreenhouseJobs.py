import asyncio
from pathlib import Path
from util.HTTPClient import HTTPClient
from datetime import datetime

class GreenhouseJobs(HTTPClient):
    def __init__(self, limit=5):
        super().__init__()
        self.sem = asyncio.Semaphore(limit)
        self.failed=0
        self.total_companies=0
        self.total_jobs=0
    def get_columns(self):
        return ("job_board","company_identifier","job_id","job_title","location","workplace_type","date_added")

    async def getJobsInternal(self, identifier, retries=3):
        url = f"https://boards-api.greenhouse.io/v1/boards/{identifier}/jobs"

        async with self.sem:
            for attempt in range(retries):
                try:
                    rval=[]
                    response = await self.get(url, timeout=10)
                    response.raise_for_status()
                    jobs = response.json().get("jobs",[])
                    for job in jobs:
                        rval.append({
                                "job_board": "greenhouse",
                                "company_identifier": identifier,
                                "job_id": job["absolute_url"],
                                "job_title": job["title"],
                                "location": job["location"]["name"],
                                "workplace_type":"OnSite",
                                "date_added":datetime.strptime(job["updated_at"].split('T')[0], "%Y-%m-%d")
                        })
                    return rval
                except Exception as e:
                    print(e)
                    if attempt == retries - 1: self.failed += 1
                    else: await asyncio.sleep(2 * (attempt + 1))
            self.failed+=1
            return []

    async def getJobs(self, identifiers):
        initialCount = len(identifiers)
        tasks = [self.getJobsInternal(identifier) for identifier in identifiers]
        
        # Process as they complete
        try:
            for task in asyncio.as_completed(tasks):
                records = await task
                self.total_jobs+=len(records)
                for record in records:
                    yield record
                    
            print(f"Finished Greenhouse jobs collector. Total failed: {self.failed} with total companies {initialCount} and jobs: {self.total_jobs}")
        finally:
            self.print_stats()
            await self.close()

async def main():
    validator = GreenhouseJobs()
    # Replace with your list of company slugs
    companies = ["103644278"] 
    
    async for job in validator.getJobs(companies):
        print(job)

if __name__ == "__main__":
    asyncio.run(main())