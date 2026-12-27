from enum import Enum
from functools import reduce
from operator import or_
from typing import Literal
from GeminiApiKey import GeminiApiKey
from google import genai
from google.genai import types
import json
from pydantic import create_model, BaseModel, Field
import copy
import asyncio

from Api.get_resume_height import get_resume_height
from Api.util import description_storage, ResumePayload

MAX_RESUME_HEIGHT = 1021
MIN_RESUME_HEIGHT=960

async def mock_generate_resume(payload):
    value= [{'section': 'Summary', 'value': 'Fourth-year Engineering student, specializing in AI/Robotics, full-stack development. Proficient in Python, C++, TypeScript, SQL. Proven ability in research, system design, and project execution.', 'sectionType': 'Text'}, {'section': 'Skills', 'value': ['Python', 'C++', 'TypeScript', 'SQL', 'C#', 'JavaScript', 'React', 'Flask', 'Node.js', 'Arduino', 'ESP32', 'Solidity', 'MATLAB', 'KiCad', 'PCB Design', 'LTspice', 'AI/ML', 'IoT', 'Robotics', 'Signal Processing', 'API Development', 'System Design'], 'sectionType': 'BulletPoint'}, {'section': 'Education', 'value': [{'title': 'University of Alberta', 'subHeader1': 'BSc in Engineering (2023 - Present)', 'description': ['3.8 GPA']}], 'sectionType': 'TwoPointExperience'}, {'section': 'Experience', 'value': [{'title': 'Undergraduate Student Researcher', 'subHeader1': 'University of Alberta', 'subHeader2': 'Apr 2025 – Aug 2025', 'subHeader3': 'Edmonton, AB', 'description': ['Developed multi-agent orchestration for smart grid tasks, integrating LLM reasoning with power system tools.', 'Implemented real-time forecasting and load distribution models for grid optimization.', 'Enabled dynamic grid topology and element modification for flexible system management.', 'Automated Optimal Power Flow (OPF) optimization, including robust error handling and result extraction.', 'Gained familiarity with RAG, vector search, and vector databases, applying concepts in agentic AI.', 'Authored manuscript for academic journal publication as the main technical contributor.']}], 'sectionType': 'FourPointExperience'}, {'section': 'Projects', 'value': [{'title': 'Handy Robot', 'subHeader1': 'subheader1', 'description': ['Developed Handy Robot, a customizable prosthetic control system bridging hardware and software for adaptive assistive care.', 'Designed backend API + server architecture (Python, Flask) enabling seamless mapping of diverse biosignals (EMG, fingers) to custom actions.', 'Integrated hardware sensors (Arduino, C++) with prosthetic systems and an intuitive UI (React) for real-time gesture remapping by users.', 'Leveraged Custom Hardware Prototyping, API Development, and Signal Processing for a future-proof, adaptable solution.']}, {'title': 'SafeSys', 'subHeader1': 'subheader1', 'description': ['Engineered SafeSys, a smart IoT locker security system using Arduino and multiplexer circuits for real-time status detection.', 'Developed a Flask web server (Python) and React Native mobile app (TypeScript, JavaScript) for real-time alerts and admin monitoring.']}, {'title': 'UniCrypt', 'subHeader1': 'subheader1', 'description': ['Developed UniCrypt, an Ethereum-based (Solidity) contract for on-chain storage of campus crypto, event tickets, and access keys.', 'Linked student OneCard IDs to blockchain wallets for secure authentication in payments, door access, and attendance tracking.', 'Built a React Native app for managing blockchain assets, crypto payments, and ticket verification.', 'Engineered IoT Verification Circuits (C++, ESP32) to authenticate blockchain assets for physical access control and automated logging.']}, {'title': 'Magnetic Actuation in Surgical Robots', 'subHeader1': 'subheader1', 'description': ['Conducted research on magnetic actuation for surgical robots, formalizing equations for magnetic dipole-dipole interactions.', ]}], 'sectionType': 'TwoPointExperience'}]
    return value

