from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from Api.generate_answers import mock_generate_answers, generate_answers
from test.leverApplication import get_all_questions as lever_questions
from test.ashbyApplication import get_all_questions as ashby_questions
from Api.generate_resume import mock_generate_resume, generate_resume
from Api.util import FormPayload,ResumePayload, page_pool
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from playwright.async_api import async_playwright, Browser, Page

"""
3. **Start the server using Uvicorn:**
   In your terminal, run:
   ```bash
   uvicorn Api.main:app
    Can't do reload as that messes with playwright
(Explanation of the command: main is your python file name, app is the FastAPI instance inside the file, and 
--reload tells the server to auto-restart whenever you save changes to your code).
"""

@asynccontextmanager
async def lifespan(app: FastAPI):
    # These are local variables, but the shutdown code below can still see them!
    print("Starting Playwright and initializing page pool...")
    playwright_instance = await async_playwright().start()
    browser_instance = await playwright_instance.chromium.launch(headless=True)
    
    for _ in range(3):
        page = await browser_instance.new_page()
        await page_pool.put(page)
        
    yield  # <-- App runs here. When it stops, execution resumes right below.
    
    # --- SHUTDOWN: Full access to playwright_instance & browser_instance ---
    print("Closing browser pool...")
    while not page_pool.empty():
        page = await page_pool.get()
        await page.close()
        
    await browser_instance.close()
    await playwright_instance.stop()

app = FastAPI(lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    print("--- VALIDATION ERROR ---")
    print(exc.errors())  # Shows which fields failed and why
    print(exc.body)  # Shows the raw data your backend received
    print("------------------------")
    return JSONResponse(
        status_code=422, content={"detail": exc.errors(), "body": exc.body}
    )

origins = [
    "http://localhost",
    "http://localhost:3000",  # Common React/Vite port
    "http://localhost:5173",  # Another common Vite port
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    #allow_origins=origins,     # Allows specified local ports
    allow_origin_regex="(.*)?",
    allow_credentials=True,
    allow_methods=["*"],       # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],       # Allow all headers
)

@app.post("/automate_application")
async def automate_application_api(payload: FormPayload):
    if payload.job_board=="ashby":
        questions=ashby_questions(payload.html)
    elif payload.job_board=="lever":
        questions=lever_questions(payload.html)
    # payload.html is already validated and typed as a string
    answers=await mock_generate_answers(questions,payload)
    return JSONResponse(
    content={"data": answers, "message": "Success"}, 
    status_code=status.HTTP_200_OK
)

@app.post("/generate_resume")
async def generate_resume_api(payload: ResumePayload):
    # payload.html is already validated and typed as a string
    return JSONResponse(
    content={"message": "Success","data":await mock_generate_resume(payload)}, 
    status_code=status.HTTP_200_OK
)