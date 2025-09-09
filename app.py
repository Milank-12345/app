import os
import json
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import pdfplumber
from docx import Document
from openai import OpenAI
from fastapi.middleware.cors import CORSMiddleware
import logging
import time
import re
from dotenv import load_dotenv
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Recruitment AI Agent", description="API for handling job descriptions, resumes, and candidate evaluation.")

# Add CORS middleware for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY environment variable is not set.")

class JDGenerateInput(BaseModel):
    job_title: str
    years_experience: int
    must_have_skills: str  # comma-separated
    company_name: str
    employment_type: str
    industry: str
    location: str

class EvaluationResult(BaseModel):
    filename: str
    name: Optional[str]
    score: int
    missing_skills: List[str]
    remarks: str

def extract_text_from_file(file: UploadFile) -> str:
    """
    Extract text from PDF or DOC/DOCX file.
    """
    filename = file.filename.lower()
    try:
        if filename.endswith('.pdf'):
            with pdfplumber.open(file.file) as pdf:
                text = '\n'.join(page.extract_text() or '' for page in pdf.pages)
        elif filename.endswith('.docx') or filename.endswith('.doc'):
            doc = Document(file.file)
            text = '\n'.join(para.text for para in doc.paragraphs)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Only PDF and DOC/DOCX allowed.")
        if not text.strip():
            raise HTTPException(status_code=400, detail=f"File {filename} is empty or contains no extractable text.")
        return text
    except Exception as e:
        logger.error(f"Error extracting text from {filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file {filename}: {str(e)}")

def extract_candidate_name(resume_text: str) -> Optional[str]:
    """
    Use OpenAI to extract candidate's full name from resume text.
    """
    try:
        prompt = f"Extract the candidate's full name from the following resume text. If not found, return 'Candidate':\n\n{resume_text[:2000]}"
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=50
        )
        name = response.choices[0].message.content.strip()
        return name if name != 'Candidate' else None
    except Exception as e:
        logger.error(f"Error extracting candidate name: {str(e)}")
        return None

def clean_json_response(raw_response: str) -> str:
    """
    Clean OpenAI response by removing markdown code block markers.
    """
    # Remove ```json and ``` markers
    cleaned = re.sub(r'^```json\s*|\s*```$', '', raw_response, flags=re.MULTILINE)
    return cleaned.strip()

def evaluate_resume(jd: str, resume_text: str, max_retries: int = 3) -> dict:
    """
    Evaluate resume against JD with structured scoring:
    - Skills Match (50%): Match must-have skills.
    - Experience Match (30%): Compare years of experience.
    - Other Qualifications (20%): Assess additional qualifications.
    """
    prompt = f"""
    Given the Job Description: {jd}

    And the Resume: {resume_text}

    Evaluate the resume based on:
    - Skills Match (50% weight): Check for must-have skills.
    - Experience Match (30% weight): Compare years of experience required vs. candidate's experience.
    - Other Qualifications (20% weight): Consider additional certifications or relevant qualifications.

    Assign a matching score out of 100 (must be an integer between 0 and 100).
    List missing skills as a comma-separated string.
    Provide brief remarks explaining the score (e.g., "Missing 2 key skills", "Exceeds experience requirement").

    Output strictly in JSON format:
    {{"score": int, "missing_skills": "skill1,skill2,...", "remarks": "string"}}
    """
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300
            )
            raw_response = response.choices[0].message.content.strip()
            logger.info(f"Raw OpenAI response: {raw_response}")
            cleaned_response = clean_json_response(raw_response)
            result = json.loads(cleaned_response)
            score = max(0, min(100, int(result.get("score", 0))))  # Ensure score is an integer between 0 and 100
            missing_skills = [skill.strip() for skill in result.get("missing_skills", "").split(',') if skill.strip()]
            remarks = result.get("remarks", "No remarks provided.")
            logger.info(f"Evaluated resume: score={score}, missing_skills={missing_skills}, remarks={remarks}")
            return {
                "score": score,
                "missing_skills": missing_skills,
                "remarks": remarks
            }
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error on attempt {attempt + 1}: {str(e)}")
            if attempt < max_retries - 1:
                logger.info("Retrying...")
                time.sleep(1)
                continue
            logger.error(f"Failed to parse JSON after {max_retries} attempts")
            return {"score": 0, "missing_skills": [], "remarks": f"Error parsing AI response after {max_retries} attempts"}
        except Exception as e:
            logger.error(f"Error evaluating resume on attempt {attempt + 1}: {str(e)}")
            if attempt < max_retries - 1:
                logger.info("Retrying...")
                time.sleep(1)
                continue
            logger.error(f"Failed to evaluate resume after {max_retries} attempts")
            return {"score": 0, "missing_skills": [], "remarks": f"Evaluation failed: {str(e)}"}

