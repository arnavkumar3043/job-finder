from prefixScraper import prefixScrape
from ashby.AshbyCompanyValidator import AshbyCompanyValidator
from lever.LeverCompanyValidator import LeverCompanyValidator
from greenhouse.GreenhouseCompanyValidator import GreenhouseCompanyValidator
from dotenv import load_dotenv
from pathlib import Path
import re
import os
import asyncio
import asyncpg
from util.dbmanager import get_db_connection
load_dotenv()

async def saveCompanies(limit=None):
    
    async with get_db_connection() as cur:
        await cur.execute("""DROP TABLE IF EXISTS companies2;
                          CREATE TABLE companies2 (LIKE companies INCLUDING ALL);""")
        await asyncio.gather(saveGreenhouseCompanies(limit),
            #saveAshbyCompanies(limit),saveLeverCompanies(limit)
            )
        await cur.execute("""
            DELETE FROM companies c
            WHERE NOT EXISTS (
                SELECT 1 
                FROM companies2 c2 
                WHERE c2.job_board = c.job_board 
                AND c2.company_identifier = c.company_identifier
            )
        """)
        await cur.execute("""
            INSERT INTO companies (job_board, company_identifier)
            SELECT c2.job_board, c2.company_identifier
            FROM companies2 c2
            WHERE NOT EXISTS (
                SELECT 1 
                FROM companies c 
                WHERE c.job_board = c2.job_board 
                AND c.company_identifier = c2.company_identifier
            )
        """)
        await cur.execute("""
            DROP TABLE companies2
        """)
    
async def savePostgre(board,identifiers):
    async with get_db_connection() as cur:
        records_to_insert = [
            (board, identifier) for identifier in identifiers
        ]
        await cur.copy_records_to_table(
                'companies2', 
                records=records_to_insert,
                columns=('job_board', 'company_identifier')
            )

async def saveAshbyCompanies(limit):
    domain="jobs.ashbyhq.com"
    pattern_str = rf"^https?://{re.escape(domain)}/([^/%?#=]+)(/.*)?$"
    regex = re.compile(pattern_str)
    identifiers=await prefixScrape(domain,[regex],limit)
    validator=AshbyCompanyValidator()
    identifiers=await validator.filterCompanies(identifiers)
    await savePostgre("ashbyhq",identifiers)

async def saveLeverCompanies(limit):
    domain="jobs.lever.co"
    pattern_str = rf"^https?://{re.escape(domain)}/([^/%?#=]+)(/.*)?$"
    regex = re.compile(pattern_str)
    identifiers=await prefixScrape(domain,[regex],limit)
    validator=LeverCompanyValidator()
    identifiers=await validator.filterCompanies(identifiers)
    await savePostgre("lever",identifiers)

async def saveGreenhouseCompanies(limit):
    domain="job-boards.greenhouse.io"
    pattern_str = rf"^https?://{re.escape(domain)}/([^/%?#=]+)(/.*)?$"
    regex = re.compile(pattern_str)
    redirect_regex=r"job_board\?for=([a-zA-Z0-9]+)"
    redirect_regex=re.compile(redirect_regex)
    identifiers=await prefixScrape(domain,[regex,redirect_regex],limit)
    validator=GreenhouseCompanyValidator()
    identifiers=await validator.filterCompanies(identifiers)
    await savePostgre("greenhouse",identifiers)

if __name__=="__main__":
    asyncio.run(saveCompanies(20))