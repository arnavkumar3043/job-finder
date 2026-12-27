from util.HTTPClient import HTTPClient
import asyncio
import json
import re

exclude_list = {'', 'v2', 'api', 'js', 'css', 'static', 'assets', 'search', 'departmentid',"jobs", "careers", "apply", "api", "about", "show"}

async def prefixScrape(domain,regexes,limit=None):
    urls = set()
    await asyncio.gather(
        archivePrefixScrape(urls,domain, regexes, limit),
        commonCrawlPrefixScrape(urls,domain, regexes, limit)
    )
    return urls

def addURL(urls,url,regexes,counter):
    for regex in regexes:
        match = regex.match(url)
        if match:
            slug = match.group(1)
            # Exclude non-company paths
            if slug not in exclude_list:
                counter[0]+=1
                urls.add(slug)


async def archivePrefixScrape(urls,domain,regexes,limit=None):
    cdx_url = "https://web.archive.org/cdx/search/cdx"

    params = {
        "url": domain,
        "matchType": "prefix",
        "output": "json",
        "collapse": "urlkey",
        "fl": "original", # Only return the URL field
        "filter": "statuscode:200", # Filter successful responses on the server
    }
    if limit:
        params["limit"]=limit
    client=HTTPClient()
        
    response = await client.get(cdx_url, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()
    
    # If the API returns headers only, return empty
    if len(data) <= 1:
        return []
    # regex to match: https://jobs.lever.co/COMPANY_SLUG (and nothing more
    counter = [0]
    
    # Process the returned URLs
    for row in data[1:]:
        # row is just the URL string because we set fl=original
        url = row[0]
        addURL(urls,url,regexes,counter)
        
    print(f"For archive cdx prefix scrape found data of length: {len(data)} for domain: {domain} with results being found {counter[0]} urls")
    client.print_stats()
    await client.close()

async def commonCrawlPrefixScrape(urls,domain,regexes,limit=None):
    index_url = "https://index.commoncrawl.org/CC-MAIN-2024-10-index"
    params = {
        'url': fr'{domain}/*',
        'output': 'json',
        'fl': 'url'
    }
    counter = [0]
    # Track lines instead of bytes
    lines_processed = 0
    max_stream_retries = 50
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }

    client=HTTPClient()
    for attempt in range(max_stream_retries):
        try:
            async with await client.stream("GET", index_url, params=params, headers=headers, timeout=45) as response:
                if response.status_code==404:
                    print("Got 404 error")
                    return 
                if response.status_code != 200:
                    print(f"Server returned error status: {response.status_code}. Retrying...")
                    await asyncio.sleep(5 * (attempt + 1))
                    continue

                stream_iterator = client.stream_lines(response)

                # 2. Skip the already processed lines
                for _ in range(lines_processed):
                    try:
                        await anext(stream_iterator)
                    except StopAsyncIteration:
                        break

                # 3. Process the remaining new lines
                async for line in stream_iterator:
                    if line:
                        lines_processed += 1
                        if limit and lines_processed>limit:
                            break
                        try:
                            data = json.loads(line)
                            url = data.get('url', '')
                            addURL(urls,url,regexes,counter)              
                        except Exception:
                            continue
                break
        except Exception as e:
            wait_time = 5 * (attempt + 1)
            print(f"\n[STREAM INTERRUPTED] Lost connection after processing {lines_processed} lines with error {e}.")
            print(f"Waiting {wait_time}s before attempting to reconnect...")
            await asyncio.sleep(wait_time)
            continue

    print(f"For common Crawl Scrape for domain: {domain} found {len(urls)} urls")
    client.print_stats()
    await client.close()

if __name__=="__main__":
    domain="jobs.lever.co"
    limit=20
    pattern_str = rf"^https?://{re.escape(domain)}/([^/%?#=]+)(/.*)?$"
    regex = re.compile(pattern_str)
    x=asyncio.run(prefixScrape(domain,regex,limit))
    print(x)