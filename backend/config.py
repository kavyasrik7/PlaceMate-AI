"""Central configuration for PlaceMate AI."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EVAL_DATA_DIR = DATA_DIR / "eval"

DB_PATH = PROCESSED_DATA_DIR / "placemate.db"
CHUNKS_JSON_PATH = PROCESSED_DATA_DIR / "chunks.json"
EVAL_QUESTIONS_PATH = EVAL_DATA_DIR / "eval_questions.json"
ADVERSARIAL_QUESTIONS_PATH = EVAL_DATA_DIR / "adversarial_queries.json"
INGESTION_REPORT_PATH = PROCESSED_DATA_DIR / "ingestion_report.json"

DEFAULT_PDF_FILENAME = "Placement_RAG_Dataset_Enhanced.pdf"
