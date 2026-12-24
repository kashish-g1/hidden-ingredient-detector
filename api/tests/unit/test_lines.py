import numpy as np
import pytest

from app.pipeline.lines import cut_out, find_lines, find_tilt, zoom_in

SAME_SIZE = (1, 1)


def draw_band(*middles: np.ndarray, sure: float = 1) -> np.ndarray:
    """Draw bands that are 11 pixels thick, as the detector marks text."""
    down = np.arange(200)[:, None]
    return sure * np.any([abs(down - middle) <= 5 for middle in middles], axis=0)


def arc(depth: float) -> np.ndarray:
    """The middle of a line on a round packet: lower in the middle."""
    return 80 + depth * np.sin(np.linspace(0, np.pi, 600))


def make_photo(band: np.ndarray) -> np.ndarray:
    """A black band on a white photo."""
    return np.repeat(np.uint8(255 * (1 - band))[:, :, None], 3, axis=2)


def test_a_line_runs_from_left_to_right_through_the_middle():
    [line] = find_lines(draw_band(np.full(600, 80)), SAME_SIZE)

    assert line.path[:, 1] == pytest.approx(80)
    assert line.path[0, 0] < 0 and line.path[-1, 0] > 599  # With a margin.
    assert 20 < line.height < 40


@pytest.mark.parametrize("depth", [0, 30, 60])
def test_a_bent_line_is_pulled_straight(depth):
    band = draw_band(arc(depth))

    [line] = find_lines(band, SAME_SIZE)
    strip = cut_out(make_photo(band), line)[:, :, 0]

    inner = strip[:, 40:-40]
    assert inner[len(strip) // 2].max() < 50  # Black, all the way through.
    assert inner[[2, -3]].min() > 200  # And white above and below it.


def test_lines_close_to_each_other_stay_apart():
    band = draw_band(arc(30), arc(30) + 20)

    assert len(find_lines(band, SAME_SIZE)) == 2


def test_places_are_given_in_pixels_of_the_photo():
    [small] = find_lines(draw_band(np.full(600, 80)), SAME_SIZE)
    [large] = find_lines(draw_band(np.full(600, 80)), (2, 2))

    assert large.height == pytest.approx(2 * small.height, rel=0.1)
    assert large.path[:, 1] == pytest.approx(160)


def test_text_that_runs_up_or_down_is_found_too():
    [line] = find_lines(draw_band(np.full(600, 80)).T, SAME_SIZE)

    assert line.path[:, 0] == pytest.approx(80)


def test_a_short_word_runs_like_the_other_text():
    band = draw_band(np.linspace(40, 100, 600))
    band[150:163, 300:310] = 1  # A single letter is taller than it is wide.

    lines = find_lines(band, SAME_SIZE)

    [start, end] = min(lines, key=lambda line: len(line.path)).path[[0, -1]]
    assert (end - start)[1] / (end - start)[0] == pytest.approx(0.1, abs=0.02)


def test_things_that_only_look_a_bit_like_text_are_ignored():
    assert find_lines(draw_band(arc(0), sure=0.4), SAME_SIZE) == []


def test_an_empty_map_has_no_lines():
    assert find_lines(np.zeros((200, 600)), SAME_SIZE) == []


def draw_tilted_band(degrees: float) -> np.ndarray:
    """A band in the middle of a large and empty map."""
    down, across = np.mgrid[-400:400, -500:500]
    angle = np.radians(degrees)
    along = across * np.cos(angle) + down * np.sin(angle)
    below = down * np.cos(angle) - across * np.sin(angle)
    return ((abs(along) <= 150) & (abs(below) <= 5)).astype(float)


@pytest.mark.parametrize("degrees", [0, 7, -20, 88])
def test_a_photo_is_turned_upright_and_cut_to_the_text(degrees):
    band = draw_tilted_band(degrees)
    lines = find_lines(band, SAME_SIZE)
    assert find_tilt(lines) == pytest.approx(degrees, abs=1)

    closer = zoom_in(make_photo(band), lines)

    height, width = closer.shape[:2]
    assert width == pytest.approx(300, abs=150)
    assert height == pytest.approx(11, abs=150)
    assert closer[height // 2, width // 2 - 140 : width // 2 + 140].max() < 50


def test_zooming_in_never_goes_outside_an_upright_photo():
    band = draw_band(np.full(600, 80))

    closer = zoom_in(make_photo(band), find_lines(band, SAME_SIZE))

    assert closer.shape[1] == 600
