from pydantic import BaseModel

from app.pipeline.analyze import Summary, summarize
from app.pipeline.detect import SugarDetector, SugarMatch
from app.pipeline.extract import extract_ingredient_text
from app.pipeline.ocr import OcrEngine
from app.pipeline.photo import PhotoError, prepare_photo
from app.pipeline.separate import Ingredient, parse_ingredients

NO_LIST_FOUND = (
    "We couldn't find the word \"Ingredients\", so we checked all the text in the photo."
)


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


def scan_photo(
    data: bytes, ocr: OcrEngine, detector: SugarDetector
) -> PhotoScanResult:
    """Run the whole pipeline, from an uploaded file to the sugars in it."""
    lines = ocr.read(prepare_photo(data))
    if not lines:
        raise PhotoError(
            "We couldn't read any text. Try better light, and fill the photo "
            "with the ingredient list."
        )
    extracted = extract_ingredient_text(lines)
    result = scan_text(extracted.text, detector)
    return PhotoScanResult(
        summary=result.summary,
        matches=result.matches,
        ingredients=result.ingredients,
        text=extracted.text,
        warnings=[] if extracted.heading_found else [NO_LIST_FOUND],
    )