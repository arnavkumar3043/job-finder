from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from generic import get_clean_dom_snapshot, html_to_text

from bs4 import BeautifulSoup

def extract_job_pane_html(clean_html: str) -> str:
    """
    Takes cleaned HTML markup and returns only the HTML content 
    inside the 'section-wrapper page-full-width' container.
    """
    soup = BeautifulSoup(clean_html, "html.parser")
    
    # Match the section-wrapper page-full-width class
    container = soup.find("div", class_="section-wrapper page-full-width")
    
    if container:
        # Returns the container tag and its contents
        return str(container)
    
    return ""

if __name__ == "__main__":
    target_url = "https://jobs.lever.co/moo/9d603fca-12fe-4e14-9550-da18000f81cc"
    snapshot = html_to_text(extract_job_pane_html(get_clean_dom_snapshot(target_url)))
    #snapshot=get_clean_dom_snapshot(target_url)
    
    # Print out a preview of the snapshot or save it to a file
    print(f"Successfully extracted {len(snapshot)} characters of clean DOM HTML.")
    
    # Optional: Save to an HTML file
    if (snapshot):
        with open("clean_snapshot.html", "w", encoding="utf-8") as f:
            f.write(snapshot)