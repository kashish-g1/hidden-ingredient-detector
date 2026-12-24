import subprocess
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from app.config import PROJECT_ROOT
from app.pipeline.ocr import RapidOcrEngine


@pytest.fixture(scope="module")
def engine():
    return RapidOcrEngine()


def draw_label(*lines: str) -> np.ndarray:
    """Draw black text on a white background, like a very clean photo."""
    image = Image.new("RGB", (1000, 100 + 70 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=40)
    for number, line in enumerate(lines):
        draw.text((40, 40 + 70 * number), line, fill="black", font=font)
    return np.array(image)


def test_lines_are_read_in_order(engine):
    lines = engine.read(draw_label("Ingredients: wheat flour, sugar,", "liquid glucose, salt"))

    assert len(lines) == 2
    assert "sugar" in lines[0].text
    assert "liquid glucose" in lines[1].text


def test_each_line_has_a_confidence_and_four_corners(engine):
    [line] = engine.read(draw_label("invert sugar syrup"))

    assert 0.5 < line.confidence <= 1
    assert len(line.box) == 4


def test_blank_image_gives_no_lines(engine):
    assert engine.read(draw_label()) == []


READ_A_PICTURE = """
import numpy
from app.pipeline.ocr import RapidOcrEngine
RapidOcrEngine().read(numpy.zeros((200, 400, 3), dtype="uint8"))
"""


def test_the_reader_reports_nothing_to_its_makers(tmp_path):
    """ONNX Runtime saves an ID in the home folder when it sends reports."""
    subprocess.run(
        [sys.executable, "-c", READ_A_PICTURE],
        cwd=PROJECT_ROOT / "api",
        env={"HOME": str(tmp_path)},  # Without the settings of this computer.
        check=True,
    )

    assert list(tmp_path.rglob("*")) == []
