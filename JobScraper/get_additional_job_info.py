"""
Pipeline:
1) If it returns no job_requirement expected that it will return sections which we turn into job_requirements using the other pipeline
2) Put all the other data in whatever table it belongs in.
3) Add job_title and department to it and then perform vector embedding to find the seniority level and the categoryS 
"""
from util.dbmanager import get_db_connection
import asyncio
from MLModels.VectorEmbedder import VectorEmbedder
import torch
import numpy
from markdownify import markdownify as md
import re
from ashby.AshbyJobsInfo import AshbyJobsInfo
from lever.LeverJobsInfo import LeverJobsInfo
from greenhouse.GreenhouseJobsInfo import GreenhouseJobsInfo
import emoji
from CategorizeAndEmbed import CategorizeAndEmbed

import re

def sections_to_requirements(sections):
    ##Check thesaurus for more
    #Need to add LLM based where none of them match.
    partial_checks = ["require", "quali", "knowledg", "abilit", "skills", "experience","expert","need"] #expert->expertise
    exact_checks = [
                    "about you", "about the candidate","desribe you", "bring", "need", "have", 
                    "are", "desire", "ideal candidate","points","re"
                    "demands","necessity","want","competence","talent","capability"
                    ]
    pattern_parts = [re.escape(c) for c in partial_checks] + [r"\b" + re.escape(c) + r"\b" for c in exact_checks]
    combined_pattern = re.compile("|".join(pattern_parts), re.IGNORECASE)
    requirements = []
    for section in sections:
        header = section.get("header", "")
        if len(header)>40:
            continue
        clean_header = re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z\s]", " ", header)).lower().strip()
        if combined_pattern.search(clean_header):
            body = section.get("body", "").strip()
            requirements.append(f"{header}: {body}")
    return " ".join(requirements)

async def get_additonal_jobs_info():
    o=CategorizeAndEmbed()
    await o.initialize()

    await asyncio.gather(
            get_additonal_jobs_info_internal(o,AshbyJobsInfo,"ashbyhq"),
            get_additonal_jobs_info_internal(o,LeverJobsInfo,"lever"),
            get_additonal_jobs_info_internal(o,GreenhouseJobsInfo,"greenhouse"))

async def store_to_db(update_jobs_data):

    jobs_data_query="""
    Update jobs_data
    Set category_id=$4,
    seniority_id=$5,
    requirements=$6,
    requirements_vector=$7
    Where job_board=$1 
    And company_identifier=$2
    And job_id=$3;
    """
    async with get_db_connection() as conn:
        await conn.executemany(jobs_data_query,update_jobs_data)

async def get_additonal_jobs_info_internal(embedder,retriever,board):
    async with get_db_connection() as conn:
        async with retriever() as o:
            identifiers=[1]
            while len(identifiers)!=0:
                update_jobs_data=[]
                
                identifiers=await conn.fetch("""Select job_board,company_identifier,job_id, job_title
                        From jobs_data j
                        Where j.requirements is null
                        And j.job_board=$1
                        Limit 10""",board)
                identifiers = [dict(identifier) for identifier in identifiers]

                async for result in o.get_info(identifiers):
                    if "sections" in result:
                        requirements=sections_to_requirements(result["sections"])
                        result["requirements"]=requirements

                    categories=await embedder.categorize_and_embed(result["job_title"],result["requirements"])
                    update_jobs_data.append((result["job_board"],result["company_identifier"],result["job_id"],categories["category_id"],
                                                categories["seniority_id"],result["requirements"],categories["description_embedding"]))
                        
                await store_to_db(update_jobs_data)

