import pandas as pd
import json

def generate_ranked_shortlist(evaluations: dict) -> pd.DataFrame:
    """
    Transforms a dictionary of candidate evaluations into a sorted Pandas DataFrame.
    """
    report_data = []
    
    for name, data in evaluations.items():
        rubric = data["rubric_evaluation"]
        report_data.append({
            "Candidate Name": name,
            "Total Score (%)": data["total_score_percentage"],
            "Recommendation": data["recommendation"],
            "Skills Match": f"{rubric['skills_match']['score']}/10",
            "Experience": f"{rubric['experience_relevance']['score']}/10",
            "Education": f"{rubric['education_certs']['score']}/10",
            "Portfolio": f"{rubric['project_portfolio']['score']}/10",
            "Communication": f"{rubric['communication_quality']['score']}/10",
            # We store the raw JSON justification string for the detailed JSON export
            "Raw Data": data
        })
        
    # Create DataFrame
    df = pd.DataFrame(report_data)
    
    # Sort candidates by Total Score (Descending)
    if not df.empty:
        df = df.sort_values(by="Total Score (%)", ascending=False).reset_index(drop=True)
        
    return df

def get_json_download(df: pd.DataFrame) -> str:
    """Extracts the raw data column and formats it as a clean JSON string for download."""
    if df.empty:
        return "{}"
    
    # Reconstruct a clean dictionary for the JSON export
    export_dict = {}
    for _, row in df.iterrows():
        export_dict[row["Candidate Name"]] = row["Raw Data"]
        
    return json.dumps(export_dict, indent=4)