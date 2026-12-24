import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parents[2]

DICTIONARY_DIR = Path(os.environ.get("DICTIONARY_DIR", PROJECT_ROOT / "dictionary"))
WEB_DIR = Path(os.environ.get("WEB_DIR", PROJECT_ROOT / "web" / "dist"))

# Our web page has another address than the API. A browser only lets the two
# talk if the API says that it knows this address.
WEB_ORIGINS = os.environ.get("WEB_ORIGINS", "https://kashish-g1.github.io").split()

# Which commit is running. The Dockerfile fills this in.
VERSION = os.environ.get("VERSION", "local")

# How many processors the text reader uses. It takes all it can see, and that is
# too many on a rented server: we only get a part of the processors there, and
# the threads keep each other waiting. -1 means that it may choose.
OCR_THREADS = int(os.environ.get("OCR_THREADS", "-1"))
