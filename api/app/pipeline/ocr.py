from typing import Protocol

import numpy as np
from pydantic import BaseModel
from rapidocr import RapidOCR

from app.config import OCR_THREADS


class OcrLine(BaseModel):
    text: str
    confidence: float
    box: list[tuple[float, float]]


class OcrEngine(Protocol):
    """Anything that can read lines of text from an image."""

    def read(self, image: np.ndarray) -> list[OcrLine]: ...


class RapidOcrEngine:
    def __init__(self) -> None:
        # Keep even the worst lines, so later steps know that text was missed.
        self._ocr = RapidOCR(
            params={
                "Global.log_level": "warning",
                "Global.text_score": 0.0,
                "EngineConfig.onnxruntime.intra_op_num_threads": OCR_THREADS,
            }
        )

    def read(self, image: np.ndarray) -> list[OcrLine]:
        """Read every line of text, with its confidence and four corners."""
        bgr_image = image[:, :, ::-1]  # RapidOCR expects blue, green, red.
        result = self._ocr(bgr_image)
        if result.txts is None:
            return []
        return [
            OcrLine(text=text, confidence=score, box=box.tolist())
            for text, score, box in zip(
                result.txts, result.scores, result.boxes, strict=True
            )
        ]