def test_sections_to_requirements():
    sections=[{'header': 'About Abridge', 'body': 'Abridge was founded in 2018 with the mission of powering deeper understanding in healthcare. Our AI-powered platform was purpose-built for medical conversations, improving clinical documentation efficiencies while enabling clinicians to focus on what matters most—their patients. Our enterprise-grade technology transforms patient-clinician conversations into structured clinical notes in real-time, with deep EMR integrations. Powered by Linked Evidence and our purpose-built, auditable AI, we are the only company that maps AI-generated summaries to ground truth, helping providers quickly trust and verify the output. As pioneers in generative AI for healthcare, we are setting the industry standards for the responsible deployment of AI across health systems. We are a growing team of practicing MDs, AI scientists, PhDs, creatives, technologists, and engineers working together to empower people and make care make more sense. We have offices located in the Mission District in San Francisco, the SoHo neighborhood of New York, and East Liberty in Pittsburgh.'}, {'header': 'The Role', 'body': 'As the Clinical Success Director/Manager - Nursing, you will be at the forefront of defining, launching, and growing our generative AI platform for nurses. Your work will directly contribute to improving the cognitive burden associated with clinical documentation. You will collaborate with clients, partners, product managers, designers, machine learners, and healthcare professionals to bring to life products that bridge the gap between clinical conversations and actionable data. What You’ll Do Evaluate new product offerings and provide subject matter expertise to our product teams. Build and maintain relationships across customers, including onboarding users, listening to customer feedback, optimizing nursing workflows, and identifying opportunities for improved engagement and success. Design and recruit a council of trusted nurse advisors to guide product strategy and roadmap. Develop a use case-specific end-user survey and a set of success metrics to help communicate impact and value. Evangelize product capabilities and direction to prospective customers by creating sales collateral, conducting product demos, training, and more.'}, {'header': 'What You’ll Bring', 'body': '3+ years of experience as an RN, preferably in the inpatient setting Experience with electronic record systems (Epic is a definite plus) Passion for deeply understanding nursing workflows and improving inefficiencies Proven track record of leading successful initiatives from conception through launch Ability to build relationships with different layers of an organization, from front-line staff to executives Strong understanding of the healthcare industry, specifically clinical workflows and regulatory requirements Experience working with cross-functional teams in a fast-paced, startup environment ***This role requires 30% travel*** ***To be hired you must be based in the Central time zone ***'}, {'header': 'Why Work at Abridge?', 'body': "At Abridge, we’re transforming healthcare delivery experiences with generative AI, enabling clinicians and patients to connect in deeper, more meaningful ways. Our mission is clear: to power deeper understanding in healthcare. We’re driving real, lasting change, with millions of medical conversations processed each month. Joining Abridge means stepping into a fast-paced, high-growth startup where your contributions truly make a difference. Our culture requires extreme ownership—every employee has the ability to (and is expected to) make an impact on our customers and our business. Beyond individual impact, you will have the opportunity to work alongside a team of curious, high-achieving people in a supportive environment where success is shared, growth is constant, and feedback fuels progress. At Abridge, it’s not just what we do—it’s how we do it. Every decision is rooted in empathy, always prioritizing the needs of clinicians and patients. We’re committed to supporting your growth, both professionally and personally. Whether it's flexible work hours, an inclusive culture, or ongoing learning opportunities, we are here to help you thrive and do the best work of your life. If you are ready to make a meaningful impact alongside passionate people who care deeply about what they do, Abridge is the place for you."}, {'header': 'How we take care of Abridgers:', 'body': 'Generous Time Off : 14 paid holidays, flexible PTO for salaried employees, and accrued time off for hourly employees Comprehensive Health Plans : Medical, Dental, and Vision coverage for all full-time employees and their families. Generous HSA Contribution : If you choose a High Deductible Health Plan, Abridge makes monthly contributions to your HSA. Paid Parental Leave : Generous paid parental leave for all full-time employees. Family Forming Benefits: Resources and financial support to help you build your family. 401(k) Matching : Contribution matching to help invest in your future. Personal Device Allowance : Tax free funds for personal device usage. Pre-tax Benefits: Access to Flexible Spending Accounts (FSA) and Commuter Benefits. Lifestyle Wallet : Monthly contributions for fitness, professional development, coworking, and more. Mental Health Support : Dedicated access to therapy and coaching to help you reach your goals. Sabbatical Leave : Paid Sabbatical Leave after 5 years of employment. Compensation and Equity : Competitive compensation and equity grants for full time employees. ... and much more!'}, {'header': 'Equal Opportunity Employer', 'body': 'Abridge is an equal opportunity employer and considers all qualified applicants equally without regard to race, color, religion, sex, sexual orientation, gender identity, national origin, veteran status, or disability. We provide reasonable accommodations throughout the interview process. If you need reasonable accommodation in applying, interviewing, completing any assessment or otherwise participating in the employee selection process, please contact us at accommodations@abridge.com'}, {'header': 'Staying safe - Protect yourself from recruitment fraud', 'body': 'We are aware of individuals and entities fraudulently representing themselves as Abridge recruiters and/or hiring managers. Abridge will never ask for financial information or payment, or for personal information such as bank account number or social security number during the job application or interview process. Any emails from the Abridge recruiting team will come from an @ abridge.com email address. You can learn more about how to protect yourself from these types of fraud by referring to this article . Please exercise caution and cease communications if something feels suspicious about your interactions.'}]
    x=sections_to_requirements(sections)
    print(x)

if __name__=="__main__":
    asyncio.run(get_additonal_jobs_info())
                
