import io

import pytest
from PIL import Image

from app.pipeline import photo
from app.pipeline.photo import PhotoError, prepare_photo

ORIENTATION = 0x0112  # The EXIF tag that says how the camera was held.


def make_photo(width=400, height=300, file_format="JPEG", **options) -> bytes:
    """Make a photo that is red in its top left corner and white elsewhere."""
    image = Image.new("RGB", (width, height), "white")
    image.paste("red", (0, 0, width // 4, height // 4))
    file = io.BytesIO()
    image.save(file, file_format, **options)
    return file.getvalue()


def is_red(pixel) -> bool:
    red, green, blue = pixel
    return red > 200 and green < 60 and blue < 60


@pytest.mark.parametrize("file_format", ["JPEG", "PNG", "WEBP"])
def test_allowed_formats_become_rgb_images(file_format):
    image = prepare_photo(make_photo(file_format=file_format))

    assert image.shape == (300, 400, 3)
    assert is_red(image[10, 10])


def test_sideways_photo_is_turned_upright():
    exif = Image.Exif()
    exif[ORIENTATION] = 6  # Turn 90 degrees clockwise to see it upright.

    image = prepare_photo(make_photo(exif=exif))

    assert image.shape == (400, 300, 3)
    assert is_red(image[10, -10])


def test_large_photo_is_shrunk_and_keeps_its_shape():
    image = prepare_photo(make_photo(4000, 3000))

    assert image.shape == (1500, 2000, 3)


@pytest.mark.parametrize("data", [b"", b"not a photo", make_photo(file_format="GIF")])
def test_other_files_are_rejected(data):
    with pytest.raises(PhotoError, match="JPEG, PNG or WebP"):
        prepare_photo(data)


def test_damaged_photo_is_rejected():
    data = make_photo()

    with pytest.raises(PhotoError, match="damaged"):
        prepare_photo(data[: len(data) // 2])


def test_file_over_the_size_limit_is_rejected():
    with pytest.raises(PhotoError, match="5 MB"):
        prepare_photo(b"x" * (photo.MAX_BYTES + 1))


@pytest.mark.parametrize(
    ("width", "height", "message"),
    [
        (8000, 7000, "too many pixels"),
        (99, 300, "too small"),
        (100, 900, "long and thin"),
        (900, 100, "long and thin"),
    ],
)
def test_unusable_dimensions_are_rejected(width, height, message):
    with pytest.raises(PhotoError, match=message):
        photo.check_dimensions(width, height)