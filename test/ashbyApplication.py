from bs4 import BeautifulSoup
try:
    from test.generic import get_clean_dom_snapshot
except:
    from generic import get_clean_dom_snapshot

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

from bs4 import BeautifulSoup

def get_all_questions(html_content: str) -> list[dict]:
    """
    Parses HTML content, finds question divs marked by 'data-field-entry-id',
    extracts labels, descriptions, infers input type, and handles multi-value select options.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    questions = []

    question_divs = soup.find_all(attrs={"data-field-entry-id": True})

    for q_div in question_divs:
        field_id = q_div.get("data-field-entry-id")
        dom_id = q_div.get("id") or field_id

        # 1. Breadth-First Search (BFS) for label text
        label_text = None
        queue = list(q_div.children)
        
        while queue:
            current = queue.pop(0)
            if hasattr(current, 'name') and current.name:
                if current.name == 'label' or current.get_text(strip=True):
                    if current.name == 'label':
                        label_text = current.get_text(strip=True)
                        break
                    queue.extend(list(current.children))

        if not label_text:
            label_text = q_div.get_text(separator=" ", strip=True)

        # 2. Extract optional description
        description = None
        desc_div = q_div.find('div', class_='_description_1e3gg_48 ashby-application-form-question-description')
        if desc_div:
            description = desc_div.get_text(strip=True)

        full_question_text = label_text
        if description and description not in label_text:
            full_question_text = f"{label_text} - {description}"

        # 3. Infer input type and options
        q_type = "unknown"
        options = []

        has_placeholder = q_div.find(attrs={"placeholder": True})

        if has_placeholder:
            q_type = "text"
        else:
            # Check for specific multi-value container indicators
            individual_indicator = q_div.find(
                lambda tag: tag.name == 'div' and (
                    (tag.get('class') and any('_option_' in c and 'false' in tag.get('class') for c in tag.get('class'))) or
                    (tag.get('class') and '_container_1svni_28' in tag.get('class') and '_yesno_1e3gg_148' in tag.get('class'))
                )
            )

            # Check multiple indicator: contains general `_option_`
            multiple_indicator = q_div.find(
                lambda tag: tag.name == 'div' and (
                    tag.get('class') and any('_option_' in c for c in tag.get('class'))
                )
            )

            if individual_indicator:
                q_type = "multiValueSelectIndividual"
            elif multiple_indicator:
                q_type = "multiValueSelectMultiple"
            else:
                continue

            # Extract options text if it's a valid multi-value select type
            option_nodes = q_div.find_all(True)
            seen_texts = set()
            
            for node in option_nodes:
                node_text = node.find(string=True, recursive=False)
                if node_text and node_text != label_text and node_text != description:
                    if len(node_text) < 100 and node_text not in seen_texts:
                        is_pure_wrapper = any(child.get_text(strip=True) == node_text for child in node.children if hasattr(child, 'name') and child.name)
                        if not is_pure_wrapper:
                            seen_texts.add(node_text)
                            options.append(node_text)

        question_entry = {
            "id": dom_id,
            "question": full_question_text,
            "generic_type": q_type,
            "specific_type":q_type,
            "options":[]
        }

        if q_type in ["multiValueSelectIndividual", "multiValueSelectMultiple"]:
            question_entry["options"] = options

        questions.append(question_entry)

    return questions

if __name__ == "__main__":
    target_url = "https://jobs.ashbyhq.com/adaptive/f02031da-b2b3-4ebb-8e35-0fd46fd7a3ec/application"
    snapshot =extract_job_pane_html(get_clean_dom_snapshot(target_url,wait_until="networkidle",waitfor="[data-field-entry-id]"))
    print(get_all_questions(snapshot))
    
    # Print out a preview of the snapshot or save it to a file
    print(f"Successfully extracted {len(snapshot)} characters of clean DOM HTML.")
    
    # Optional: Save to an HTML file
    with open("clean_snapshot.html", "w", encoding="utf-8") as f:
        f.write(snapshot)