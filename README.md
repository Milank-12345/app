📋 Recruitment AI Agent
A web app to evaluate resumes against a job description (JD) using AI. Features include JD input, resume scoring, and personalized email generation, with a user-friendly Streamlit interface.
🚀 Features

JD Input: Upload (PDF/DOCX), enter manually, or generate JD with AI.
Resume Evaluation: Score up to 10 resumes (0–100) based on skills (50%), experience (30%), and qualifications (20%).
Email Generation: Create interview/rejection emails on demand.
Interface: Sidebar for inputs, full-width results with bar chart and expandable candidate details.
Visuals: Logo, emojis (📝, 📊, 🏆), and clean layout.

🛠️ Setup
Prerequisites

Python 3.8+
OpenAI API key
Dependencies: fastapi, uvicorn, pydantic, openai, pdfplumber, python-docx, streamlit, requests

Installation

Install dependencies:pip install fastapi uvicorn pydantic openai pdfplumber python-docx streamlit requests


Set API key:export OPENAI_API_KEY='your-api-key'

Windows: set OPENAI_API_KEY=your-api-key

▶️ Run Locally

Start Backend:
uvicorn app:app --reload

API runs at http://localhost:8000 (docs: /docs).

Start Frontend:
streamlit run streamlit_app.py

Open http://localhost:8501.

Usage:

Sidebar: Upload or generate JD (📝), upload resumes (📑), and evaluate (🔍).
Main Area: View score chart (📈), candidate details (👤, 🏆 for top), and generate emails (✉️).



🧠 AI Logic

JD Generation: Creates JD from job title, skills, etc.
Name Extraction: Extracts candidate names from resumes.
Resume Evaluation: Scores resumes (skills: 50%, experience: 30%, qualifications: 20%) with JSON output (score, missing_skills, remarks).
Email Generation: Produces personalized interview/rejection emails.
Error Handling: Strips markdown from JSON, retries 3 times, shows warnings for failed evaluations.

🤖 Model Choice: gpt-4o-mini

Why: Balances cost, speed, and accuracy. Ideal for JSON output and text tasks (evaluation, email generation).
Alternatives:
gpt-4o: More accurate but costly/slower.
Open-source (e.g., LLaMA): Requires local hosting, complex setup.


Benefits: Fast, cost-effective, reliable for structured tasks.

🧩 Model Usage

JD Generation (/jd/generate): Creates JD text.
Name Extraction (extract_candidate_name): Identifies candidate names.
Resume Evaluation (evaluate_resume): Outputs JSON with score, skills, remarks.
Email Generation (generate_email): Crafts personalized emails.

📄 Example Files
JD (data_analyst_jd.pdf)
Job Title: Data Analyst
Company: TechCorp
Experience: 3–5 years
Skills: SQL, Python, Power BI, Data Visualization
Description: Analyze data, create dashboards.

Resumes

resume_jane.pdf (Strong):Name: Jane Doe
Experience: Data Analyst, 5 years
Skills: SQL, Python, Power BI, Data Visualization


resume_john.pdf (Moderate):Name: John Smith
Experience: Data Engineer, 4 years
Skills: SQL, Python


resume_alex.pdf (Weak):Name: Alex Brown
Experience: Developer, 2 years
Skills: Python



Test Steps

Create text-based PDF/DOCX files with above content.
Upload JD and resumes in frontend.
Evaluate to see scores (e.g., Jane: ~90, John: ~60, Alex: ~30).
Generate emails for each candidate.

🐞 Troubleshooting

JSON Errors: Check app.py logs for Raw OpenAI response.
API Key: Test with:from openai import OpenAI
client = OpenAI(api_key="your-api-key")
print(client.chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": "Test"}]).choices[0].message.content)


Results Missing: Add st.write(len(st.session_state.results)) after "Evaluation complete!".
Files: Ensure JD/resumes are text-based, not images.

📬 Contact
Open an issue or contact the developer for support.
