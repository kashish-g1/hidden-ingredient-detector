from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from pydantic import BaseModel, StringConstraints

from app.pipeline.detect import SugarDetector
from app.pipeline.ocr import OcrEngine
from app.pipeline.photo import MAX_BYTES, PhotoError
from app.pipeline.run import (
    BusyError,
    PhotoScanResult,
    ScanResult,
    scan_photo,
    scan_text,
)

router = APIRouter(prefix="/api/v1/scans", tags=["scans"])

LabelText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]


class TextScanRequest(BaseModel):
    text: LabelText


def get_detector(request: Request) -> SugarDetector:
    return request.app.state.detector


def get_ocr(request: Request) -> OcrEngine:
    return request.app.state.ocr


@router.post("")
def create_photo_scan(
    photo: UploadFile,
    ocr: Annotated[OcrEngine, Depends(get_ocr)],
    detector: Annotated[SugarDetector, Depends(get_detector)],
) -> PhotoScanResult:
    """Find the sugars in a photo of a food label."""
    # One byte over the limit is enough to know that the file is too big.
    data = photo.file.read(MAX_BYTES + 1)
    try:
        return scan_photo(data, ocr, detector)
    except PhotoError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except BusyError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/text")
def create_text_scan(
    body: TextScanRequest,
    detector: Annotated[SugarDetector, Depends(get_detector)],
) -> ScanResult:
    """Find the sugars in typed or pasted label text."""
    return scan_text(body.text, detector)
