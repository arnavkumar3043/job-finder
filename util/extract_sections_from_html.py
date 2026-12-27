from markdownify import markdownify as md
import re

def extract_sections_from_html(html_content):
    markdown_text = md(html_content)
    #print(markdown_text)
    markdown_text = re.sub(r'^(.+)\n=+$', r'# \1', markdown_text, flags=re.MULTILINE)
    markdown_text = re.sub(r'^(.+)\n-+$', r'## \1', markdown_text, flags=re.MULTILINE)
    normalized_md = re.sub(r'^(\*\*|__)(.*?)(?:\1)\s*$', r'## \2', markdown_text, flags=re.MULTILINE)
    parts = re.split(r'(^#{1,3}\s.+)', normalized_md, flags=re.MULTILINE)
    sections = []
    for i in range(1, len(parts), 2):
        header_raw = parts[i]
        body_raw = parts[i+1]
        header_clean = re.sub(r'[#*_\s]+', ' ', header_raw).strip()
        body_clean = re.sub(r'\s+', ' ', body_raw)
        body_clean = re.sub(r'[*_]', '', body_clean).strip()
        sections.append({
            "header": header_clean,
            "body": body_clean
        })
    return sections