class Point(BaseModel):
    point: str
    importance: int = Field(
        ..., 
        ge=0, 
        le=10
    )

def create4PointExperience(
    headerEnum,
    subHeader1Enum,
    subHeader2Enum,
    subHeader3Enum,
    model_name
):
    return create_model(
        model_name,
        title=(headerEnum, ...),
        subHeader1=(subHeader1Enum, ...),
        subHeader2=(subHeader2Enum, ...),
        subHeader3=(subHeader3Enum, ...),
        description=(list[Point] | None, None),
        importance=(int, Field(..., ge=0, le=10))
    )


def create4PointExperienceSection(section):
    DynamicHeaderEnum = Enum(
        f"{section.section}HeaderEnum",
        {part.title: part.title for part in section.value}
    )

    DynamicsubHeader1Enum = Enum(
        f"{section.section}subHeader1Enum",
        {part.subHeader1: part.subHeader1 for part in section.value}
    )

    DynamicsubHeader2Enum = Enum(
        f"{section.section}subHeader2Enum",
        {part.subHeader2: part.subHeader2 for part in section.value}
    )

    DynamicsubHeader3Enum = Enum(
        f"{section.section}subHeader3Enum",
        {part.subHeader3: part.subHeader3 for part in section.value}
    )

    ItemModel = create4PointExperience(
        DynamicHeaderEnum,
        DynamicsubHeader1Enum,
        DynamicsubHeader2Enum,
        DynamicsubHeader3Enum,
        f"{section.section.replace(' ', '')}Item"
    )

    section_literal = Literal[section.section]

    return create_model(
        f"{section.section.replace(' ', '')}Section",
        section=(section_literal, section.section),
        value=(list[ItemModel], ...),
    )


def create2PointExperience(enum1_type,enum2_type, model_name):
    return create_model(
        model_name,
        title=(enum1_type, ...),
        subHeader1=(enum2_type, ...),
        description=(list[Point] | None, None),
        importance=(int, Field(..., ge=0, le=10)),
    )


def create2PointExperienceSection(section):
    enum1_type = Enum(
        f"{section.section}HeaderEnum",
        {part.title: part.title for part in section.value},
    )
    enum2_type = Enum(
        f"{section.section}subHeaderEnum",
        {part.subHeader1: part.subHeader1 for part in section.value},
    )

    item_model = create2PointExperience(
        enum1_type,
        enum2_type,
        f"{section.section.replace(' ', '')}Item",
    )

    section_literal = Literal[section.section]

    return create_model(
        f"{section.section.replace(' ', '')}Section",
        section=(section_literal, section.section),
        value=(list[item_model], ...),
    )


def createSentenceSection(section):
    section_literal = Literal[section.section]

    return create_model(
        f"{section.section.replace(' ', '')}Section",
        section=(section_literal, section.section),
        value=(str, ...),
        importance=(int, Field(..., ge=0, le=10)),
    )


def createPointsSection(section):
    section_literal = Literal[section.section]

    return create_model(
        f"{section.section.replace(' ', '')}Section",
        section=(section_literal, section.section),
        value=(list[str], ...),
        importance=(int, Field(..., ge=0, le=10))
    )


def createResume(user_experience_data):
    section_models = []

    for section in user_experience_data:
        if section.sectionType == "FourPointExperience":
            section_models.append(create4PointExperienceSection(section))

        elif section.sectionType == "TwoPointExperience":
            section_models.append(create2PointExperienceSection(section))

        elif section.sectionType == "BulletPoint":
            section_models.append(createPointsSection(section))

        elif section.sectionType == "Text":
            section_models.append(createSentenceSection(section))

    # Create a union of all section models
    SectionUnion = reduce(or_, section_models)

    ResumeModel = create_model(
        "Resume",
        job_description=(
            str,
            Field(description="""
            Summarize the job description, be as concise as possible no sentences are required.
            Just make it clear what the job is looking for from hard skills to soft skills to 
            personality.
            """),
        ),
        resume=(list[SectionUnion], ...),
    )

    return ResumeModel

