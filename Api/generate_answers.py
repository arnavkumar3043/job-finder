from typing import Literal, Optional, List, Union, Any
from pydantic import create_model, Field
from google import genai
from google.genai import types

from Api.util import description_storage

async def mock_generate_answers(questions,payload):
    rval=[]
    for question in questions:
        insertion={}
        insertion["id"]=question["id"]
        insertion["specific_type"]=question["specific_type"]
        if question["generic_type"]=="text":
            insertion["answer"]="hello"
        elif question["generic_type"]=="multiValueSelectIndividual":
            insertion["answer"]=question["options"][0]
        elif question["generic_type"]=="multiValueSelectMultiple":
            insertion["answer"]=[question["options"][0],question["options"][1]]
        else:
            continue
        rval.append(insertion)
    return rval

async def generate_answers(questions,payload):
    DynamicSurveyResponse = build_dynamic_survey_model(questions)
    client = genai.Client()
    job_description=await description_storage.get(payload.identifier)
    prompt = f"""
    Please provide answers for each of the following fields/questions. 
    For choice questions, you must pick strictly from the available options.
    job description: {job_description}
    user experience: {payload.user_experience_data}
    user data: {payload.user_additional_data}
    """

    # Call Gemini enforcing the dynamic schema
    response = await client.aio.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DynamicSurveyResponse,
            temperature=0.1,
        ),
    )
    print(response.usage_metadata)
    return format_llm_response(response.parsed,questions)
# Assuming 'response_data' is the parsed Pydantic model instance (e.g., response.parsed)
# or a standard dictionary from response.json()

def format_llm_response(response_obj, questions_payload):
    # If using response.parsed from Gemini, convert it to a dict:
    if hasattr(response_obj, "model_dump"):
        resp_dict = response_obj.model_dump()
    else:
        resp_dict = response_obj # if it's already a dict

    rval = []
    for q in questions_payload:
        q_id = q["id"]
        
        # Build the entry matching your desired output format
        insertion = {
            "id": q_id,
            "specific_type": q["specific_type"],
            "answer": resp_dict.get(q_id)
        }
        rval.append(insertion)
        
    return rval

def build_dynamic_survey_model(questions: List[dict]):
    fields = {}
    for q in questions:
        q_id = q["id"]
        g_type = q["generic_type"]
        options = q["options"]
        question_text=q["question"]
        if g_type == "text":
            field_type = Optional[str]
            
        elif g_type == "multiValueSelectIndividual" and options:
            allowed_literals = Literal[tuple(options)]
            field_type = Optional[allowed_literals]
            
        elif g_type == "multiValueSelectMultiple" and options:
            allowed_literals = Literal[tuple(options)]
            field_type = Optional[List[allowed_literals]]
            
        else:
            field_type = Optional[str]
        if options:
            description=f"Answer for {question_text}. Options: {options}"
        else:
            description=f"Answer for {question_text}."
        fields[q_id] = (field_type, Field(description=description))
    return create_model("DynamicSurveyResponse", **fields)