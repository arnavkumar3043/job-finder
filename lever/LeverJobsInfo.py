from util.HTTPClient import HTTPClient
import asyncio
from bs4 import BeautifulSoup
from util.extract_sections_from_html import extract_sections_from_html
def get_target_html(html):
    soup = BeautifulSoup(html, 'html.parser')
    
    target_div = soup.find('div', class_='section-wrapper page-full-width')
    
    if target_div:
        return target_div.decode_contents()
    return None



class LeverJobsInfo(HTTPClient):
    def __init__(self):
        super().__init__()
        self.sem = asyncio.Semaphore(5)
        self.failed=0

    async def getJobsInfoInternal(self, identifier, retries=3):
        url=f"https://jobs.lever.co/{identifier['company_identifier']}/{identifier['job_id']}"
        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.get(url, timeout=10)
                    response.raise_for_status()
                    response=get_target_html(response.text)
                    identifier["sections"]=extract_sections_from_html(response)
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
                
        print(f"Finished Lever jobs collector. Total failed: {self.failed} with total companies {initialCount}")

async def test():
    async with LeverJobsInfo() as o:
        identifier={"job_id":"00917ccc-73ef-40b3-92be-885c49a070fa","company_identifier":"Airgarage"}
        x=await o.getJobsInfoInternal(identifier)
        for section in x["sections"]:
            print(section["header"])

if __name__=="__main__":
    asyncio.run(test())