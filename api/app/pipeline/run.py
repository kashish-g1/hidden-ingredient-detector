from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel

from app.pipeline.analyze import Summary, summarize
from app.pipeline.detect import SugarDetector, SugarMatch
from app.pipeline.extract import extract_ingredient_text
from app.pipeline.ocr import OcrEngine, OcrLine
from app.pipeline.photo import PhotoError, prepare_photo
from app.pipeline.separate import Ingredient, parse_ingredients

NO_LIST_FOUND = (
    "We couldn't find the word \"Ingredients\", so we checked all the text in the photo."
)
HARD_TO_READ = (
    "Some of the ingredient list was hard to read, so sugars may be missing and "
    "positions may be wrong. Try a closer photo, taken straight on."
)
BUSY = "We're reading a lot of photos right now. Please try again in a minute."

MAX_WAIT_SECONDS = 30

# One worker means one photo at a time. Each photo needs a lot of memory.
reader = ThreadPoolExecutor(max_workers=1)


class BusyError(Exception):
    """Too many photos are waiting. The message is written for the user."""


class ScanResult(BaseModel):
    summary: Summary
    matches: list[SugarMatch]
    ingredients: list[Ingredient]


class PhotoScanResult(ScanResult):
    text: str
    warnings: list[str]


def scan_text(text: str, detector: SugarDetector) -> ScanResult:
    """Run every text step of the pipeline, in order."""
    ingredients = parse_ingredients(text)
    matches = detector.detect(ingredients)
    return ScanResult(
        summary=summarize(matches), matches=matches, ingredients=ingredients
    )


def read_photo(data: bytes, ocr: OcrEngine) -> list[OcrLine]:
    """Wait for the reader to be free, then read every line in the photo."""
    job = reader.submit(lambda: ocr.read(prepare_photo(data)))
    try:
        return job.result(timeout=MAX_WAIT_SECONDS)
    except TimeoutError as error:
        job.cancel()  # Nobody is waiting for this photo any more.
        raise BusyError(BUSY) from error


def scan_photo(
    data: bytes, ocr: OcrEngine, detector: SugarDetector
) -> PhotoScanResult:
    """Run the whole pipeline, from an uploaded file to the sugars in it."""
    extracted = extract_ingredient_text(read_photo(data, ocr))
    if not extracted.text:
        raise PhotoError(
            "We couldn't read any text. Try better light, and fill the photo "
            "with the ingredient list."
        )

    warnings = []
    if not extracted.heading_found:
        warnings.append(NO_LIST_FOUND)
    if extracted.unclear_lines:
        warnings.append(HARD_TO_READ)

    result = scan_text(extracted.text, detector)
    return PhotoScanResult(
        summary=result.summary,
        matches=result.matches,
        ingredients=result.ingredients,
        text=extracted.text,
        warnings=warnings,
    )