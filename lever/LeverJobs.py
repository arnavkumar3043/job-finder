import asyncio
import httpx
from bs4 import BeautifulSoup
from pathlib import Path
from util.HTTPClient import HTTPClient
import re

class LeverJobs(HTTPClient):
    def __init__(self, limit=5):
        super().__init__()
        self.sem = asyncio.Semaphore(limit)
        self.failed = 0
        self.total_jobs = 0

    def get_columns(self):
        return ("job_board","company_identifier","job_id","job_title","location","workplace_type")

    async def getJobsInternal(self, identifier,retries=3):
        url = f"https://jobs.lever.co/{identifier}/?"
        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.get(url)
                    response.raise_for_status()
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    jobs = []
                    
                    # Navigate through the DOM structure you provided
                    groups = soup.select('.postings-group')

                    for group in groups:
                        # 2. Get the department title for this group
                        # Note: Using .get_text(strip=True) handles the text cleaning
                        postings = group.select('.posting')
                        for posting in postings:
                            title = posting.select_one('h5[data-qa="posting-name"]')
                            title = title.text if title else None

                            locations = posting.select_one('.location')
                            locations = locations.text if locations else None

                            locationType = posting.select_one('.workplaceTypes')
                            locationType = locationType.text if locationType else None

                            commitment = posting.select_one('.commitment')
                            commitment = commitment.text if commitment else None
                            job_id = posting.get('data-qa-posting-id')
                            jobs.append({
                                "job_board": "lever",
                                "company_identifier": identifier,
                                "job_id": job_id,
                                "job_title": commitment+" "+title,
                                "location": locations,
                                "workplace_type":locationType,
                            })
                        
                    return jobs
                except Exception as e:
                    print(e)
                    if attempt == retries - 1: self.failed += 1
                    else: await asyncio.sleep(2 * (attempt + 1))
            self.failed+=1
            return []

    async def getJobs(self, identifiers):
        tasks = [self.getJobsInternal(id) for id in identifiers]
        companies=len(tasks)
        try:
            for task in asyncio.as_completed(tasks):
                records = await task
                self.total_jobs += len(records)
                for record in records:
                    yield record
            print(f"For lever job scraper there were {companies} companies {self.failed} failed {self.total_jobs} retrieved")
        finally:
            self.print_stats()
            await self.close()

async def main():
    validator = LeverJobs()
    # Replace with your list of company slugs
    companies = ["acds"] 
    
    async for job in validator.getJobs(companies):
        print(job)

if __name__ == "__main__":
    asyncio.run(main())