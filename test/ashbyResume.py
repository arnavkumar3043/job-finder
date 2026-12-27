from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from generic import get_clean_dom_snapshot, html_to_text

def extract_job_pane_html(clean_html: str) -> str:
    """
    Takes cleaned HTML markup and returns only the HTML content 
    inside the 'ashby-job-posting-right-pane' container.
    """
    soup = BeautifulSoup(clean_html, "html.parser")
    
    # Find the specific container div
    pane = soup.find("div", class_="ashby-job-posting-right-pane")
    
    if pane:
        # Return the inner HTML or outer HTML depending on your preference. 
        # Using str(pane) returns the container tag and its contents.
        return str(pane)
    
    return ""

if __name__ == "__main__":
    target_url = "https://jobs.ashbyhq.com/adthena/5fea7241-360c-44ce-800f-8f2b57902278/application"
    snapshot = html_to_text(extract_job_pane_html(get_clean_dom_snapshot(target_url,wait_until="networkidle",waitfor="[data-field-entry-id]")))
    
    # Print out a preview of the snapshot or save it to a file
    print(f"Successfully extracted {len(snapshot)} characters of clean DOM HTML.")
    
    # Optional: Save to an HTML file
    with open("clean_snapshot.html", "w", encoding="utf-8") as f:
        f.write(snapshot)