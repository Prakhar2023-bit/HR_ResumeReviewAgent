import os
from pydantic import BaseModel, Field
from typing import List
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

# Load environment variables (GROQ_API_KEY)
load_dotenv()

from langchain_core.globals import set_llm_cache
from langchain_community.cache import SQLiteCache

# Initialize SQLite Caching (Creates a local .langchain.db file)
set_llm_cache(SQLiteCache(database_path=".langchain.db"))

# ==========================================
# 1. Define Pydantic Schemas (Structured Output)
# ==========================================

class JobDescriptionSchema(BaseModel):
    """Schema for extracting requirements from the JD."""
    skills: List[str] = Field(description="List of core technical and soft skills required.")
    experience_level: str = Field(description="Required years of experience and specific domain.")
    qualifications: str = Field(description="Required degrees, certifications, or minimum educational background.")

class CandidateProfileSchema(BaseModel):
    """Schema for extracting candidate details, mapped to the scoring rubric."""
    skills: List[str] = Field(description="List of technical and soft skills possessed by the candidate.")
    experience_summary: str = Field(description="Summary of the candidate's work experience, domains, and seniority.")
    education_and_certs: str = Field(description="Candidate's highest education and any relevant certifications.")
    portfolio_and_projects: str = Field(description="Evidence of projects, portfolios, or hands-on work.")
    communication_quality: str = Field(description="Brief assessment of the resume's clarity, structure, and grammar.")

# ==========================================
# 2. Initialize Groq LLM
# ==========================================

# Using Llama 3 8B for fast, cost-effective structured extraction
llm = ChatGroq(
    temperature=0, # Temperature 0 ensures deterministic, factual extraction
    model_name="llama-3.3-70b-versatile", 
    api_key=os.getenv("GROQ_API_KEY")
)

# ==========================================
# 3. Extraction Functions
# ==========================================

def extract_jd_requirements(jd_text: str) -> JobDescriptionSchema:
    """Extracts structured requirements from raw JD text."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert HR AI assistant. Your task is to extract key requirements from the provided job description and return them in a strict JSON format."),
        ("human", "Extract the requirements from the following Job Description text:\n\n{jd_text}")
    ])
    
    # Bind the Pydantic schema to the LLM to force JSON output
    chain = prompt | llm.with_structured_output(JobDescriptionSchema)
    return chain.invoke({"jd_text": jd_text})

def extract_candidate_profile(resume_text: str) -> CandidateProfileSchema:
    """Extracts structured profile details from raw resume text."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert HR AI assistant. Your task is to extract the candidate's profile details from the provided resume text and return them in a strict JSON format."),
        ("human", "Extract the profile details from the following Resume text:\n\n{resume_text}")
    ])
    
    chain = prompt | llm.with_structured_output(CandidateProfileSchema)
    return chain.invoke({"resume_text": resume_text})