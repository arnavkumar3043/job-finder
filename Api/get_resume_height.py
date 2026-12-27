from enum import Enum
from playwright.async_api import async_playwright
from Api.util import page_pool

class SectionTypes(Enum):
  FourPointExperience = "FourPointExperience"
  TwoPointExperience = "TwoPointExperience"
  BulletPoint = "BulletPoint"
  Text = "Text"


async def get_resume_height(user_experience_data: list):
    html_string = generate_resume_html(user_experience_data)
    
    try:
        page=await page_pool.get()

        # Load your HTML string directly into the page
        await page.set_content(html_string)
        
        # Use asyncio.to_thread so input() doesn't completely block the event loop
        #await asyncio.to_thread(input)

        # Evaluate the height (must be awaited!)
        content_height = await page.evaluate("""
            () => {
                const sheet = document.getElementById('resume-content');
                if (!sheet) return 0;
                
                const lastChild = sheet.lastElementChild;
                if (!lastChild) return 0;
                
                const sheetRect = sheet.getBoundingClientRect();
                const lastRect = lastChild.getBoundingClientRect();
                
                return (lastRect.bottom - sheetRect.top);
            }
        """)
        
        return content_height
    finally:
       await page_pool.put(page)

def generate_resume_html(user_experience_data: list) -> str:
  """Generates resume HTML using default header information and provided experience data."""
  if not user_experience_data:
    return ""

  # Default header values
  name = "Default Name"
  subheaders = ["subheader1", "subheader2"]  # Default placeholder subheaders

  # 1. Construct Header HTML
  contact_html = " | ".join(f'<span class="contact-item">{text}</span>' for text in subheaders)

  header_html = f"""
        <div id="resume-wrapper" class="resume-wrapper">
        <div id="resume-content" class="resume-sheet">
        <header class="resume-header">
            <h1 class="resume-name">{name}</h1>
            <div class="resume-contact">
                {contact_html}
            </div>
        </header>
    """

  # 2. Process Sections
  sections_html = []
  for item in user_experience_data:
    section_type = item.get("sectionType")
    section_title = item.get("section", "")
    item_value = item.get("value")
    section_html = f'<div class="section-header">{section_title}</div>'

    if section_type == SectionTypes.FourPointExperience.value:
      blocks = []
      for exp in item_value:
        try:
            descriptions = "".join(f"<li>{desc["point"]}</li>" for desc in exp.get("description", []) or [])
        except:
            descriptions = "".join(f"<li>{desc}</li>" for desc in exp.get("description", []) or [])
        blocks.append(f"""
                    <div class="experience-block">
                        <div class="experience-header"><span>{exp.get("title")}</span><span>{exp.get("subHeader1")}</span></div>
                        <div class="experience-subheader"><span>{exp.get("subHeader2")}</span><span>{exp.get("subHeader3")}</span></div>
                                    <ul>
                                        {descriptions}
                                    </ul>
                    </div>
                """)
      section_html += "".join(blocks)

    elif section_type == SectionTypes.TwoPointExperience.value:
      blocks = []
      for exp in item_value:
        try:
            descriptions = "".join(f"<li>{desc["point"]}</li>" for desc in exp.get("description", []) or [])
        except:
            descriptions = "".join(f"<li>{desc}</li>" for desc in exp.get("description", []) or [])
        blocks.append(f"""
                    <div class="experience-block">
                        <div class="experience-header"><span>{exp.get("title")}</span><span>{exp.get("subHeader1")}</span></div>
                        <ul>
                            {descriptions}
                        </ul>
                    </div>
                """)
      section_html += "".join(blocks)

    elif section_type == SectionTypes.BulletPoint.value:
      descriptions = "".join(f"<li>{desc}</li>" for desc in item_value)
      section_html += f"""<ul class="skills-list">
                                {descriptions}
                            </ul>"""

    elif section_type == SectionTypes.Text.value:
      section_html += f"<p>{item_value}</p>"

    sections_html.append(section_html)

  # 3. Combine Everything
  html_output = header_html + "".join(sections_html) + "</div></div>"
  return html_output+style

