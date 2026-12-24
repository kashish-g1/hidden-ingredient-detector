import io
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from PIL import Image

from app.pipeline import run
from app.pipeline.ocr import OcrLine
from tests.helpers import make_line


class SlowOcr:
    """Takes a moment to read, and counts its reads and how many overlapped."""

    def __init__(self) -> None:
        self.reads = 0
        self.active = 0
        self.most_active = 0

    def read(self, image) -> list[OcrLine]:
        self.reads += 1
        self.active += 1
        self.most_active = max(self.most_active, self.active)
        time.sleep(0.02)
        self.active -= 1
        return [make_line("Ingredients: honey")]


@pytest.fixture
def photo() -> bytes:
    file = io.BytesIO()
    Image.new("RGB", (200, 200), "white").save(file, "PNG")
    return file.getvalue()


def test_photos_are_read_one_at_a_time(photo):
    ocr = SlowOcr()

    with ThreadPoolExecutor(max_workers=5) as people:
        results = list(people.map(lambda _: run.read_photo(photo, ocr), range(5)))

    assert len(results) == 5
    assert ocr.reads == 5
    assert ocr.most_active == 1


def test_waiting_too_long_gives_up(photo, monkeypatch):
    monkeypatch.setattr(run, "MAX_WAIT_SECONDS", 0.01)
    ocr = SlowOcr()
    finish = Event()
    slow_job = run.reader.submit(finish.wait)

    with pytest.raises(run.BusyError, match="try again"):
        run.read_photo(photo, ocr)

    finish.set()
    slow_job.result()
    run.reader.submit(lambda: None).result()  # Let anything left over run.
    assert ocr.reads == 0