def clean_up(x):
    if isinstance(x, dict):
        # Remove the key 'k' and clean nested values recursively
        remaining = {k: clean_up(v) for k, v in x.items() if k.lower() != "importance"}
        
        # If exactly one item remains, extract its value as a string
        if len(remaining) == 1:
            val = next(iter(remaining.values()))
            return str(val) if val is not None else ""
            
        return remaining
        
    elif isinstance(x, list):
        return [clean_up(item) for item in x]
        
    else:
        return x

def remove_importance(data, level: int) -> bool:
    """
    Removes ALL items matching the exact importance level across the data structure.
    Returns True if anything was removed, False otherwise.
    """
    removed_any = False
    if isinstance(data,tuple):
        data=list(data)

    if isinstance(data, list):
        for i in range(len(data) - 1, -1, -1):
            item = data[i]
            if isinstance(item, (dict, list)):
                if remove_importance(item, level):
                    removed_any = True
            if isinstance(item, dict):
                if item.get("importance") == level or item.get("priority") == level:
                    data.pop(i)
                    removed_any = True

    elif isinstance(data, dict):
        for key, value in list(data.items()):
            if isinstance(value, (dict, list)):
                if remove_importance(value, level):
                    removed_any = True
            elif isinstance(value, dict):
                if value.get("importance") == level or value.get("priority") == level:
                    # If it's a field inside a dict matching the level, clear or remove it
                    del data[key]
                    removed_any = True

        # Check the dictionary root itself
        if data.get("importance") == level or data.get("priority") == level:
            removed_any = True

    return removed_any


def remove_incremental(data, level: int) -> bool:
    """
    Removes EXACTLY ONE item at the given importance level.
    Prioritizes removing individual bullet points/nested items first before 
    tearing down parent blocks. 
    Returns True if a single item was removed, False if nothing left at this level.
    """
    
    # Pass 1: Surgical strike specifically for nested bullet points or child items first
    def remove_single_child(node) -> bool:
        if isinstance(node, list):
            for i in range(len(node) - 1, -1, -1):
                item = node[i]
                # If this item matches the level and is a leaf/bullet point (or dict)
                if isinstance(item, dict):
                    if item.get("importance") == level or item.get("priority") == level:
                        node.pop(i)
                        return True
                    # Recurse deeper into children fields (like bullet lists)
                    if remove_single_child(item):
                        return True
                elif isinstance(item, list):
                    if remove_single_child(item):
                        return True
        elif isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, (dict, list)):
                    if remove_single_child(value):
                        return True
        return False

    # Try removing a single child/bullet point first
    if remove_single_child(data):
        return True
    
    def remove_single_container(node) -> bool:
        if isinstance(node, list):
            for i in range(len(node) - 1, -1, -1):
                item = node[i]
                if isinstance(item, dict):
                    if item.get("importance") == level or item.get("priority") == level:
                        node.pop(i)
                        return True
                    if remove_single_container(item):
                        return True
        elif isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, (dict, list)):
                    if remove_single_container(value):
                        return True
        return False

    return remove_single_container(data)

