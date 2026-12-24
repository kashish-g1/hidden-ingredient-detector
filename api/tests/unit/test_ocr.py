import subprocess
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from app.config import PROJECT_ROOT
from app.pipeline.layout import LIST_GAP, arrange
from app.pipeline.ocr import RapidOcrEngine


@pytest.fixture(scope="module")
def engine():
    return RapidOcrEngine()


TEXTS = [
    "Ingredients: wheat flour, sugar,",
    "liquid glucose, palm oil, cocoa solids,",
    "milk solids, salt",
]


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


def test_each_line_has_a_confidence_and_a_place(engine):
    [line] = engine.read(draw_label("invert sugar syrup"))

    assert 0.5 < line.confidence <= 1
    assert line.height == pytest.approx(50, abs=20)
    assert line.path[0] == pytest.approx((40, 65), abs=20)
    assert line.path[-1] == pytest.approx((380, 65), abs=60)


def wrap_around_can(label: np.ndarray) -> np.ndarray:
    """Bend a label: its middle comes lower than its left and right end."""
    width = label.shape[1]
    shifts = 100 * np.sin(np.linspace(0, np.pi, width))
    taller = np.pad(label, ((0, 120), (0, 0), (0, 0)), constant_values=255)
    columns = [np.roll(taller[:, x], int(shifts[x]), axis=0) for x in range(width)]
    return np.stack(columns, axis=1)


def test_bent_lines_are_read_like_straight_ones(engine):
    lines = engine.read(wrap_around_can(draw_label(*TEXTS)))

    assert [line.text for line in lines] == TEXTS


@pytest.mark.parametrize("quarter_turns", [1, 2, 3])
def test_a_photo_can_be_sideways_or_upside_down(engine, quarter_turns):
    photo = np.rot90(draw_label(*TEXTS), quarter_turns)

    [block] = arrange(engine.read(photo), LIST_GAP)

    assert [row.text for row in block] == TEXTS


def test_a_tilted_label_is_read_upright_and_from_closer(engine):
    label = Image.fromarray(draw_label(*TEXTS))
    tilted = np.array(label.rotate(15, expand=True, fillcolor="white"))
    photo = np.pad(tilted, ((500, 500), (500, 500), (0, 0)), constant_values=255)

    lines = engine.read(photo)

    assert [line.text for line in lines] == TEXTS
    for line in lines:
        (start_x, start_y), (_, end_y) = line.path[0], line.path[-1]
        assert start_x < 200  # In the photo itself, the text starts after 500.
        assert end_y == pytest.approx(start_y, abs=10)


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
