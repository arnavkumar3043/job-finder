# ToDo
4) Add maximum size checking for User_additional and user_experience
5) Add stuff for user additional prompt
6) Improve Web extension so it says automations remaining
7) Add stripe payments using webhooks

https://docs.stripe.com/ips
https://docs.stripe.com/webhooks

# Next Steps
Use SOC code to get higher categories. Delete management category completly. Use ollama thing to force it to choose a specific category.
1) Need to switch to Ollama and use that for inference purposes. 
2) Download the Qwen-4B Instruct and the embedding model, try smaller too. Maybe eventually resume model.
3) Redefine categorization. Pass in job description category and then just get the top 10 results then pass it into Qwen Instruct. Same with seniority
2) Can we use this one: IEITYuan/Yuan-embedding-2.0-en 0.6B params good on clust STS and retrieval

1) Analyse competitors. Figure out what to do on autoapplying side
2) Time to start moving to VM so we can try stuff like:
    - Test how it works on ORACLE IP address
    - Get training data for vector embedder.
    - Update the requirements parser to have LLM elements.

126MB for getting all the lever companies. +2.8MB total for verifying each one. Each job page scrape takes 2MB assume 4000 companies thats 8GB.

# Design
Frontend: Host it on Vercel or Cloudflare Pages for $0. It takes 2 minutes to set up and requires zero server maintenance.

Backend Worker: Run your Playwright browser scripts and your queue management loop on the Oracle Always Free ARM VM ($0).

Database: Use Supabase or Neon for your free serverless PostgreSQL database ($0).

Job categories
https://www.onetonline.org/find/all

For Oracle Cloud Infrastructure (OCI), outbound network data transfer (egress) is completely free up to \(10\text{ TB}\) per month across all of your Always Free cloud services. Ingress (inbound) traffic is entirely free and unlimited.

Each Board has to have a get jobs script

Can summarize job data that user inputs and job description.

Also can add extension for captcha solving. -> if needed most likely cloakbrowser will defeat the need.

all-MiniLM-L6-v2. Local host open source model
# Oracle Cloud
Offers 24GB RAM free 10TB network I/O and 4 CPUs.
# Cloackbrowser
Pass humanize=True to make all mouse, keyboard, and scroll interactions indistinguishable from real users. All Playwright calls (page.click(), page.fill(), page.type(), page.mouse.*, page.keyboard.*, Locator API) and Puppeteer calls (page.click(), page.type(), page.mouse.*, page.keyboard.*, ElementHandle API) are automatically replaced with human-like equivalents. No code changes needed.

Note (Playwright): Always use page.click(selector), page.type(selector, text), page.hover(selector), or page.locator(selector).* — these go through the full humanize pipeline. Avoid page.query_selector() — ElementHandle objects bypass all patches, so mouse movement teleports, keyboard events fire without timing, and scroll has no human curve.

# AWS
Fails because takes too much RAM on servers.
The AWS Lambda free tier includes one million free requests per month and 400,000 GB-seconds of compute time per month, usable for functions powered by both x86, and Graviton2 processors, in aggregate. Additionally, the free tier includes 100GiB of HTTP response streaming per month, beyond the first 6MB per request, which are free. 
Database cols: fullurl, job title, job location. full url removes duplicates.

[ Frontend: S3 / CloudFront ] ──> [ API Gateway + WAF ] ──> [ Core Backend Lambda ] ──> [ Worker Lambdas ]

                                                                     │
                                                                     └───> [ Private RDS Postgres ]
# Job Scraper
### Lever
Using web archive csx we get much more than common crawl at least 1,400 more. With only 26 missing from common crawl to web archive. It takes 146MB to get all the data though just for csx. It would take 5GB/month in traffic to do every day. 750 bytes to do validation *9000 sites=6.5MB
### Ashby
Using web archive csx we get much more than common crawl. With only 61 missing from common crawl to web archive. It takes 250MB to get all the data just for csx. It would take 8.2GB/month in traffic to do every day.  731 bytes to do validation for each company.

