import re
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel

from app.pipeline.allergens import AllergenFinder, Allergens
from app.pipeline.analyze import (
    Rating,
    Summary,
    rate_matches,
    rate_product,
    summarize,
)
from app.pipeline.claims import ClaimCheck, ClaimChecker, Label
from app.pipeline.detect import SugarDetector, SugarMatch
from app.pipeline.extract import extract_ingredient_text, is_table_cell
from app.pipeline.layout import BADGE_GAP, LIST_GAP, MIN_CONFIDENCE, arrange
from app.pipeline.nutrition import Nutrition, explain_failure, find_nutrition
from app.pipeline.ocr import OcrEngine, OcrLine
from app.pipeline.photo import PhotoError, prepare_photo
from app.pipeline.separate import Ingredient, parse_ingredients
from app.pipeline.share import add_shares

NO_LIST_FOUND = (
    "We couldn't find the word \"Ingredients\", so we checked all the text in the photo."
)
HARD_TO_READ = (
    "Some of the ingredient list was hard to read, so sugars may be missing and "
    "positions may be wrong. Try a closer photo, taken straight on."
)
NO_FRONT_TEXT = (
    "We couldn't read any text. Try better light, and move closer to the packet."
)
NOT_THE_FRONT = (
    "This looks like the ingredient list. Please photograph the front of the packet."
)
BUSY = "We're reading a lot of photos right now. Please try again in a minute."

INGREDIENTS_HEADING = re.compile(r"\bingredients?\s*:", re.IGNORECASE)
MAX_WAIT_SECONDS = 30

# One worker means one photo at a time. Each photo needs a lot of memory.
reader = ThreadPoolExecutor(max_workers=1)


class BusyError(Exception):
    """Too many photos are waiting. The message is written for the user."""


class ScanResult(BaseModel):
    summary: Summary
    rating: Rating | None  # None without sugars, or if the photo was unclear.
    matches: list[SugarMatch]
    ingredients: list[Ingredient]


class PhotoScanResult(ScanResult):
    nutrition: Nutrition | None  # If the photo also shows the nutrition table.
    allergens: Allergens
    text: str
    warnings: list[str]


class FrontResult(BaseModel):
    claims: list[ClaimCheck]
    text: str


def scan_text(text: str, detector: SugarDetector, is_clear: bool = True) -> ScanResult:
    """Run every text step of the pipeline, in order."""
    ingredients = parse_ingredients(text)
    if is_clear:
        ingredients = add_shares(ingredients)
    matches = detector.detect(ingredients)
    rating = None
    if is_clear:
        matches = rate_matches(matches, ingredients)
        rating = rate_product(matches, ingredients)
    return ScanResult(
        summary=summarize(matches),
        rating=rating,
        matches=matches,
        ingredients=ingredients,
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
    data: bytes,
    ocr: OcrEngine,
    detector: SugarDetector,
    allergen_finder: AllergenFinder,
) -> PhotoScanResult:
    """Run the whole pipeline, from an uploaded file to what's in the packet."""
    lines = read_photo(data, ocr)
    list_lines = [line for line in lines if not is_table_cell(line.text)]
    rows = [row for block in arrange(list_lines, LIST_GAP) for row in block]
    extracted = extract_ingredient_text(rows)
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

    # A missed or misread line changes every amount and position after it.
    result = scan_text(extracted.text, detector, is_clear=not warnings)
    return PhotoScanResult(
        summary=result.summary,
        rating=result.rating,
        matches=result.matches,
        ingredients=result.ingredients,
        nutrition=find_nutrition(lines),
        allergens=allergen_finder.find(result.ingredients, extracted.rest),
        text=extracted.text,
        warnings=warnings,
    )


def scan_table(data: bytes, ocr: OcrEngine) -> Nutrition:
    """Read the exact amount of sugar from a photo of the nutrition table."""
    lines = read_photo(data, ocr)
    nutrition = find_nutrition(lines)
    if not nutrition:
        raise PhotoError(explain_failure(lines))
    return nutrition


def scan_front(
    data: bytes,
    ingredient_text: str,
    ocr: OcrEngine,
    detector: SugarDetector,
    checker: ClaimChecker,
) -> FrontResult:
    """Compare a photo of the front with an ingredient list we read before."""
    lines = [
        line for line in read_photo(data, ocr) if line.confidence >= MIN_CONFIDENCE
    ]
    blocks = arrange(lines, BADGE_GAP)
    texts = ["\n".join(row.text for row in block) for block in blocks]
    text = "\n".join(texts)
    if not text:
        raise PhotoError(NO_FRONT_TEXT)
    if INGREDIENTS_HEADING.search(text):
        raise PhotoError(NOT_THE_FRONT)

    scan = scan_text(ingredient_text, detector)
    label = Label(scan.ingredients, scan.matches)
    return FrontResult(claims=checker.check(texts, label), text=text)
