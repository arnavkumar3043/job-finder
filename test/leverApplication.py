from bs4 import BeautifulSoup
from test.generic import get_clean_dom_snapshot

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

def get_all_questions(html_content):
    """Parses application questions from HTML content, grouping text/textarea fields 
    and combining options for choice-based fields (dropdowns, multiple choice, checkboxes).
    """
    soup = BeautifulSoup(html_content, "html.parser")

    # Find all application questions, ignoring those with the 'resume' class
    question_elements = soup.select("li.application-question:not(.resume), div.application-question:not(.resume)")
    parsed_data = []
    concreteType=""

    for question_el in question_elements:
        # Extract the label/ID
        label_el = question_el.select_one(".application-label")
        label = label_el.get_text(strip=True) if label_el else ""
        excluded_phrases = {
            "What is your location?",
            "What is your age range?",
            "ethnicity",
            "gender"
        }
        # Check if any excluded phrase is contained within the label text
        if any(phrase in label for phrase in excluded_phrases):
            continue

        # Extract the question field container
        field_container = question_el.select_one(".application-field")
        if not field_container:
            continue

        field_type = "unknown"
        options = []

        # 2. Combined Dropdowns, Multiple Choice, and Checkboxes
        if field_container.select_one(".application-dropdown"):
            field_type = "dropdown"
            dropdown_el = field_container.select_one(".application-dropdown")
            options = [
            text for opt in dropdown_el.find_all("option") 
            if (text := opt.get_text(strip=True)) and text.lower() not in 
            ["select...", "please select", "choose an option"]
        ]
            concreteType="multiValueSelectIndividual"

        elif field_container.select_one('ul[data-qa="multiple-choice"],ul[data-qa="checkboxes"]'):
            field_type = "multiple_choice"
            choice_el = field_container.select_one('ul[data-qa="multiple-choice"],ul[data-qa="checkboxes"]')
            options = [li.get_text(strip=True) for li in choice_el.find_all(["li", "label"]) if li.get_text(strip=True)]
            concreteType="multiValueSelectIndividual"

        elif field_container.select_one('input, textarea'):
            field_type = "text_input"
            concreteType="text"

        # 3. Skipped or complex elements
        else:
            continue

        parsed_item = {
            "id": label,
            "question":label,
            "generic_type":concreteType,
            "specific_type": field_type,
            "options":[]
        }
        
        # Include options if available
        if options:
            parsed_item["options"] = options

        parsed_data.append(parsed_item)

    return parsed_data

if __name__ == "__main__":
    target_url = "https://jobs.lever.co/altaml/1ada43aa-cef8-42fe-925f-f270ae85f004/apply"
    snapshot =extract_job_pane_html(get_clean_dom_snapshot(target_url,wait_until=None,waitfor="div.section-wrapper.page-full-width"))
    print(get_all_questions(snapshot))
    
    # Print out a preview of the snapshot or save it to a file
    print(f"Successfully extracted {len(snapshot)} characters of clean DOM HTML.")
    
    # Optional: Save to an HTML file
    with open("clean_snapshot.html", "w", encoding="utf-8") as f:
        f.write(snapshot)