style=r"""
<style id="resume-print-styles">
    /* ===========================
    Resume Layout
    =========================== */

    .resume-wrapper {
        padding: 16px;
        display: flex;
        justify-content: center;
        width: 100%;
    }

.resume-sheet {
        width: 816px;
        min-height: 1056px;
        height: 1056px;

        background-color: #ffffff;
        color: #000000;
        border: 1px solid #000000; /* Explicit black border for normal view and print */

        padding: 22px 28px;
        box-sizing: border-box;
        overflow: visible;
        position: relative;

        font-family: inherit;
        font-size: 10.5pt;
        line-height: 1.25;
    }

    /* Reset */

    .resume-sheet * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
        
    }

    /* ===========================
    Print
    =========================== */


    /* ===========================
    Header
    =========================== */

    .resume-header {
        text-align: center;
        margin-bottom: 0.75rem;
        padding-bottom: 0.45rem;
    }

    .resume-name {
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        line-height: 1;
        margin-bottom: 0.25rem;
    }

    .resume-contact {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.2rem 0.5rem;

        font-size: 0.9rem;
        line-height: 1.1;
    }

    .resume-contact a {
        color: inherit;
        text-decoration: none;
    }

    .resume-contact a:hover {
        text-decoration: underline;
    }

    /* ===========================
    Section Headers
    =========================== */

.section-header {
    font-size: 1.1rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;

    /* Use a pseudo-element border or explicit spacing to prevent scaling overlap */
    position: relative;
    margin: 0.8rem 0 0.4rem;
    padding-bottom: 0.15rem;
    line-height: 1.3;
}

.section-header::after {
    content: "";
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 0; /* Reset height */
    border-top: 1.5px solid currentColor; /* Enforces sharp 1px rendering */
}
    
    /* ===========================
    Experience
    =========================== */

.experience-block {
    margin-bottom: 0.6rem;
}

.experience-header {
    display: flex;
    justify-content: space-between;
    align-items: center; /* Replaces baseline to avoid scaling overlap */
    font-weight: 700;
    line-height: 1.3;
    margin-bottom: 0.05rem;
}

.experience-subheader {
    display: flex;
    justify-content: space-between;
    font-style: italic;
    font-size: 0.93em;
    line-height: 1.3;
    margin-bottom: 0.2rem;
}

    /* ===========================
    Lists
    =========================== */

    .resume-sheet ul {
        list-style: disc;
        margin-left: 1.15rem;
        margin-top: 0.1rem;
    }

    .resume-sheet li {
        margin-bottom: 0.14rem;
        line-height: 1.22;
    }

    /* ===========================
    Skills
    =========================== */

    .skills-list {
        list-style: none;

        display: flex;
        flex-wrap: wrap;
        gap: 4px 14px;

        margin-top: 0.2rem;
    }

    .skills-list li {
        display: inline-flex;
        align-items: center;
        margin: 0;
    }

    .skills-list li::before {
        content: "•";
        margin-right: 6px;
    }

    /* ===========================
    Optional Utility Classes
    =========================== */

    .text-right {
        text-align: right;
    }

    .text-center {
        text-align: center;
    }

    .bold {
        font-weight: 700;
    }

    .italic {
        font-style: italic;
    }

    #tab-panel-resumeView {
    container-type: inline-size;
    overflow-x: hidden; /* No scrolling needed since it always fits */
    display: flex;
    justify-content: center;
    align-items: flex-start;
}

.resume-sheet {
    /* Scales fluidly up or down depending on the container width */
    transform: scale(min(1, calc((100cqw - 32px) / 816))); /* 32px accounts for wrapper padding */
    transform-origin: top center;
}
    </style>


"""