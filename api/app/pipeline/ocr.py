from typing import NamedTuple, Protocol

import numpy as np
from pydantic import BaseModel
from rapidocr import RapidOCR
from rapidocr.ch_ppocr_rec import TextRecInput

from app.config import OCR_THREADS
from app.pipeline.lines import TextLine, cut_out, find_lines, zoom_in

# Lines are found in a smaller copy of the photo. That's faster than in the
# whole one and finds just as much. They are read at full size.
FINDING_SIZE = 960
CLEAR_CONFIDENCE = 0.8  # Below this, expect mistakes.
POINTS_IN_PATH = 10


class OcrLine(BaseModel):
    """A line of text, or a piece of one. Its place is in the upright photo."""

    text: str
    confidence: float
    path: list[tuple[float, float]]  # Through the middle, from start to end.
    height: float


class OcrEngine(Protocol):
    """Anything that can read lines of text from an image."""

    def read(self, image: np.ndarray) -> list[OcrLine]: ...


class Reading(NamedTuple):
    confidence: float
    text: str


def choose_points(path: np.ndarray) -> list[tuple[float, float]]:
    """A few points are enough to know where a line is."""
    numbers = np.linspace(0, len(path) - 1, POINTS_IN_PATH).round().astype(int)
    return [(float(x), float(y)) for x, y in path[numbers]]


class RapidOcrEngine:
    def __init__(self) -> None:
        library = RapidOCR(
            params={
                "Global.log_level": "warning",
                "Det.limit_type": "max",
                "Det.limit_side_len": FINDING_SIZE,
                "EngineConfig.onnxruntime.intra_op_num_threads": OCR_THREADS,
            }
        )
        # We use its two models one by one, to pull lines straight in between.
        self._detector = library._load_det_model()
        self._reader = library._load_rec_model()

    def read(self, image: np.ndarray) -> list[OcrLine]:
        """Read every line of text, with its confidence and its place."""
        photo = np.ascontiguousarray(image[:, :, ::-1])  # Blue, green, red.
        lines = self._find_lines(photo)
        if lines:  # Look again from closer, with the text upright. That finds more.
            photo = zoom_in(photo, lines)
            lines = self._find_lines(photo)
        strips = [cut_out(photo, line) for line in lines]
        readings = self._read_strips(strips)

        # A line that is hard to read may be upside down. If most lines are, the
        # whole photo is, and then we don't trust the other lines either.
        unclear = [
            number
            for number, reading in enumerate(readings)
            if reading.confidence < CLEAR_CONFIDENCE
        ]
        turned = self._read_upside_down(strips, readings, unclear)
        if len(turned) > len(lines) / 2:
            others = [number for number in range(len(lines)) if number not in unclear]
            turned += self._read_upside_down(strips, readings, others)

        return [
            OcrLine(
                text=reading.text,
                confidence=reading.confidence,
                path=choose_points(line.path[::-1] if number in turned else line.path),
                height=line.height,
            )
            for number, (line, reading) in enumerate(zip(lines, readings, strict=True))
            if reading.text.strip()
        ]

    def _find_lines(self, photo: np.ndarray) -> list[TextLine]:
        prepared = self._detector.get_preprocess()(photo)
        certainty = self._detector.session(prepared)[0, 0]
        height, width = certainty.shape
        scale = (photo.shape[1] / width, photo.shape[0] / height)
        return find_lines(certainty, scale)

    def _read_upside_down(
        self, strips: list[np.ndarray], readings: list[Reading], numbers: list[int]
    ) -> list[int]:
        """Turn some lines around, and keep the readings that are better then."""
        attempts = self._read_strips([strips[number][::-1, ::-1] for number in numbers])
        better = []
        for number, attempt in zip(numbers, attempts, strict=True):
            if attempt.confidence > readings[number].confidence:
                readings[number] = attempt
                better.append(number)
        return better

    def _read_strips(self, strips: list[np.ndarray]) -> list[Reading]:
        if not strips:
            return []
        result = self._reader(TextRecInput(img=strips, return_word_box=False))
        return [
            Reading(confidence, text)
            for text, confidence in zip(result.txts, result.scores, strict=True)
        ]
