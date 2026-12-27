import requests
import re
from pathlib import Path
def fetch_unique_companies(domain: str) -> list:
    """
    Fetch unique Lever URLs from CDX.
    Filtering:
    - Server-side: collapse (deduplication) and statuscode filter.
    - Client-side: regex cleaning for the specific company slug structure.
    """
    cdx_url = "https://web.archive.org/cdx/search/cdx"

    params = {
        "url": domain,
        "matchType": "prefix",
        "output": "json",
        "collapse": "urlkey",
        "fl": "original", # Only return the URL field
        "filter": "statuscode:200", # Filter successful responses on the server
        #"from":"2026"
        "limit": 100
    }

    try:
        response = requests.get(cdx_url, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()
        total_bytes = 0
        for chunk in response.iter_content(chunk_size=8192):
            total_bytes += len(chunk)

        print(f"Body size: {total_bytes} bytes")
    except Exception as e:
        print(f"[ERROR] CDX request failed: {e}")
        return []

    # If the API returns headers only, return empty
    if len(data) <= 1:
        return []

    print(f"Retrieved Data doing filtering on data of lenght {len(data)}")
    # regex to match: https://jobs.lever.co/COMPANY_SLUG (and nothing more)
    pattern_str = rf"^https?://{re.escape(domain)}/([^/?#=]+)/?$"
    pattern = re.compile(pattern_str)
    
    companies = set()
    
    # Process the returned URLs
    for row in data[1:]:
        # row is just the URL string because we set fl=original
        url = row[0]
        
        match = pattern.match(url)
        if match:
            slug = match.group(1)
            # Exclude non-company paths
            if slug not in {"jobs", "careers", "apply", "api", "about", "show"}:
                companies.add(slug)

    return sorted(list(companies))

if __name__ == "__main__":
    print("Fetching unique URLs from CDX (Server-side filtered)...")
    companies = fetch_unique_companies("jobs.ashbyhq.com")
    current_file = Path(__file__).resolve()
    # 2. Extract the directory containing this script
    current_dir = current_file.parent

    # 3. Create a new path by joining the directory with your text file name
    output_filename= current_dir / "ashby2.txt"
    with open(output_filename, "w", encoding="utf-8") as f:
        for company in companies:
                f.write(f"{company} | https://jobs.ashbyhq.com/{company}\n")