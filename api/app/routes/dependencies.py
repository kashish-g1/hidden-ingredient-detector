"""What the routes need, made once when the API starts."""

from typing import Annotated

from fastapi import Depends, Request, UploadFile
from pydantic import StringConstraints

from app.pipeline.allergens import AllergenFinder
from app.pipeline.claims import ClaimChecker
from app.pipeline.detect import SugarDetector
from app.pipeline.ocr import OcrEngine
from app.pipeline.photo import MAX_BYTES


def get_detector(request: Request) -> SugarDetector:
    return request.app.state.detector


def get_ocr(request: Request) -> OcrEngine:
    return request.app.state.ocr


def get_claim_checker(request: Request) -> ClaimChecker:
    return request.app.state.claim_checker


def get_allergen_finder(request: Request) -> AllergenFinder:
    return request.app.state.allergen_finder


def read_photo_file(photo: UploadFile) -> bytes:
    # One byte over the limit is enough to know that the file is too big.
    return photo.file.read(MAX_BYTES + 1)


Detector = Annotated[SugarDetector, Depends(get_detector)]
Ocr = Annotated[OcrEngine, Depends(get_ocr)]
Checker = Annotated[ClaimChecker, Depends(get_claim_checker)]
Finder = Annotated[AllergenFinder, Depends(get_allergen_finder)]
PhotoFile = Annotated[bytes, Depends(read_photo_file)]
LabelText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]
