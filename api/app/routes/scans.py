from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, StringConstraints

from app.pipeline.detect import SugarDetector
from app.pipeline.run import ScanResult, scan_text

router = APIRouter(prefix="/api/v1/scans", tags=["scans"])

LabelText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]


class TextScanRequest(BaseModel):
    text: LabelText


def get_detector(request: Request) -> SugarDetector:
    return request.app.state.detector


@router.post("/text")
def create_text_scan(
    body: TextScanRequest,
    detector: Annotated[SugarDetector, Depends(get_detector)],
) -> ScanResult:
    """Find the sugars in typed or pasted label text."""
    return scan_text(body.text, detector)