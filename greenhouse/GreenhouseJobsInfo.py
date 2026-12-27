from util.HTTPClient import HTTPClient
import asyncio
from bs4 import BeautifulSoup
from util.extract_sections_from_html import extract_sections_from_html

class GreenhouseJobsInfo(HTTPClient):
    def __init__(self):
        super().__init__()
        self.sem = asyncio.Semaphore(5)
        self.failed=0

    async def getJobsInfoInternal(self, identifier, retries=3):
        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.get(identifier['job_id'], timeout=10)
                    response.raise_for_status()
                    identifier["sections"]=extract_sections_from_html(response.text)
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
                
        print(f"Finished greenhouse jobs collector. Total failed: {self.failed} with total companies {initialCount}")

async def test():
    async with GreenhouseJobsInfo() as o:
        identifier={"job_id":"https://stripe.com/jobs/listing/account-executive-enterprise-grower/7993151","company_identifier":"Airgarage"}
        x=await o.getJobsInfoInternal(identifier)
        for section in x["sections"]:
            print(section["header"])

if __name__=="__main__":
    asyncio.run(test())