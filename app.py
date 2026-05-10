import streamlit as st
import pandas as pd
from src.ingest import extract_text_from_file
from src.extract import extract_jd_requirements, extract_candidate_profile
from src.score import evaluate_candidate
from src.report import generate_ranked_shortlist, get_json_download
from src.logger import log_override

# Set up the Streamlit page
st.set_page_config(page_title="AI Resume Shortlisting", layout="wide")
st.title("HR Resume & LinkedIn Shortlisting Agent")

# Step 1: UI for File Uploads
st.header("1. Upload Documents")
col1, col2 = st.columns(2)

with col1:
    st.subheader("Job Description")
    jd_file = st.file_uploader("Upload JD (PDF, DOCX)", type=["pdf", "docx"], key="jd")

with col2:
    st.subheader("Candidate Profiles")
    resume_files = st.file_uploader(
        "Upload Resumes/LinkedIn (PDF, DOCX, JSON)", 
        type=["pdf", "docx", "json"], 
        accept_multiple_files=True, 
        key="resumes"
    )

if "evaluations" not in st.session_state:
    st.session_state.evaluations = {}

if st.button("Process & Score Candidates", type="primary"):
    if jd_file and resume_files:
        with st.spinner("Extracting, structuring, and evaluating candidates..."):
            
            raw_jd_text = extract_text_from_file(jd_file, jd_file.name)
            structured_jd = extract_jd_requirements(raw_jd_text)
            
            # Clear previous evaluations
            st.session_state.evaluations = {}
            
            for profile in resume_files:
                raw_profile_text = extract_text_from_file(profile, profile.name)
                if raw_profile_text.startswith("Error") or raw_profile_text.startswith("Unsupported"):
                    st.error(f"Failed to read {profile.name}")
                    continue
                
                structured_profile = extract_candidate_profile(raw_profile_text)
                
                # Save results directly to session state
                st.session_state.evaluations[profile.name] = evaluate_candidate(
                    jd_json=structured_jd.model_dump(), 
                    profile_json=structured_profile.model_dump()
                )
            st.success("Candidates Evaluated successfully!")
    else:
        st.warning("Please upload both a Job Description and at least one Candidate Profile.")

# Step 5-7: Render Results, Handle Overrides, Generate Report
if st.session_state.evaluations:
    st.subheader("Candidate Evaluations")
    
    # Loop through our saved state instead of recalculating
    for name, data in st.session_state.evaluations.items():
        score = data["total_score_percentage"]
        rec = data["recommendation"]
        color = "green" if "Hire" in rec else "red"
        
        with st.expander(f"{name} - Score: {score}% ({rec})", expanded=True):
            st.markdown(f"**Recommendation:** :{color}[{rec}]")
            st.progress(score / 100)
            
            st.markdown("#### Rubric Breakdown")
            rubric_data = data["rubric_evaluation"]
            for dimension, dim_data in rubric_data.items():
                st.write(f"**{dimension.replace('_', ' ').title()}**: {dim_data['score']}/10")
                st.caption(f"> *{dim_data['justification']}*")
                
            st.divider()
            
           # --- HR OVERRIDE FORM (Step 7) ---
            with st.form(key=f"override_form_{name}"):
                st.markdown("##### Human-in-the-Loop Override")
                st.caption("Adjust the individual rubric scores below. The total percentage will recalculate automatically.")
                
                # Fetch current individual scores from session state
                rubric = data["rubric_evaluation"]
                curr_skills = rubric["skills_match"]["score"]
                curr_exp = rubric["experience_relevance"]["score"]
                curr_edu = rubric["education_certs"]["score"]
                curr_port = rubric["project_portfolio"]["score"]
                curr_comm = rubric["communication_quality"]["score"]
                
                # Create sliders for each dimension
                col_a, col_b = st.columns(2)
                with col_a:
                    new_skills = st.slider("Skills Match (30%)", 0, 10, curr_skills)
                    new_exp = st.slider("Experience Relevance (25%)", 0, 10, curr_exp)
                    new_edu = st.slider("Education & Certs (15%)", 0, 10, curr_edu)
                with col_b:
                    new_port = st.slider("Project / Portfolio (20%)", 0, 10, curr_port)
                    new_comm = st.slider("Communication Quality (10%)", 0, 10, curr_comm)
                
                reason = st.text_input("Reason for override (Mandatory)")
                submit_override = st.form_submit_button("Submit Override & Recalculate")
                
                if submit_override:
                    if not reason.strip():
                        st.error("You must provide a reason for the audit log.")
                    else:
                        # 1. Recalculate the total score based on the strict assignment weights
                        new_weighted_total = (
                            (new_skills * 0.30) + 
                            (new_exp * 0.25) + 
                            (new_edu * 0.15) + 
                            (new_port * 0.20) + 
                            (new_comm * 0.10)
                        )
                        # Convert 0-10 scale to percentage
                        new_percentage = round((new_weighted_total / 10) * 100, 2)
                        
                        # 2. Log it to CSV (using our existing logger)
                        log_override(name, score, new_percentage, reason)
                        
                        # 3. Deep Update Session State (Updates UI & Final JSON Report)
                        st.session_state.evaluations[name]["rubric_evaluation"]["skills_match"]["score"] = new_skills
                        st.session_state.evaluations[name]["rubric_evaluation"]["experience_relevance"]["score"] = new_exp
                        st.session_state.evaluations[name]["rubric_evaluation"]["education_certs"]["score"] = new_edu
                        st.session_state.evaluations[name]["rubric_evaluation"]["project_portfolio"]["score"] = new_port
                        st.session_state.evaluations[name]["rubric_evaluation"]["communication_quality"]["score"] = new_comm
                        
                        st.session_state.evaluations[name]["total_score_percentage"] = new_percentage
                        st.session_state.evaluations[name]["recommendation"] = "Hire (Override)" if new_percentage >= 70 else "No-Hire (Override)"
                        
                        # 4. Rerun to refresh UI
                        st.rerun()

    # --- Generate Ranked Shortlist ---
    st.divider()
    st.header("Final Ranked Shortlist")
    
    ranked_df = generate_ranked_shortlist(st.session_state.evaluations)
    display_df = ranked_df.drop(columns=["Raw Data"])
    st.dataframe(display_df, use_container_width=True)
    
    col_csv, col_json = st.columns(2)
    with col_csv:
        csv_data = display_df.to_csv(index=False).encode('utf-8')
        st.download_button("Download Report (CSV)", data=csv_data, file_name="hr_shortlist_report.csv", mime="text/csv")
        
    with col_json:
        json_data = get_json_download(ranked_df)
        st.download_button("Download Report (JSON)", data=json_data, file_name="hr_shortlist_report.json", mime="application/json")