# Database Design
## Design 1
No need to use this design.
DynamoDB
We have the user search for tags which are just the individual words in the title+location. We have a seperate DB that maps this to number of jobs with same tags.

We store job_title, location, job_id(maybe custom made).
Make the jobid. jobBoard,company,tags=[] PK:job board SK: company+jobId, so we can easily go section by section when replacing.
secondary index PK: tag.

When we actually do the search which is when the user says I want to apply for these jobs. We take the one with the lowest count of the tags and search for that one
and then check all the ones that match that condition.

Updating DB:

## Design 2
PostgreSQL
Table 1
jobId,location(country,province,city),section(based on onet),seniority. PK jobId. Index on jobId. Index on section,seniority,location 

We extract the seniority by parsing the job title and use a lookup table

Table 2
sectionName,section(based on onet), vector embedding. Create vector cluster on the vector embedding.

Table 3
email, pwd(hashed),fullName,linkedIn,portfolioLink, jobsAppliedTo:json(b)
You don't actually have to choose between flat relational tables and NoSQL JSON arrays. PostgreSQL natively supports a data type called JSONB, which allows you to store, index, and query unstructured JSON arrays directly inside a standard table column.

Frontend will send section(based on onet) then we can do quering as we wish. On startup we send the text section and the name section.

When we scrape jobs we will get the vector embedding do the cosine similarity and extra the section. Then we extra the level based on keywords in the title.

Goals
1) For each url enter it and bot auto applies to it
Can't use APIs as that makes it very difficult to complete captchas.
# Workday
### Job Scraping

https://imax.wd10.myworkdayjobs.com/en-US/IMAX-Careers

https://cogeco.wd3.myworkdayjobs.com/en-US/Cogeco_Careers

https://talentmanagementsolution.wd3.myworkdayjobs.com/JonasSoftwareCanada/job/Remote-Canada-ON/Web-Developer_R51070
https://talentmanagementsolution.wd3.myworkdayjobs.com/JonasSoftwareCanada/job/Toronto-GTA/Jonas-Fall-Internship---Various-Departments_R45877-2
https://wd3.myworkdaysite.com/recruiting/magna/Magna/job/Newmarket-Ontario-CA/Software-Engineering-Co-op_R00238361

Need to do https://{x}.wd{y}.myworkdayjobs.com/en-US/{x}-Careers

Need to find out if it will every go greater than 10 for y. This is the shortest url we can search for

You will find this image below. It is easily scrapable from here. Is the job id unique? Currently for cogeco the lowest is: JR9286. See once that gets deleted if that comes back
<img src="image.png" alt="alt text" width="1000">
###Automation
All of them follow the same 5-6 page format. 


# OracleCloud
### Job Scraping

https://emit.fa.ca3.oraclecloud.com/hcmUI/CandidateExperience -WSP
https://fa-evmr-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience  -Nokia
Once we get here it is easy but there are so many jobs

-Difficult to figure out scraping way to get the urls
-Entering the information is also difficult

# ashbyhq
### Job Scraping

https://jobs.ashbyhq.com/cohere

https://jobs.ashbyhq.com/redcan

if text above contains name but not First Name or Last Name then insert name

-Super Easy to scrape

-Easy to fill out to

# DayForce
### Job Scraping

https://jobs.ashbyhq.com/cohere

https://jobs.ashbyhq.com/redcan

-Super Easy to scrape

-Easy to fill out to

# Lever.co
### Job Scraping

https://jobs.lever.co/altaml/ --contains post Secondary Source Question

https://jobs.ashbyhq.com/redcan

-Super Easy to scrape

-Easy to fill out to

-look in each section-page-application-form
if it is for a resume complete the resume one for that block
else it is a text box or a normal box

# Greenhouse
### Job Scraping

https://job-boards.greenhouse.io/momentumfinancialservicesgroup
https://job-boards.greenhouse.io/xai

-Super Easy to scrape

-Easy to fill out to

-Need to do something different for the combo box etc but thats fine
# Fitii?
# Lighthouse hiring
