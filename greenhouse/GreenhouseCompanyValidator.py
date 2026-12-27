import asyncio
import random
from pathlib import Path
from util.HTTPClient import HTTPClient

class GreenhouseCompanyValidator(HTTPClient):
    """Filter Companies out that we don't need from the set"""
    def __init__(self,limit=5):
        super().__init__()
        self.sem = asyncio.Semaphore(limit)
        self.failed=0

    async def validate_company(self, identifier, validated_companies, retries=3):
        url = f"https://boards-api.greenhouse.io/v1/boards/{identifier}/jobs"
        if identifier=="1":
            return
        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.head(url, timeout=10)
                    if response.status_code==404:
                        return
                    response.raise_for_status()
                    validated_companies.append(identifier)
                    return
                except Exception as e:
                    if attempt != retries - 1:
                        await asyncio.sleep(2 * (attempt + 1)) # Exponential backoff
        self.failed+=1
        print(f"Fully failed {identifier} for lever verification")
    async def filterCompanies(self, identifiers):
        validatedCompanies = []
        initialCount=len(identifiers)
        tasks=[]
        for identifier in identifiers:
            tasks.append(self.validate_company(identifier, validatedCompanies))
        await asyncio.gather(*tasks)
        finalCount=len(validatedCompanies)
        print(f"For greenhouse job filtering initially there were {initialCount} at the end there were {finalCount} and fully failed: {self.failed}")
        self.print_stats()
        await self.close()
        return validatedCompanies

if __name__=="__main__":
    validator=GreenhouseCompanyValidator()
    x=asyncio.run(validator.filterCompanies(["xai","x"]))
    print(x)