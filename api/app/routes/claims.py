from typing import Annotated

from fastapi import APIRouter, Form

from app.pipeline.run import FrontResult, scan_front
from app.routes.dependencies import Checker, Detector, LabelText, Ocr, PhotoFile

router = APIRouter(prefix="/api/v1/claims", tags=["claims"])


@router.post("")
def create_claim_check(
    photo: PhotoFile,
    ingredients: Annotated[LabelText, Form()],
    ocr: Ocr,
    detector: Detector,
    checker: Checker,
) -> FrontResult:
    """Compare the front of a packet with its ingredient list."""
    return scan_front(photo, ingredients, ocr, detector, checker)