async def prune_with_binary_search(data: dict, level: int) -> dict:
    """
    Counts removable items at a given level, uses binary search to test 
    different counts of remove_incremental, and returns the valid state 
    that has the maximum height closest to MAX_RESUME_HEIGHT 
    while staying above MIN_RESUME_HEIGHT.
    """
    
    def count_items_at_level(node, target_level) -> int:
        count = 0
        if isinstance(node, list):
            for item in node:
                if isinstance(item, dict):
                    if item.get("importance") == target_level or item.get("priority") == target_level:
                        count += 1
                    count += count_items_at_level(item, target_level)
                elif isinstance(item, list):
                    count += count_items_at_level(item, target_level)
        elif isinstance(node, dict):
            if node.get("importance") == target_level or node.get("priority") == target_level:
                count += 1
            for value in node.values():
                if isinstance(value, (dict, list)):
                    count += count_items_at_level(value, target_level)
        return count

    max_removals = count_items_at_level(data, level)
    
    low = 0
    high = max_removals
    
    best_candidate = copy.deepcopy(data)
    best_height = -1

    while low <= high:
        mid = (low + high) // 2
        
        # Test a fresh copy with 'mid' number of incremental removals
        candidate = copy.deepcopy(data)
        for _ in range(mid):
            remove_incremental(candidate, level)
            
        height = await get_resume_height(candidate)
        
        # If the height is valid (within acceptable global bounds)
        if MIN_RESUME_HEIGHT <= height <= MAX_RESUME_HEIGHT:
            # Check if this height is closer to MAX_RESUME_HEIGHT than our previous best
            if height > best_height:
                best_height = height
                best_candidate = candidate
            
            # Try to see if removing fewer items gives us an even higher height closer to max
            high = mid - 1
            
        elif height > MAX_RESUME_HEIGHT:
            # Too tall: we didn't remove enough items, so we need to remove more
            low = mid + 1
        else:
            # Too short (below MIN_RESUME_HEIGHT): we removed too many items, so we need fewer removals
            high = mid - 1

    return best_candidate

async def generate_resume(payload):
    ResumeModel = createResume(payload.user_experience_data)

    #print(ResumeModel.model_json_schema())
    client = genai.Client(api_key=GeminiApiKey())
    config=genai.types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=ResumeModel,
)
    response =await client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=resume_prompt(payload.user_experience_data,payload.text),
        config=config,
    )
    print(response.usage_metadata)
    response=json.loads(response.text)
    description_storage.set(payload.identifier,response["job_description"])
    print(response["job_description"])
    response=response["resume"]
    for section in response:
        if type(section["value"])==str:
            section["sectionType"]="Text"
        elif isinstance(section["value"], list) and all(isinstance(x, str) for x in section["value"]):
            section["sectionType"] = "BulletPoint"
        elif "subHeader3" in section["value"][0]:
            section["sectionType"]="FourPointExperience"
        elif "subHeader1" in section["value"][0]:
            section["sectionType"]="TwoPointExperience"

    prev=copy.deepcopy(response)
    current=response
    current_importance=0
    prev_importance=0
    while True:
        height=await get_resume_height(current)
        if height<=MAX_RESUME_HEIGHT and height >=MIN_RESUME_HEIGHT:
            return clean_up(current)
        elif height>MAX_RESUME_HEIGHT:
            prev=copy.deepcopy(current)
            prev_importance=current_importance
            while (prev==current):
                remove_importance(current,current_importance)
                current_importance+=1
        elif height<MIN_RESUME_HEIGHT:
            if current!=prev: #If the very original is not less than size
                prev=await prune_with_binary_search(prev,prev_importance)
            return clean_up(prev)

