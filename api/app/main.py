from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import DICTIONARY_DIR, VERSION, WEB_DIR, WEB_ORIGINS
from app.pipeline.allergens import build_allergen_finder
from app.pipeline.claims import build_claim_checker
from app.pipeline.detect import build_detector
from app.pipeline.ocr import RapidOcrEngine
from app.pipeline.photo import MAX_BYTES, TOO_LARGE, PhotoError
from app.pipeline.run import BusyError
from app.routes import claims, nutrition, scans

# A photo, and the lines that a browser writes around it in the same request.
MAX_REQUEST_BYTES = MAX_BYTES + 100_000


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Prepare everything the API needs before it accepts requests."""
    app.state.detector = build_detector(DICTIONARY_DIR)
    app.state.claim_checker = build_claim_checker(DICTIONARY_DIR)
    app.state.allergen_finder = build_allergen_finder(DICTIONARY_DIR)
    app.state.ocr = RapidOcrEngine()
    yield


app = FastAPI(
    title="Hidden Ingredient Detector API", version="0.1.0", lifespan=lifespan
)
app.include_router(scans.router)
app.include_router(nutrition.router)
app.include_router(claims.router)


@app.middleware("http")
async def refuse_huge_requests(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Turn a huge file away before it arrives and fills our disk."""
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or int(size) > MAX_REQUEST_BYTES:
            return JSONResponse({"detail": TOO_LARGE}, status_code=413)
    return await call_next(request)


# The last one added comes first, so our page can also read the answer above.
app.add_middleware(
    CORSMiddleware, allow_origins=WEB_ORIGINS, allow_methods=["GET", "POST"]
)


@app.exception_handler(PhotoError)
def refuse_photo(request: Request, error: PhotoError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=422)


@app.exception_handler(BusyError)
def ask_to_wait(request: Request, error: BusyError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=503)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Say that the API works, and which version of the code it is."""
    return {"status": "ok", "version": VERSION}


def serve_web_page(api: FastAPI, folder: Path) -> None:
    """Serve the built web page at /, if "npm run build" has made one."""
    if folder.is_dir():
        api.frontend("/", directory=folder)


serve_web_page(app, WEB_DIR)
