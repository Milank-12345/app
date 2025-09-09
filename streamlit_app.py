import streamlit as st
import requests
from typing import Dict, List

API_BASE = "http://localhost:8000"  # Adjust if needed

st.title("📋 Recruitment AI Agent")

# Session state for storing JD and results
if "jd" not in st.session_state:
    st.session_state.jd = ""
if "results" not in st.session_state:
    st.session_state.results = []
if "job_title" not in st.session_state:
    st.session_state.job_title = ""
if "company" not in st.session_state:
    st.session_state.company = ""

# Sidebar for input sections
with st.sidebar:
    st.header("🛠️ Input Sections")
    
    # Step 1: Job Description Input
    with st.expander("📝 Step 1: Provide Job Description", expanded=True):
        jd_method = st.radio("Choose method to provide JD:", ("Upload File", "Manual Input", "Generate JD"))
        
        if jd_method == "Upload File":
            jd_file = st.file_uploader("Upload JD (PDF or DOC/DOCX)", type=["pdf", "doc", "docx"])
            if jd_file and st.button("Extract JD 🗃️"):
                files = {"file": (jd_file.name, jd_file.getvalue(), jd_file.type)}
                try:
                    response = requests.post(f"{API_BASE}/jd/upload", files=files)
                    if response.status_code == 200:
                        st.session_state.jd = response.json()["jd"]
                        st.success("✅ JD extracted successfully!")
                    else:
                        st.error(f"❌ Error: {response.json()['detail']}")
                except Exception as e:
                    st.error(f"❌ Error uploading JD: {str(e)}")
        
        elif jd_method == "Manual Input":
            jd_text = st.text_area("Enter Job Description:", height=200)
            if st.button("Submit JD ✍️"):
                try:
                    response = requests.post(f"{API_BASE}/jd/manual", data={"jd": jd_text})
                    if response.status_code == 200:
                        st.session_state.jd = response.json()["jd"]
                        st.success("✅ JD submitted successfully!")
                    else:
                        st.error(f"❌ Error: {response.json()['detail']}")
                except Exception as e:
                    st.error(f"❌ Error submitting JD: {str(e)}")
        
        elif jd_method == "Generate JD":
            job_title = st.text_input("Job Title")
            years_experience = st.number_input("Years of Experience", min_value=0, step=1)
            must_have_skills = st.text_input("Must-have Skills (comma-separated)")
            company_name = st.text_input("Company Name")
            employment_type = st.text_input("Employment Type (e.g., Full-time)")
            industry = st.text_input("Industry")
            location = st.text_input("Location")
            if st.button("Generate JD 🚀"):
                payload = {
                    "job_title": job_title,
                    "years_experience": years_experience,
                    "must_have_skills": must_have_skills,
                    "company_name": company_name,
                    "employment_type": employment_type,
                    "industry": industry,
                    "location": location
                }
                try:
                    response = requests.post(f"{API_BASE}/jd/generate", json=payload)
                    if response.status_code == 200:
                        st.session_state.jd = response.json()["jd"]
                        st.session_state.job_title = job_title
                        st.session_state.company = company_name
                        st.success("✅ JD generated successfully!")
                    else:
                        st.error(f"❌ Error: {response.json()['detail']}")
                except Exception as e:
                    st.error(f"❌ Error generating JD: {str(e)}")
        
        if st.session_state.jd:
            st.subheader("📄 JD Preview")
            st.text_area("Preview:", st.session_state.jd, height=200)
    
    # Step 2: Resume Upload
    if st.session_state.jd:
        with st.expander("📑 Step 2: Upload Resumes (up to 10)", expanded=True):
            resume_files = st.file_uploader("Upload Resumes (PDF or DOC/DOCX)", type=["pdf", "doc", "docx"], accept_multiple_files=True)
            if resume_files and len(resume_files) <= 10 and st.button("Evaluate Candidates 🔍"):
                data = {"jd": st.session_state.jd}
                files = [("resumes", (f.name, f.getvalue(), f.type)) for f in resume_files]
                try:
                    response = requests.post(f"{API_BASE}/evaluate", data=data, files=files)
                    if response.status_code == 200:
                        st.session_state.results = response.json()
                        st.success("✅ Evaluation complete!")
                        failed_evaluations = [r for r in st.session_state.results if r["score"] == 0]
                        if failed_evaluations:
                            st.warning(f"⚠️ Warning: {len(failed_evaluations)} resume(s) could not be evaluated properly. See remarks for details.")
                    else:
                        st.error(f"❌ Error evaluating resumes: {response.json()['detail']}")
                except Exception as e:
                    st.error(f"❌ Error evaluating resumes: {str(e)}")

