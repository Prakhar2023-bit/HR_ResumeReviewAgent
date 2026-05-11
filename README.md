# AI HR Resume & LinkedIn Shortlisting Agent

**Author:** Prakhar Swaroop

## Project Overview
This project is an AI-powered HR shortlisting agent designed to rigorously evaluate candidate resumes and LinkedIn profiles (via JSON) against specific Job Descriptions (JDs). It automates unstructured data extraction, evaluates candidates across a dynamic 5-dimension rubric using Chain of Thought (CoT) reasoning, and generates a ranked shortlist with a secure Human-in-the-Loop (HitL) override system.

## Setup & Execution Instructions
1. **Clone the repository** and navigate to the project folder.
2. **Create and activate a virtual environment:** - Windows: `python -m venv venv` and `.\venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` and `source venv/bin/activate`
3. **Install dependencies:** `pip install -r requirements.txt`
4. **Environment Variables:** Create a `.env` file in the root directory (use `.env.example` as a template) and add your API keys:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   LANGCHAIN_TRACING_V2=true
   LANGCHAIN_API_KEY=your_langsmith_key_here
   LANGCHAIN_PROJECT="HR_Shortlisting_Agent"

Run the application: streamlit run app.py

## Agent Architecture Flow

1. **User Input:** The HR Admin uploads the Job Description (JD) and Candidate Resumes (or LinkedIn JSON) via the Streamlit UI.
2. **Cache Check:** The system queries the LangChain SQLite Cache (`.langchain.db`).
   - *If Cache Hit:* Instantly skips to the Scoring Engine.
   - *If Cache Miss:* Proceeds to Document Ingestion.
3. **Document Ingestion:** Text is parsed and extracted from the uploaded files in-memory using native Python libraries (`pdfplumber`, `docx`).
4. **AI Extraction:** The unstructured text is sent to the Groq LLM (Llama 3) via LangChain.
5. **Structured Output:** The LLM applies Chain of Thought (CoT) reasoning to evaluate the candidate, returning the data in a strict Pydantic JSON schema.
6. **Deterministic Scoring:** The Python Scoring Engine takes the LLM's raw integer scores (0-10) and calculates the final weighted percentage to prevent LLM arithmetic hallucinations.
7. **Human-in-the-Loop (HitL):** The HR Admin reviews the rubric breakdown in the UI and can optionally override individual dimension scores. Changes are recalculated instantly and securely audited in `override_logs.csv`.
8. **Report Generation:** Pandas aggregates all candidate evaluations, sorts them by total score in descending order, and generates the Ranked Leaderboard.
9. **Final Export:** The HR Shortlist is made available for download as a CSV or detailed JSON report.

### LLM Chosen: Groq (Llama 3.3 70B)
* **Model:** `llama-3.3-70b-versatile` provided via the Groq API.
* **Justification:** Groq was selected for its ultra-low latency inference, which is critical for processing multiple resumes sequentially in a synchronous UI without timing out. Llama 3.3 70B was chosen for its cost-effectiveness and its exceptional reliability in adhering to strict Pydantic structured JSON outputs.

### Agent Framework: LangChain & Native Python
* **Framework:** `langchain`, `langchain-core`, and `langchain-community`.
* **Architecture:** Instead of a complex ReAct loop (which risks infinite loops and high token costs), a **Direct Pipeline/Chain architecture** was utilized. 
  - **Ingestion:** Native Python parsing (`pdfplumber`, `docx`).
  - **Extraction & Evaluation:** LangChain's `ChatPromptTemplate` combined with `.with_structured_output()` to force deterministic, strongly-typed JSON generation.
  - **Scoring Engine:** Deterministic Python logic handles the final weighted percentage calculations to completely eliminate LLM arithmetic hallucinations.

## 🔒 2. Security Risk Mitigation

| Risk | Description | Mitigation Strategy Implemented |
| :--- | :--- | :--- |
| **Prompt Injection** | Malicious input manipulating agent behaviour | Utilized LangChain's `with_structured_output` and strict Pydantic schemas. The LLM is forced to return specific JSON formats, neutralizing attempts to hijack the narrative output. |
| **Data Privacy / PII** | Resume/email data contains personal info | Documents are ingested strictly in-memory via Streamlit's `UploadedFile` buffer. Candidate resumes are **never** saved to the local disk. |
| **API Key Exposure** | LLM/email API keys leaked in code | API keys are securely managed using `python-dotenv`. The `.env` file is explicitly included in the `.gitignore` to prevent accidental commits to GitHub. |
| **Hallucination Risk** | LLM generating false scores or wrong content | 1) **CoT Schema:** Model must justify missing requirements before scoring. <br> 2) **Math Isolation:** Final percentages are calculated deterministically via Python. <br> 3) **Human-in-the-Loop:** HR users must review and can override individual scores, which are logged to a tamper-evident CSV (`override_logs.csv`). |