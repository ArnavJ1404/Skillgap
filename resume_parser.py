"""
resume_parser.py
Thin wrapper: extracts raw text from a PDF for the LLM to parse holistically.
All downstream extraction (CGPA, skills, leadership, etc.) is done by the LLM agent.
"""

import io  # io allows us to treat the raw bytes of the PDF exactly like a physical file
import pypdf  # pypdf is the library used to crack open and read the actual text inside the PDF document


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Read all pages of a PDF and return the raw text as a single string."""
    # Convert the raw byte stream (from the Streamlit file uploader) into a file-like object that pypdf can read
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    
    # Loop through every single page in the PDF. Extract the text if it exists, otherwise return an empty string ""
    pages = [page.extract_text() or "" for page in reader.pages]
    
    # Take the list of text from all pages and glue them together into one massive, continuous string, separated by newlines
    return "\n".join(pages)