# Main Area for Results
if st.session_state.results:
    with st.container():
        st.header("📊 Candidate Evaluation Results")
        
        # Find best candidate
        valid_results = [r for r in st.session_state.results if r["score"] > 0]
        best_candidate = max(valid_results, key=lambda x: x["score"]) if valid_results else None
        
        # Create chart for scores
        if st.session_state.results:
            scores = [result["score"] for result in st.session_state.results]
            filenames = [result["filename"] for result in st.session_state.results]
            
            st.subheader("📈 Score Distribution")
            chart_config = {
                "type": "bar",
                "data": {
                    "labels": filenames,
                    "datasets": [{
                        "label": "Candidate Scores",
                        "data": scores,
                        "backgroundColor": ["#4CAF50" if result == best_candidate else "#2196F3" for result in st.session_state.results],
                        "borderColor": ["#388E3C" if result == best_candidate else "#1976D2" for result in st.session_state.results],
                        "borderWidth": 1
                    }]
                },
                "options": {
                    "scales": {
                        "y": {
                            "beginAtZero": True,
                            "max": 100,
                            "title": {"display": True, "text": "Score"}
                        },
                        "x": {
                            "title": {"display": True, "text": "Candidate"}
                        }
                    }
                }
            }

        # Display candidate details with email generation option
        for result in st.session_state.results:
            with st.expander(f"👤 Candidate: {result.get('name', result['filename'].split('.')[0])}{' 🏆 (Top Candidate)' if result == best_candidate else ''}"):
                color = "#4b4b4b" if result == best_candidate else "#272727"
                st.markdown(
                    f"""
                    <div style='background-color: {color}; padding: 15px; margin-bottom: 20px; border-radius: 5px;'>
                        <strong>Filename:</strong> {result['filename']}<br>
                        <strong>Name:</strong> {result.get('name', 'Unknown')}<br>
                        <strong>Score:</strong> {result['score']}/100<br>
                        <strong>Missing Skills:</strong> {', '.join(result['missing_skills'])}<br>
                        <strong>Remarks:</strong> {result['remarks']}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                # Email generation form
                st.subheader(f"📧 Generate Email")
                email_type = st.selectbox(
                    "Select Email Type",
                    ["Interview", "Rejection"],
                    key=f"email_type_{result['filename']}"
                )
                if st.button("Generate Email ✉️", key=f"generate_email_{result['filename']}"):
                    candidate_name = result.get("name") or result["filename"].split('.')[0]
                    data = {
                        "email_type": email_type.lower(),
                        "candidate_name": candidate_name,
                        "job_title": st.session_state.job_title or "the position",
                        "company": st.session_state.company or "the company",
                        "remarks": result["remarks"],
                        "missing_skills": ','.join(result['missing_skills'])
                    }
                    try:
                        response = requests.post(f"{API_BASE}/generate_email", data=data)
                        if response.status_code == 200:
                            email_content = response.json()["email"]
                            st.text_area(f"{email_type} Email for {candidate_name}", email_content, height=300, key=f"email_content_{result['filename']}")
                        else:
                            st.error(f"Error generating email for {candidate_name}: {response.json()['detail']}")
                    except Exception as e:
                        st.error(f"Error generating email for {candidate_name}: {str(e)}")
