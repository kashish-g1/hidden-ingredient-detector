"""Checks an uploaded photo and gets it ready for reading."""

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 50_000_000
MIN_SIDE = 100
MAX_SIDE = 2000
MAX_SIDE_RATIO = 8

TOO_LARGE = "This photo is larger than 5 MB. Please use a smaller one."
TOO_MANY_PIXELS = "This photo has too many pixels. Please use a smaller one."


class PhotoError(ValueError):
    """The photo can't be used. The message is written for the user."""


def check_dimensions(width: int, height: int) -> None:
    """Reject photos that can't be read, or that would need too much memory."""
    short, long = sorted((width, height))
    if width * height > MAX_PIXELS:
        raise PhotoError(TOO_MANY_PIXELS)
    if short < MIN_SIDE:
        raise PhotoError("This photo is too small to read. Please use a larger one.")
    if long > MAX_SIDE_RATIO * short:
        raise PhotoError("This photo is too long and thin. Please crop it differently.")


def prepare_photo(data: bytes) -> np.ndarray:
    """Turn an uploaded file into an upright RGB image of a sensible size."""
    if len(data) > MAX_BYTES:
        raise PhotoError(TOO_LARGE)
    try:
        with Image.open(io.BytesIO(data), formats=ALLOWED_FORMATS) as photo:
            check_dimensions(*photo.size)
            image = photo.convert("RGB")
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        return np.array(ImageOps.exif_transpose(image))
    except PhotoError:
        raise
    except UnidentifiedImageError as error:
        raise PhotoError("Please upload a JPEG, PNG or WebP photo.") from error
    except Image.DecompressionBombError as error:
        raise PhotoError(TOO_MANY_PIXELS) from error
    except Exception as error:  # Damaged files raise many different errors.
        raise PhotoError("This photo is damaged. Please try another one.") from error