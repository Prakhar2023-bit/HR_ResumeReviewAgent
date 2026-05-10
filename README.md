# AI HR Resume & LinkedIn Shortlisting Agent

## Project Overview
This project is an AI-powered HR shortlisting agent designed to evaluate candidate resumes against specific Job Descriptions (JDs). It automates the extraction of key requirements, evaluates candidates across a 5-dimension rubric, and generates a ranked shortlist with human-in-the-loop override capabilities.

## Setup Instructions
1. Clone the repository.
2. Create a virtual environment: `python -m venv venv` and activate it.
3. Install dependencies: `pip install -r requirements.txt`
4. Create a `.env` file in the root directory and add your Groq API Key:
   `GROQ_API_KEY=your_api_key_here`
5. Run the application: `streamlit run app.py`

## Agent Architecture
1. **Ingestion Layer:** In-memory stream parsing of PDF/DOCX/JSON files using `pdfplumber` and `python-docx`.
2. **Extraction Layer:** LangChain + Groq LLM extracts unstructured text into strict JSON using Pydantic schemas.
3. **Evaluation Layer:** The LLM evaluates the candidate against the JD using a strict 5-dimension rubric and provides 0-10 scores with justifications.
4. **Scoring Engine:** Deterministic Python logic calculates the final weighted percentage to eliminate LLM arithmetic hallucinations.
5. **Human-in-the-Loop:** Streamlit UI allows HR to adjust individual dimension scores, recalculates the total, and logs the override to an audit CSV.
6. **Reporting:** Pandas dynamically generates a descending leaderboard exported as CSV or JSON.

---

## Technical Stack & Decision Log

### LLM Chosen: Groq (Llama 3 8B)
* **Rationale:** Groq provides blazing-fast inference speeds which are critical for processing multiple resumes sequentially in a UI. Llama 3 8B was selected for its cost-effectiveness (free API tier during prototyping) and its exceptional ability to reliably adhere to strict system prompts and Pydantic structured outputs.

### Agent Framework: LangChain & Native Python
* **Rationale:** Used LangChain's core primitives (`ChatPromptTemplate`, `with_structured_output`) to manage the LLM interactions cleanly. Instead of a complex ReAct loop, a direct Pipeline/Chain architecture was chosen to ensure deterministic, reproducible evaluations across all candidates without infinite looping risks.

### Prompt Design
* **Structure:** System prompts assign a strict persona ("expert HR AI assistant"). 
* **Guardrails:** We heavily enforce structured data extraction by binding Pydantic classes directly to the LLM output. For the scoring phase, the exact rubric (0, 5, 10 limits) is hardcoded into the system prompt to restrict the AI from hallucinating arbitrary scores.

---

## Security Risk Mitigations

| Risk | Mitigation Strategy Implemented |
| :--- | :--- |
| **Prompt Injection** | Utilized LangChain's `with_structured_output` and Pydantic validation. The LLM is forced to return specific JSON schemas, neutralizing attempts to hijack the narrative output. |
| **Data Privacy / PII** | [cite_start]Documents are ingested strictly in-memory via Streamlit's `UploadedFile` buffer[cite: 75]. [cite_start]Resumes are not saved to the local disk, preventing PII data leakage[cite: 75]. |
| **API Key Exposure** | [cite_start]API keys are securely managed using `python-dotenv` and loaded from a `.env` file[cite: 75]. [cite_start]The `.env` file is explicitly included in the `.gitignore` to prevent accidental GitHub commits[cite: 75]. |
| **Hallucination Risk** | [cite_start]Implemented a hybrid approach: The LLM is only trusted to extract data and assign base 0-10 scores based on a strict prompt rubric[cite: 75]. [cite_start]The final weighted percentage calculations are handled deterministically by standard Python math, completely eliminating arithmetic hallucinations[cite: 75]. |
| **Audit Compliance** | Added a Human-in-the-Loop override system that forces the user to input a reason before altering scores. All changes are securely appended to an `override_logs.csv` file for financial/HR auditing. |