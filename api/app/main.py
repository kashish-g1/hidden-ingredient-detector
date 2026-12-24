from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.config import DICTIONARY_DIR, WEB_DIR
from app.pipeline.detect import build_detector
from app.pipeline.ocr import RapidOcrEngine
from app.routes import scans


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Prepare everything the API needs before it accepts requests."""
    app.state.detector = build_detector(DICTIONARY_DIR)
    app.state.ocr = RapidOcrEngine()
    yield


app = FastAPI(
    title="Hidden Ingredient Detector API", version="0.1.0", lifespan=lifespan
)
app.include_router(scans.router)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def serve_web_page(api: FastAPI, folder: Path) -> None:
    """Serve the built web page at /, if "npm run build" has made one."""
    if folder.is_dir():
        api.frontend("/", directory=folder)


serve_web_page(app, WEB_DIR)
