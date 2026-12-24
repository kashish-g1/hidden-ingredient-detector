import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parents[2]

DICTIONARY_DIR = Path(os.environ.get("DICTIONARY_DIR", PROJECT_ROOT / "dictionary"))
WEB_DIR = Path(os.environ.get("WEB_DIR", PROJECT_ROOT / "web" / "dist"))
