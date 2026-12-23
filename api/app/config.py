import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parents[2]

DICTIONARY_DIR = Path(os.environ.get("DICTIONARY_DIR", PROJECT_ROOT / "dictionary"))