from fastapi import APIRouter
from pydantic import BaseModel

from app.pipeline.run import PhotoScanResult, ScanResult, scan_photo, scan_text
from app.routes.dependencies import (
    Detector,
    Finder,
    LabelText,
    Ocr,
    PhotoFile,
)

router = APIRouter(prefix="/api/v1/scans", tags=["scans"])


class TextScanRequest(BaseModel):
    text: LabelText


@router.post("")
def create_photo_scan(
    photo: PhotoFile, ocr: Ocr, detector: Detector, allergen_finder: Finder
) -> PhotoScanResult:
    """Find the sugars and the allergens in a photo of a food label."""
    return scan_photo(photo, ocr, detector, allergen_finder)


@router.post("/text")
def create_text_scan(body: TextScanRequest, detector: Detector) -> ScanResult:
    """Find the sugars in typed or pasted label text."""
    return scan_text(body.text, detector)