def generate_email(email_type: str, candidate_name: str, job_title: str, company: str, remarks: str, missing_skills: List[str]) -> str:
    """
    Generate personalized email using OpenAI.
    """
    try:
        if email_type == "interview":
            prompt = f"Write a personalized interview call email to {candidate_name} for the {job_title} position at {company}. Highlight strengths from: {remarks}."
        elif email_type == "rejection":
            prompt = f"Write a polite rejection email to {candidate_name} for the {job_title} position at {company}. Mention areas for improvement from missing skills: {', '.join(missing_skills)} and remarks: {remarks}."
        else:
            raise ValueError("Invalid email type.")
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Error generating email: {str(e)}")
        return f"Error generating {email_type} email: {str(e)}"

@app.post("/jd/upload", summary="Upload JD file and extract text")
async def upload_jd(file: UploadFile = File(...)):
    try:
        jd_text = extract_text_from_file(file)
        return {"jd": jd_text}
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"detail": e.detail})

@app.post("/jd/manual", summary="Submit manual JD text")
async def manual_jd(jd: str = Form(...)):
    if not jd.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")
    return {"jd": jd}

@app.post("/jd/generate", summary="Generate JD using AI")
async def generate_jd(input: JDGenerateInput):
    try:
        prompt = f"""
        Generate a detailed job description for the following:
        - Job Title: {input.job_title}
        - Years of Experience: {input.years_experience}
        - Must-have Skills: {input.must_have_skills}
        - Company Name: {input.company_name}
        - Employment Type: {input.employment_type}
        - Industry: {input.industry}
        - Location: {input.location}
        """
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800
        )
        jd_text = response.choices[0].message.content.strip()
        return {"jd": jd_text}
    except Exception as e:
        logger.error(f"Error generating JD: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating JD: {str(e)}")

@app.post("/evaluate", summary="Evaluate resumes against JD", response_model=List[EvaluationResult])
async def evaluate_resumes(jd: str = Form(...), resumes: List[UploadFile] = File(...)):
    if len(resumes) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 resumes allowed.")
    if not jd.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")
    
    results = []
    for resume in resumes:
        try:
            resume_text = extract_text_from_file(resume)
            name = extract_candidate_name(resume_text)
            eval_result = evaluate_resume(jd, resume_text)
            results.append({
                "filename": resume.filename,
                "name": name,
                "score": eval_result["score"],
                "missing_skills": eval_result["missing_skills"],
                "remarks": eval_result["remarks"]
            })
        except Exception as e:
            logger.error(f"Error processing resume {resume.filename}: {str(e)}")
            results.append({
                "filename": resume.filename,
                "name": None,
                "score": 0,
                "missing_skills": [],
                "remarks": f"Error processing resume: {str(e)}"
            })
    
    return results

@app.post("/generate_email", summary="Generate interview or rejection email")
async def generate_email_endpoint(
    email_type: str = Form(...),
    candidate_name: str = Form(...),
    job_title: str = Form(...),
    company: str = Form(...),
    remarks: str = Form(...),
    missing_skills: str = Form(...)  # comma-separated
):
    missing_list = [s.strip() for s in missing_skills.split(',') if s.strip()]
    email = generate_email(email_type, candidate_name or "Candidate", job_title, company, remarks, missing_list)
    return {"email": email}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
