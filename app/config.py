
from pathlib import Path
import hashlib
import os

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "sample_docs"
CHROMA_DIR = BASE_DIR / "chroma_db"
AUDIT_FILE = BASE_DIR / "audit.jsonl"

# API configuration
API_KEYS = {
    hashlib.sha256("hr_key".encode()).hexdigest(): {
        "team": "hr",
        "revoked": False,
    },
    hashlib.sha256("finance_key".encode()).hexdigest(): {
        "team": "finance",
        "revoked": False,
    },
    hashlib.sha256("general_key".encode()).hexdigest(): {
        "team": "general",
        "revoked": False,
    },
    hashlib.sha256("revoked_key".encode()).hexdigest(): {
        "team": "general",
        "revoked": True,
    },
}

# Team document access
TEAM_ACCESS = {
    "hr": ["hr", "all"],
    "finance": ["finance", "all"],
    "general": ["all"],
}

# Model configuration
HANDBOOK_CHUNK_MODE = os.getenv("HANDBOOK_CHUNK_MODE", "subsection").lower()

if HANDBOOK_CHUNK_MODE not in {"chapter", "subsection"}:
    raise ValueError("HANDBOOK_CHUNK_MODE must be 'chapter' or 'subsection'.")

COLLECTION_NAME = "company_knowledge"
