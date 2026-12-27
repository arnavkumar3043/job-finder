import asyncio
from pathlib import Path
from util.HTTPClient import HTTPClient

class AshbyCompanyValidator(HTTPClient):
    """Filter Companies out that we don't need from the set"""
    def __init__(self, limit=5):
        super().__init__()
        self.sem = asyncio.Semaphore(limit)
        self.failed=0
    async def validate_company(self, identifier, validated_companies, retries=3):
        query = """
        query SingleOrganization($id: String!) {
            org: organizationFromHostedJobsPageName(
                organizationHostedJobsPageName: $id
                searchContext: JobBoard
            ) {
                name
            }
        }
        """
        
        payload = {
            "operationName": "SingleOrganization",
            "variables": {"id": identifier},
            "query": query
        }
        
        url = "https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiOrganizationFromHostedJobsPageName"

        async with self.sem:
            for attempt in range(retries):
                try:
                    response = await self.post(url, json=payload, timeout=10)
                    response.raise_for_status()
                    
                    data = response.json().get("data", {})
                    if data.get("org"):
                        validated_companies.append(identifier)
                        return
                    else:
                        # If the org is None, the identifier is invalid/not found
                        return
                        
                except Exception as e:
                    if attempt != retries - 1:
                        await asyncio.sleep(2 * (attempt + 1))  # Exponential backoff
            
            self.failed += 1
            print(f"Fully failed {identifier} for Ashby verification")

    async def filterCompanies(self, identifiers):
        validatedCompanies = []
        initialCount = len(identifiers)
        tasks = []
        try:
            for identifier in identifiers:
                tasks.append(self.validate_company(identifier, validatedCompanies))
            
            await asyncio.gather(*tasks)
            
            finalCount = len(validatedCompanies)
            print(f"For Ashby job filtering initially there were {initialCount} at the end there were {finalCount} and fully failed: {self.failed}")
        finally:
            self.print_stats()
            await self.close()
            return validatedCompanies

if __name__=="__main__":
    validator=AshbyCompanyValidator()
    current_file = Path(__file__).resolve()
    # 2. Extract the directory containing this script
    current_dir = current_file.parent
    with open(current_dir / 'ashby_companies.txt', 'r') as f:
        names = {line.split('|')[0].strip() for line in f if '|' in line}
    x=asyncio.run(validator.filterCompanies(names))
    print(len(x))