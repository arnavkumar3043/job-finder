import asyncio
from pathlib import Path
from util.HTTPClient import HTTPClient

class AshbyJobs(HTTPClient):
    def __init__(self, limit=5):
        super().__init__()
        self.sem = asyncio.Semaphore(limit)
        self.failed=0
        self.total_companies=0
        self.total_jobs=0
    def get_columns(self):
        return ("job_board","company_identifier","job_id","job_title","location","workplace_type")

    async def getJobsInternal(self, identifier, retries=3):
        query = """
        query ApiJobBoardWithTeams($organizationHostedJobsPageName: String!) {
        jobBoard: jobBoardWithTeams(organizationHostedJobsPageName: $organizationHostedJobsPageName) {
            teams { id, name }
            jobPostings {
            id, title, teamId, locationName, workplaceType, employmentType
            secondaryLocations { locationName }
            }
        }
        }
        """
        
        payload = {
            "operationName": "ApiJobBoardWithTeams",
            "variables": {"organizationHostedJobsPageName": identifier},
            "query": query
        }
        
        url = "https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobBoardWithTeams"

        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.post(url, json=payload, timeout=10)
                    response.raise_for_status()
                    data = response.json().get("data", {}).get("jobBoard", {})
                    all_records=[]
                    if data:

                        for job in data.get("jobPostings", []):
                            locations = [job.get("locationName")]
                            for sec in job.get("secondaryLocations", []):
                                locations.append(sec.get("locationName"))

                            for loc_name in set(filter(None, locations)):
                                all_records.append({
                                    "job_board": "ashbyhq",
                                    "company_identifier": identifier,
                                    "job_id": job["id"],
                                    "job_title": job.get("employmentType","")+" "+job.get('title',""),
                                    "workplace_type": job.get("workplaceType",""),
                                    "location": loc_name
                                })
                    return all_records
                except Exception:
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
                    
            print(f"Finished Ashby jobs collector. Total failed: {self.failed} with total companies {initialCount} and jobs: {self.total_jobs}")
        finally:
            self.print_stats()
            await self.close()

async def main():
    validator = AshbyJobs()
    
    
    async for j in validator.filterCompanies(["airgarage"]):
        print(j["company_identifier"],j["job_id"])
        pass

if __name__ == "__main__":
    asyncio.run(main())