def resume_prompt(resumeInput,jobDescription):
    return f"""
You are an expert technical resume writer and career strategist. Your task is to transform the provided raw resume information into a high-impact, professional, and rigidly structured **two-page resume** using `{resumeInput}`. 
Align the user's resume with this job description {jobDescription}
To ensure the final output fits on a single page without sacrificing quality, every section, experience entry, sentence, and bullet point must be systematically evaluated and assigned an explicit **Importance Score**.

---

Assign an **Importance Score** using a scale from **1 to 10** with 10 being the most important (strive to utilize the **full range** of scores to create clear differentiation).
Importance should refer to what is most important to get the individual the job.

1. **Hierarchy & Logic Constraints:**
   * **Experience-Level Rule:** The importance score of an overarching experience entry *must* be greater than or equal to the importance scores of its individual bullet points. (It is logically nonsensical to remove an entire job before removing its individual lines).
   * **Distribution:** Use high scores (8-10) for core technical contributions, quantifiable achievements, and direct domain experience. Use mid-to-lower scores (1-6) for secondary projects, auxiliary coursework, or minor extracurriculars that are expendable if space is constrained.

2. **Cross-Sectional Synthesis:**
   * You are authorized to pull, adapt, and synthesize details across different sections if doing so strengthens the narrative, clarifies technical impact, or unifies disparate skill sets.

3. **STAR Method & Modularity:**
   * Every bullet point must be concise, punchy, and structured using the **STAR method** (Situation, Task, Action, Result) where applicable, ensuring quantifiable metrics are highlighted.
   * Bullet points must be **modular and independent**. If a single bullet point is trimmed to save space, the remaining bullets for that experience must still stand alone as effective and complete statements.
"""

