from fastapi import APIRouter

from app.pipeline.nutrition import Nutrition
from app.pipeline.run import scan_table
from app.routes.dependencies import Ocr, PhotoFile

router = APIRouter(prefix="/api/v1/nutrition", tags=["nutrition"])


@router.post("")
def create_nutrition_scan(photo: PhotoFile, ocr: Ocr) -> Nutrition:
    """Read the exact amount of sugar from the nutrition table."""
    return scan_table(photo, ocr)
