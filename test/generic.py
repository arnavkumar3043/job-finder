from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

def html_to_text(clean_html: str) -> str:
    """
    Takes cleaned HTML markup and extracts the human-readable text content,
    stripping away all HTML tags while preserving proper spacing.
    """
    # Parse the HTML using BeautifulSoup with Python's built-in html.parser
    soup = BeautifulSoup(clean_html, "html.parser")
    
    # get_text() extracts all text and separates block-level elements nicely
    text = soup.get_text(separator="\n", strip=True)
    
    return text

def get_clean_dom_snapshot(url,wait_until="networkidle", waitfor=None) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        if wait_until:
            page.goto(url, wait_until=wait_until)
        else:
            page.goto(url)
        if waitfor:
            page.wait_for_selector(waitfor, timeout=10000)
        
        clean_html = page.evaluate("""
            () => {
                const clone = document.body.cloneNode(true);

                const extensionWindow = clone.querySelector('#main-window');
                if (extensionWindow) {
                    extensionWindow.remove();
                }

                // Completely eliminate all iframes without leaving placeholders or tags behind
                const iframes = Array.from(clone.querySelectorAll('iframe'));
                iframes.forEach(iframe => {
                    iframe.remove();
                });

                const bloatSelectors = [
                    'script',
                    'style',
                    'svg',
                    'noscript',
                    'link',
                    'meta',
                    'canvas',
                    'audio',
                    'video',
                    'object',
                    'embed'
                ].join(',');

                clone.querySelectorAll(bloatSelectors).forEach(el => el.remove());
                
                return clone.outerHTML;
            }
        """)
        
        browser.close()
        return clean_html