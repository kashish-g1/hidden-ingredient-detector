from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import DICTIONARY_DIR
from app.dictionary import load_dictionary, load_guards
from app.pipeline.detect import SugarDetector
from app.routes import scans


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Prepare everything the API needs before it accepts requests."""
    app.state.detector = SugarDetector(
        load_dictionary(DICTIONARY_DIR / "sugars.yaml"),
        load_guards(DICTIONARY_DIR / "guards.yaml"),
    )
    yield


app = FastAPI(
    title="Hidden Ingredient Detector API", version="0.1.0", lifespan=lifespan
)
app.include_router(scans.router)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}