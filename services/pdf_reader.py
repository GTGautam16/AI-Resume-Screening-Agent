from pathlib import Path
from pypdf import PdfReader
import re

UPLOAD_FOLDER = Path("uploads")


def save_uploaded_file(uploaded_file):
    """
    Save uploaded PDF to uploads folder.
    Works with both Streamlit and FastAPI uploads.
    """

    UPLOAD_FOLDER.mkdir(exist_ok=True)

    filename = getattr(uploaded_file, "name", None)

    if filename is None:
        filename = uploaded_file.filename

    file_path = UPLOAD_FOLDER / filename

    with open(file_path, "wb") as f:

        # Streamlit
        if hasattr(uploaded_file, "getbuffer"):
            f.write(uploaded_file.getbuffer())

        # FastAPI
        else:
            f.write(uploaded_file.file.read())

    return file_path

def extract_text_from_pdf(pdf_path, max_pages=None):
    """
    Extract text from a PDF file with optional max_pages safety limit.
    """

    try:
        reader = PdfReader(pdf_path)

        text = ""
        pages = reader.pages[:max_pages] if max_pages is not None else reader.pages

        for page in pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

        return text

    except Exception as e:
        raise Exception(f"Unable to read PDF: {e}")

def clean_text(text):
    """
    Clean extracted PDF text.
    """

    # Replace multiple spaces/tabs with a single space
    text = re.sub(r"[ \t]+", " ", text)

    # Replace 3 or more newlines with 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove leading/trailing whitespace
    text = text.strip()

    return text

def preprocess_job_description(text, max_words=1200):
    """
    Intelligently cleans and budgets Job Description text.
    Strips out extraneous interview question guides, Q&A banks, and appendices
    while preserving job title, core requirements, qualifications, and responsibilities.
    """
    cleaned = clean_text(text)

    # Cut off common interview guide / appendix demarcations
    guide_markers = [
        r"(?i)\btechnical\s+interview\s+guide\b",
        r"(?i)\binterview\s+questions?\s*(?:guide|bank|table|contents)?\b",
        r"(?i)\bpart\s+1\s*:\s*php\s+programming\b",
        r"(?i)\bpart\s+1\s*:\s*[a-z\s]+questions\b",
        r"(?i)\bsample\s+interview\s+questions\b",
        r"(?i)\bappendix\b"
    ]

    for marker in guide_markers:
        match = re.search(marker, cleaned)
        if match and match.start() > 200:
            cleaned = cleaned[:match.start()].strip()
            break

    words = cleaned.split()
    if len(words) > max_words:
        cleaned = " ".join(words[:max_words]) + "\n\n[...Job Description condensed for evaluation...]"

    return cleaned

def preprocess_resume(text, max_words=1500):
    """
    Cleans and budgets Resume text, preserving core qualifications,
    skills, experience, and education within a token-safe window.
    """
    cleaned = clean_text(text)
    words = cleaned.split()
    if len(words) > max_words:
        cleaned = " ".join(words[:max_words]) + "\n\n[...Resume content condensed for evaluation...]"
    return cleaned


def estimate_tokens(text):
    """Estimate token count using tiktoken when available, falling back to word ratio."""
    if not text:
        return 0
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return int(len(text.split()) * 1.33)