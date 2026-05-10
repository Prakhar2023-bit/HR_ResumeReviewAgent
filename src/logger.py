import pandas as pd
import os
from datetime import datetime

LOG_FILE = "override_logs.csv"

def log_override(candidate_name: str, original_score: float, new_score: float, reason: str):
    """Logs HR score overrides to a local CSV file for auditing."""
    log_entry = {
        "Timestamp": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        "Candidate Name": [candidate_name],
        "Original Score (%)": [original_score],
        "New Score (%)": [new_score],
        "Reason": [reason]
    }
    
    df_new = pd.DataFrame(log_entry)
    
    # Append to existing log if it exists, otherwise create it
    if os.path.exists(LOG_FILE):
        df_existing = pd.read_csv(LOG_FILE)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        df_combined.to_csv(LOG_FILE, index=False)
    else:
        df_new.to_csv(LOG_FILE, index=False)
        
    return True