if __name__ == "__main__":
    user_experience_data = [
    {
        "section": "Summary",
        "sectionType": "Text",
        "value": "Forth year Engineering Student"
    },
    {
        "section": "Skills",
        "sectionType": "BulletPoint",
        "value": "Python, TypeScript, C++, SQL, C#, AI, BigData, Serial Winning"
    },
    {
        "section": "Education",
        "sectionType": "TwoPointExperience",
        "value": [
            {
                "title": "University of Alberta",
                "subHeader1": "BSc in Engineering (2023 - Present)",
                "description": "3.8 GPA, top 1500 student in Alberta"
            },
            {
                "title": "Strathcona High School",
                "subHeader1": "High School Diploma (2019 - 2023)",
                "description": ""
            }
        ]
    },
    {
        "section": "Experience",
        "sectionType": "FourPointExperience",
        "value": [
            {
                "title": "Undergraduate Student Researcher",
                "subHeader1": "University of Alberta",
                "subHeader2": "Apr 2025 – Aug 2025",
                "subHeader3": "Edmonton, AB",
                "description": "    Key Features:\n      - Multi-agent orchestration for smart grid tasks, combining LLM reasoning with power system tools.\n      - Real-time forecasting and load distribution models.\n      - Dynamic grid topology and element modification.\n      - Automated OPF optimization with error handling and result extraction.\n      - Visualization capabilities for grid operators.\n      - Gained familarity with RAG, vector search and vector databases\n    Impact:\n      - Grid Operators: Improved ability to forecast loads, predict topology issues, and optimize performance.\n      - Researchers: Demonstrates the viability of Agentic AI in high-stakes, real-world engineering applications.\n      - Broader AI: Showcases how LLMs can evolve from passive responders to active agents in control systems.\n    Publication:\n      - Manuscript in preparation for academic jounrnal as the main technical contributer"
            },
            {
                "title": "Mathnasium Instructor",
                "subHeader1": "Mathnasium",
                "subHeader2": "Dec 2022 – Apr 2023",
                "subHeader3": "Edmonton, AB",
                "description": "Tutored students in mathematics and helped them build problem-solving skills."
            },
            {
                "title": "Soccer Referee",
                "subHeader1": "Subheader1",
                "subHeader2": "Subheader2",
                "subHeader3": "Subheader3",
                "description": "    Officiated matches ranging from local amateur leagues to semi-professional exhibitions. \n    Applied FIFA’s Laws of the Game consistently across varying levels of play, adapting \n    communication and management styles to different age groups, skill levels, and game \n    intensities. Ensured player safety through proactive foul recognition, disciplinary \n    enforcement, and conflict resolution. Managed players and coordinated \n    with fellow referees. Developed expertise in situational awareness, fast decision-making, and maintaining \n    authority under pressure."
            }
        ]
    },
    {
        "section": "Projects",
        "sectionType": "TwoPointExperience",
        "value": [
            {
                "title": "Handy Robot",
                "subHeader1": "subheader1",
                "description": "We developed Handy Robot, a customizable prosthetic control system that bridges the hardware and software divide. \n    Our backend API + server architecture allows users to map any input signal combination (fingers, EMG, cheek flex, \n    or future biosensors) to custom actions. Signals can be added or removed seamlessly, making the system future-proof \n    and highly adaptable. Hardware sensors integrate with prosthetic and mechanical systems, while our intuitive UI \n    empowers patients and caregivers to remap gestures and controls in real-time. Unlike existing rigid solutions, \n    Handy Robot adapts as the disease progresses, enabling personalized, evolving assistive care. The backend was built \n    using python and the hardware devices were programmed using C++\n    Technologies Used: Python | Flask | React | Node.js | Arduino | EMG Sensors | Custom Hardware Prototyping | \n    API Development | Signal Processing | Simulation Software"
            },
            {
                "title": "SafeSys",
                "subHeader1": "subheader1",
                "description": " We built a smart locker security system powered by Arduino and 4x1 multiplexer circuits with magnetic switches to \n    detect locker status (open/closed). Data is transmitted to a Flask-based web server and integrated with a React Native \n    mobile app for real-time notifications and suspicious activity reporting. Admins can monitor lockers across the network, \n    while students receive instant alerts when their lockers are accessed. We used an oscilloscope and Analog Discovery 2 \n    to design and validate our circuits, ensuring precise functionality. The system seamlessly combines IoT hardware, \n    backend infrastructure, and cross-platform mobile software. Also implemented an SQL server to store locker status\n    and store user information. \n    Technologies Used: Arduino | C++ | Flask | Python | React Native | Typescript | JavaScript | Expo.io | Firebase | \n    Analog Discovery 2 | Oscilloscope | Android |SQL"
            },
            {
                "title": "UniCrypt",
                "subHeader1": "subheader1",
                "description": "    Our Ethereum-based Solidity contract allows students to store campus crypto, event tickets, and access keys on-chain. \n    Students' OneCard IDs are linked to their blockchain wallets, enabling seamless authentication for payments, door access, and attendance \n    tracking. A user-friendly app, built using React Native, allows students to manage their blockchain assets, make crypto payments, and verify \n    event tickets. We also built an IoT Verification Circuit, a physical device that authenticates blockchain assets for door access, event entry,\n    and automated attendance logging. This has built using C++, ESP 32. It worked by scanning the user's card and then prompting them to click buttons \n    which would then check access and depending on that it would print different messages alongside with different button sounds. We also built another circuit for \n    completing payments like for a credit card scanner. It would prompt the user to enter the ammount then it would allow the user to scan the ammount. This was built\n    using C++ and ESP 32."
            },
            {
                "title": "Magnetic Actuation in Surgical Robots",
                "subHeader1": "subheader1",
                "description": "    Conducted Research on magnetic acutation in surgical robots\n    We identified and formalized key equations governing magnetic dipole-dipole interactions, \n    then derived three mathematical solutions for driving a small internal magnet in controlled \n    circular motion using a larger external magnet. MATLAB simulations were developed for all \n    solutions, providing visualization and validation of their feasibility. The models are being \n    prepared for presentation at a research poster competition.\n    Technologies Used: MATLAB | Magnetic Dipole Modeling | Simulation | Control Theory"
            },
            {
                "title": "EECERT FireAlarm",
                "subHeader1": "subheader1",
                "description": "    Designed a fire alarm circuit using KiCad for schematic capture and PCB layout. \n    The design included breadboarding for initial validation, simulation in LTspice to \n    confirm behavior and final PCB routing. \n    After fabrication, the board was soldered and tested to meet functional requirements.\n    Technologies Used: KiCad | LTspice | Arduino | Breadboarding | PCB Design & Routing | Soldering"
            }
        ]
    }
]
    payload=ResumePayload(job_board="ashby",text="",identifier="",user_experience_data=user_experience_data)
    print(asyncio.run(generate_resume(payload)))