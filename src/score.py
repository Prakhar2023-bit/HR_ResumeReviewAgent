import os
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from langchain_core.globals import set_llm_cache
from langchain_community.cache import SQLiteCache

# Initialize SQLite Caching (Creates a local .langchain.db file)
set_llm_cache(SQLiteCache(database_path=".langchain.db"))

# ==========================================
# 1. Define Output Schema for Scoring
# ==========================================

class DimensionScore(BaseModel):
    evidence_found: str = Field(description="Explicitly list the exact keywords or experience found in the resume that match the JD.")
    missing_requirements: str = Field(description="Explicitly list the critical JD requirements that are completely MISSING or insufficient in the resume.")
    score: int = Field(description="An integer between 0 and 10. Use the full scale (e.g., 3, 7, 9) to reflect nuance.")
    justification: str = Field(description="A single, concise sentence justifying why points were deducted or awarded.")

class EvaluationResultSchema(BaseModel):
    """Schema for the LLM to output the scores for all 5 dimensions."""
    skills_match: DimensionScore
    experience_relevance: DimensionScore
    education_certs: DimensionScore
    project_portfolio: DimensionScore
    communication_quality: DimensionScore

# ==========================================
# 2. Initialize Groq LLM
# ==========================================
llm = ChatGroq(
    temperature=0, # Temperature 0 ensures logical, consistent scoring
    model_name="llama-3.3-70b-versatile", 
    api_key=os.getenv("GROQ_API_KEY")
)

# ==========================================
# 3. The Scoring Logic
# ==========================================

def evaluate_candidate(jd_json: dict, profile_json: dict) -> dict:
    """Evaluates a candidate profile against a JD and calculates weighted totals."""
    
    system_prompt = """
    You are a strictly objective, highly critical Senior Technical Recruiter.
    Your task is to dynamically evaluate a Candidate Profile against a specific Job Description (JD).
    You must adapt your evaluation criteria entirely based on the provided JD. Do not apply external biases or hardcode expectations for any specific role.

    CHAIN OF THOUGHT (CoT) INSTRUCTIONS:
    To prevent "positivity bias" and ensure accurate scoring, you MUST follow this sequence for EVERY dimension:
    1. Evidence Found: Extract the exact keywords/metrics from the resume that match the JD.
    2. Missing Requirements: Identify what critical JD requirements are completely absent or insufficient. (Rule: Do NOT assume a candidate has a skill just because they know a related technology).
    3. Score (0-10): Calculate the score strictly based on the severity of the *missing* requirements.
    4. Justification: Write a concise, objective reason.

    FEW-SHOT SCORING CALIBRATION EXAMPLES:
    Study these examples to understand how to correctly apply the 0-10 scale based on the CoT:

    Example A: "Skills Match" (Partial Match)
    - JD Requires: React, Node.js, AWS, TypeScript.
    - Candidate Has: React, Node.js, GCP, JavaScript.
    - CoT Logic: Evidence found (React, Node). Missing (AWS, TypeScript). AWS is a core cloud provider difference; TypeScript is a core language difference. The candidate is a partial match.
    - Correct Score: 6/10

    Example B: "Experience Relevance" (Domain Mismatch)
    - JD Requires: Backend API development, Microservices architecture.
    - Candidate Has: Data Science, Jupyter Notebooks, building Machine Learning models.
    - CoT Logic: Even if both use the same language (e.g., Python), the engineering domains are entirely different. The candidate lacks backend system experience.
    - Correct Score: 2/10

    Example C: "Logistical/Education Constraints" (Dealbreaker)
    - JD Requires: Available for 12-month full-time internship.
    - Candidate Has: Expected graduation is 3 years away.
    - CoT Logic: Candidate cannot physically fulfill the 12-month full-time logistical requirement due to ongoing academic commitments.
    - Correct Score: 0/10

    UNIVERSAL SCORING RUBRIC (0-10 Gradient Scale):
    Use the FULL spectrum (0-10) based strictly on how the candidate compares to the provided JD.
    
    - 0-2: Fundamental mismatch. Missing core tech stack, unrelated domain experience, or violates a strict logistical dealbreaker (e.g., wrong graduation year for full-time work).
    - 3-4: Poor match. Has minor keyword overlap but missing critical core requirements.
    - 5-6: Average/Partial match. Meets basic requirements but lacks depth, misses secondary skills, or only has adjacent experience.
    - 7-8: Strong match. Meets almost all core requirements, perhaps missing a minor "nice-to-have" skill.
    - 9-10: Exceptional match. Exceeds requirements, possesses 100% of requested criteria, and demonstrates high impact.
    """

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "Job Description:\n{jd}\n\nCandidate Profile:\n{profile}\n\nEvaluate the candidate.")
    ])
    
    chain = prompt | llm.with_structured_output(EvaluationResultSchema)
    
    # We pass the dictionaries as strings to the LLM
    raw_evaluation = chain.invoke({
        "jd": str(jd_json),
        "profile": str(profile_json)
    })
    
    # ==========================================
    # 4. Deterministic Math Calculation (Python)
    # ==========================================
    weights = {
        "skills_match": 0.30,
        "experience_relevance": 0.25,
        "education_certs": 0.15,
        "project_portfolio": 0.20,
        "communication_quality": 0.10
    }
    
    # Calculate weighted score (Out of 10 max points)
    total_score = (
        (raw_evaluation.skills_match.score * weights["skills_match"]) +
        (raw_evaluation.experience_relevance.score * weights["experience_relevance"]) +
        (raw_evaluation.education_certs.score * weights["education_certs"]) +
        (raw_evaluation.project_portfolio.score * weights["project_portfolio"]) +
        (raw_evaluation.communication_quality.score * weights["communication_quality"])
    )
    
    # Convert to percentage
    percentage_score = (total_score / 10) * 100
    
    # Format the final dictionary to pass to our UI and Report generator
    return {
        "rubric_evaluation": raw_evaluation.model_dump(),
        "total_score_percentage": round(percentage_score, 2),
        "recommendation": "Hire" if percentage_score >= 70 else "No-Hire"
    }