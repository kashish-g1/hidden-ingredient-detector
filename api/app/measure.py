"""Measures how well the app reads photos of real packets.

Usage: uv run python -m app.measure practice
"""

import statistics
import sys
import time
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path
from urllib.request import Request, urlopen

import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from rapidfuzz import fuzz

from app.config import DICTIONARY_DIR, PROJECT_ROOT
from app.pipeline.allergens import build_allergen_finder
from app.pipeline.detect import SugarDetector, build_detector
from app.pipeline.normalize import normalize_name
from app.pipeline.ocr import RapidOcrEngine
from app.pipeline.photo import PhotoError
from app.pipeline.run import PhotoScanResult, scan_photo, scan_text

LABELS_FILE = PROJECT_ROOT / "eval" / "labels.yaml"
PHOTO_DIR = PROJECT_ROOT / "eval" / "photos"
USER_AGENT = "label-accuracy-check/1.0"
MIN_SIMILARITY = 80  # In percent. "lnvert Syrup" still counts as "Invert Syrup".


class Part(StrEnum):
    PRACTICE = "practice"  # We may look at these, and fix what goes wrong.
    TEST = "test"  # We only measure these. Otherwise the result isn't honest.


class Label(BaseModel):
    """A photo of a packet, and what is printed on it."""

    model_config = ConfigDict(extra="forbid")

    code: str
    product: str
    part: Part
    photo: str
    text: str
    sugars: list[str]
    maybe: list[str] = []  # Can be a sugar, like "malt product". Never counted.

    @model_validator(mode="after")
    def check_sugars(self) -> "Label":
        """Every sugar has to be in the text, in the same order."""
        start = 0
        for name in self.sugars:
            position = self.text.find(name, start)
            if position == -1:
                raise ValueError(f"'{name}' isn't in the text of {self.product}")
            start = position + len(name)
        return self


class Outcome(BaseModel):
    """How the app did on one label."""

    label: Label
    missed: list[str]
    wrong: list[str]
    likeness: float  # How much of the text was read correctly, in percent.
    is_sure: bool  # False if the app asks for a better photo.
    is_same_rating: bool  # Compared with the rating of the printed text.
    seconds: float

    @property
    def found(self) -> int:
        return len(self.label.sugars) - len(self.missed)


def load_labels(path: Path = LABELS_FILE) -> list[Label]:
    with path.open(encoding="utf-8") as file:
        return [Label.model_validate(label) for label in yaml.safe_load(file)["labels"]]


def get_photo(label: Label) -> bytes:
    """Read a photo from this computer, and download it the first time."""
    path = PHOTO_DIR / f"{label.code}.jpg"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = Request(label.photo, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=60) as response:
            path.write_bytes(response.read())
        time.sleep(1)  # The website is free for everyone, so we go slowly.
    return path.read_bytes()


def find_differences(
    expected: list[str], found: list[str]
) -> tuple[list[str], list[str]]:
    """Return the names we missed, and the ones we shouldn't have found."""
    missed, wrong = list(expected), list(found)
    for compare in (fuzz.ratio, fuzz.partial_ratio):  # The closest ones go first.
        for name in list(missed):
            for other in wrong:
                likeness = compare(normalize_name(name), normalize_name(other))
                if likeness >= MIN_SIMILARITY:
                    missed.remove(name)
                    wrong.remove(other)
                    break
    return missed, wrong


def check_label(
    label: Label, scan: Callable[[], PhotoScanResult], detector: SugarDetector
) -> Outcome:
    """Scan one photo, and compare the answer with what is printed."""
    start = time.perf_counter()
    try:
        result = scan()
    except PhotoError:
        result = None
    seconds = time.perf_counter() - start

    found = [m.label_text for m in result.matches if m.is_sugar] if result else []
    missed, wrong = find_differences(label.sugars, found)
    _, wrong = find_differences(label.maybe, wrong)
    truth = scan_text(label.text, detector).rating
    rating = result.rating if result else None
    return Outcome(
        label=label,
        missed=missed,
        wrong=wrong,
        likeness=fuzz.ratio(
            normalize_name(label.text), normalize_name(result.text if result else "")
        ),
        is_sure=result is not None and not result.warnings,
        is_same_rating=(rating and rating.concern) == (truth and truth.concern),
        seconds=seconds,
    )


def describe_outcome(outcome: Outcome) -> str:
    """Write one line about one label."""
    total = len(outcome.label.sugars)
    line = (
        f"{outcome.found:2} of {total:2}  {outcome.likeness:3.0f}%  "
        f"{outcome.seconds:4.1f} s  {outcome.label.product}"
    )
    if outcome.missed:
        line += f" | missed: {', '.join(outcome.missed)}"
    if outcome.wrong:
        line += f" | wrong: {', '.join(outcome.wrong)}"
    if not outcome.is_sure:
        line += " | asks for a better photo"
    elif not outcome.is_same_rating:
        line += " | another rating"
    return line


def describe_total(name: str, outcomes: list[Outcome]) -> str:
    """Add up the labels."""
    if not outcomes:
        return f"{name}: no labels"
    total = sum(len(outcome.label.sugars) for outcome in outcomes)
    found = sum(outcome.found for outcome in outcomes)
    wrong = sum(len(outcome.wrong) for outcome in outcomes)
    perfect = sum(not outcome.missed and not outcome.wrong for outcome in outcomes)
    same_rating = sum(outcome.is_same_rating for outcome in outcomes)
    likeness = statistics.median(outcome.likeness for outcome in outcomes)
    return (
        f"{name}: {len(outcomes)} labels\n"
        f"  found {found} of {total} sugars ({found / max(total, 1):.0%})\n"
        f"  {found} of {found + wrong} answers are right "
        f"({found / max(found + wrong, 1):.0%})\n"
        f"  no mistake at all on {perfect} labels ({perfect / len(outcomes):.0%})\n"
        f"  the right rating on {same_rating} labels\n"
        f"  half of the texts are at least {likeness:.0f}% right"
    )


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in list(Part):
        sys.exit(__doc__)
    labels = [label for label in load_labels() if label.part == sys.argv[1]]

    ocr = RapidOcrEngine()
    detector = build_detector(DICTIONARY_DIR)
    allergen_finder = build_allergen_finder(DICTIONARY_DIR)
    outcomes = []
    for label in labels:
        photo = get_photo(label)
        outcome = check_label(
            label,
            lambda photo=photo: scan_photo(photo, ocr, detector, allergen_finder),
            detector,
        )
        outcomes.append(outcome)
        print(describe_outcome(outcome), flush=True)

    print()
    print(describe_total("All photos", outcomes))
    print(describe_total("Clear photos", [o for o in outcomes if o.is_sure]))


if __name__ == "__main__":
    main()
