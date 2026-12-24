"""Finds the lines of text in a photo, and cuts each one out straight.

Packets are round or soft, so their lines of text are bent. The text reader
expects straight ones. So we follow every line along its curve, and pull it
straight before it is read.
"""

from typing import NamedTuple

import cv2
import numpy as np
from numpy.polynomial import Polynomial

IS_TEXT = 0.3  # How sure the detector must be about one pixel,
IS_LINE = 0.5  # and about all the pixels of a line together.
MIN_THICKNESS = 3
MIN_ELONGATION = 2  # A shorter word doesn't show in which direction it runs.
MARGIN = 1.6  # The detector only marks the core of the letters.
MAX_DEGREE = 3  # A curve like this can bend twice, like an S.
LENGTH_PER_DEGREE = 10  # Compared with the thickness: short words aren't bent.
STRIP_HEIGHT = 48  # The text reader makes every line this high.
ZOOM_MARGIN = 2  # Compared with the height of the largest line.


class TextLine(NamedTuple):
    """Where a line of text is in the photo, in pixels."""

    path: np.ndarray  # Points through its middle, from the start to the end.
    height: float


def find_lines(certainty: np.ndarray, scale: tuple[float, float]) -> list[TextLine]:
    """Find every line in a map that says how likely each pixel is text.

    The map can be smaller than the photo. The scale says how many pixels of the
    photo are in one pixel of the map, across and down.
    """
    mask = (certainty > IS_TEXT).astype(np.uint8)
    count, numbers, boxes, _ = cv2.connectedComponentsWithStats(mask)
    spots = []
    for number in range(1, count):  # Number 0 is the background.
        left, top, width, height, _ = boxes[number]
        if min(width, height) < MIN_THICKNESS:
            continue
        window = np.s_[top : top + height, left : left + width]
        rows, columns = np.nonzero(numbers[window] == number)
        if certainty[window][rows, columns].mean() >= IS_LINE:
            spots.append(np.column_stack([columns + left, rows + top]) * scale)

    axes = [find_axis(spot) for spot in spots]
    common = find_common_direction(axes, sizes=[len(spot) for spot in spots])
    return [
        draw_line(
            spot,
            direction=common if axis is None else point_along(axis, common),
            area=len(spot) * scale[0] * scale[1],
        )
        for spot, axis in zip(spots, axes, strict=True)
    ]


def find_axis(spot: np.ndarray) -> np.ndarray | None:
    """Return the direction in which a spot is longest, if that is clear."""
    spreads, axes = np.linalg.eigh(np.cov(spot.T))  # The longest one comes last.
    if spreads[1] < spreads[0] * MIN_ELONGATION**2:
        return None
    return axes[:, 1]


def find_common_direction(
    axes: list[np.ndarray | None], sizes: list[int]
) -> np.ndarray:
    """Return the direction of most text: to the right, or straight up or down."""
    # With twice the angle, both directions of an axis become the same one.
    total = sum(
        size * complex(*axis) ** 2
        for axis, size in zip(axes, sizes, strict=True)
        if axis is not None
    )
    angle = np.angle(total) / 2
    return np.array([np.cos(angle), np.sin(angle)])


def point_along(axis: np.ndarray, direction: np.ndarray) -> np.ndarray:
    return -axis if axis @ direction < 0 else axis


def turn_right(vectors: np.ndarray) -> np.ndarray:
    """Turn by 90 degrees. In a photo y grows downwards, so right becomes down."""
    return np.stack([-vectors[..., 1], vectors[..., 0]], axis=-1)


def draw_line(spot: np.ndarray, direction: np.ndarray, area: float) -> TextLine:
    """Draw a curve through the middle of a spot."""
    center = spot.mean(axis=0)
    along = (spot - center) @ direction
    below = (spot - center) @ turn_right(direction)
    length = np.ptp(along) + 1
    thickness = area / length
    margin = MARGIN * area / (2 * (length + thickness))
    height = thickness + 2 * margin

    degree = min(MAX_DEGREE, int(length / thickness / LENGTH_PER_DEGREE))
    curve = Polynomial.fit(along, below, degree)
    steps = np.arange(along.min() - margin, along.max() + margin, height / STRIP_HEIGHT)
    path = (
        center
        + np.outer(steps, direction)
        + np.outer(curve(steps), turn_right(direction))
    )
    return TextLine(path, height)


def find_tilt(lines: list[TextLine]) -> float:
    """Return how far most text is turned to the right, from -90 to 90 degrees."""
    ways = [line.path[-1] - line.path[0] for line in lines]
    lengths = [np.linalg.norm(way) for way in ways]
    axes = [way / length for way, length in zip(ways, lengths, strict=True)]
    direction = find_common_direction(axes, sizes=lengths)
    return float(np.degrees(np.arctan2(direction[1], direction[0])))


def zoom_in(photo: np.ndarray, lines: list[TextLine]) -> np.ndarray:
    """Return only the part of a photo with text, turned upright."""
    height, width = photo.shape[:2]
    turn = cv2.getRotationMatrix2D((0, 0), find_tilt(lines), scale=1)
    rotation = turn[:, :2].T
    corners = np.array([(0, 0), (width, 0), (0, height), (width, height)]) @ rotation
    points = np.concatenate([line.path for line in lines]) @ rotation
    margin = ZOOM_MARGIN * max(line.height for line in lines)
    start = np.maximum(points.min(axis=0) - margin, corners.min(axis=0))
    end = np.minimum(points.max(axis=0) + margin, corners.max(axis=0))
    turn[:, 2] = -start
    return cv2.warpAffine(
        photo,
        turn,
        np.ceil(end - start).astype(int).tolist(),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def cut_out(photo: np.ndarray, line: TextLine) -> np.ndarray:
    """Return a picture of only this line, pulled straight."""
    forward = np.gradient(line.path, axis=0)
    down = turn_right(forward / np.linalg.norm(forward, axis=1, keepdims=True))
    depths = (np.arange(STRIP_HEIGHT) + 0.5) / STRIP_HEIGHT - 0.5
    points = line.path + depths[:, None, None] * line.height * down
    return cv2.remap(
        photo,
        points.astype(np.float32),
        None,
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
