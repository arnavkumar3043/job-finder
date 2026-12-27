from util.HTTPClient import HTTPClient
import asyncio
from bs4 import BeautifulSoup
from util.extract_sections_from_html import extract_sections_from_html

class AshbyJobsInfo(HTTPClient):
    def __init__(self):
        super().__init__()
        self.sem = asyncio.Semaphore(5)
        self.failed=0

    async def getJobsInfoInternal(self, identifier, retries=3):
        payload = {
            "operationName": "ApiJobPosting",
            "variables": {
                "organizationHostedJobsPageName":identifier["company_identifier"],
                "jobPostingId": identifier["job_id"]
            },
            "query": """query ApiJobPosting($organizationHostedJobsPageName: String!, $jobPostingId: String!) {
            jobPosting(organizationHostedJobsPageName: $organizationHostedJobsPageName, jobPostingId: $jobPostingId) {
                descriptionHtml
            }
            }"""
        }
        url="https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobPosting"
        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.post(url,json=payload, timeout=10)
                    response.raise_for_status()
                    descriptionHtml = response.json().get("data", {}).get("jobPosting", {}).get("descriptionHtml","")
                    identifier["sections"]=extract_sections_from_html(descriptionHtml)
                    return identifier
                except Exception as e:
                    print(e)
                    if attempt == retries - 1: self.failed += 1
                    else: await asyncio.sleep(2 * (attempt + 1))
            self.failed+=1
            identifier["requirements"]=""
            return identifier


    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.print_stats()
        await self.close()
        # If you need to handle exceptions, you can do it here
        # Returning False (default) allows exceptions to propagate
    async def get_info(self,identifiers):
        initialCount = len(identifiers)
        tasks = [self.getJobsInfoInternal(identifier) for identifier in identifiers]
        
        # Process as they complete
        for task in asyncio.as_completed(tasks):
            yield await task
                
        print(f"Finished Ashby jobs collector. Total failed: {self.failed} with total companies {initialCount}")


async def test():
    async with AshbyJobsInfo() as o:
        identifier={"job_id":"d6546257-4466-4385-b3fb-a0c1dbee4a8a","company_identifier":"Adaptive"}
        x=await o.getJobsInfoInternal(identifier)
        for section in x["sections"]:
            print(section["header"])

if __name__=="__main__":
    asyncio.run(test())