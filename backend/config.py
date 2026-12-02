
import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


GENERATION_MODEL = os.getenv(
    "GENERATION_MODEL",
    "gemini-3.5-flash-lite"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "gemini-embedding-001"
)


CHROMA_DB_PATH = BASE_DIR / os.getenv("CHROMA_DB_PATH", "chroma_db")

DOCUMENT_STORAGE_PATH = BASE_DIR / os.getenv(
    "DOCUMENT_STORAGE_PATH", "uploaded_documents"
)

CHAT_DATABASE_PATH = BASE_DIR / os.getenv("CHAT_DATABASE_PATH", "studyrag.db")


ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]


MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "20"))

MAX_QUESTION_LENGTH = int(os.getenv("MAX_QUESTION_LENGTH", "5000"))

if MAX_UPLOAD_SIZE_MB <= 0 or MAX_QUESTION_LENGTH <= 0:
    raise ValueError("MAX_UPLOAD_SIZE_MB and MAX_QUESTION_LENGTH must be positive.")
