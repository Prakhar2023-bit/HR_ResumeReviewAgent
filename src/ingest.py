import pdfplumber
import docx
import json

def extract_text_from_file(file_obj, file_name: str) -> str:
    """
    Extracts plain text from uploaded PDF, DOCX, or JSON files in memory.
    """
    text_content = []
    # Extract the file extension to determine the parsing logic
    file_extension = file_name.split('.')[-1].lower()

    try:
        if file_extension == 'pdf':
            with pdfplumber.open(file_obj) as pdf:
                for page in pdf.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text_content.append(extracted)
            return "\n".join(text_content)

        elif file_extension == 'docx':
            doc = docx.Document(file_obj)
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content.append(para.text)
            return "\n".join(text_content)
            
        elif file_extension == 'json':
            # Assumes LinkedIn exported JSON format
            data = json.load(file_obj)
            # Convert JSON back to a formatted string for the LLM to read
            return json.dumps(data, indent=2)

        else:
            return f"Unsupported file type: {file_extension}. Please upload PDF, DOCX, or JSON."

    except Exception as e:
        return f"Error reading {file_name}: {str(e)}"