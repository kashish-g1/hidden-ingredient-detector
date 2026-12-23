from pydantic import BaseModel

from app.pipeline.analyze import Summary, summarize
from app.pipeline.detect import SugarDetector, SugarMatch
from app.pipeline.separate import Ingredient, parse_ingredients


class ScanResult(BaseModel):
    summary: Summary
    matches: list[SugarMatch]
    ingredients: list[Ingredient]


def scan_text(text: str, detector: SugarDetector) -> ScanResult:
    """Run every text step of the pipeline, in order."""
    ingredients = parse_ingredients(text)
    matches = detector.detect(ingredients)
    return ScanResult(
        summary=summarize(matches), matches=matches, ingredients=ingredients
    )