import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError


ALLOWED_FORMATS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp"
}

MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000


def save_image(file, category):
    if file is None or not file.filename:
        raise ValueError("Image is required.")

    if category not in (
        "profiles",
        "trails",
        "comments",
        "crossings"
    ):
        raise ValueError("Invalid image category.")

    file.stream.seek(0, 2)
    size = file.stream.tell()
    file.stream.seek(0)

    if size == 0 or size > MAX_IMAGE_SIZE:
        raise ValueError("Image must be smaller than 5 MB.")

    try:
        with Image.open(file.stream) as image:
            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                raise ValueError("Unsupported image format.")

            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError("Image dimensions are too large.")

            image.verify()

        file.stream.seek(0)

        directory = (
            Path(current_app.root_path)
            / "uploads"
            / category
        )

        directory.mkdir(parents=True, exist_ok=True)

        extension = ALLOWED_FORMATS[image_format]
        filename = f"{uuid.uuid4().hex}.{extension}"

        destination = directory / filename

        with Image.open(file.stream) as image:
            image.load()

            if image_format == "JPEG":
                image = image.convert("RGB")
            else:
                image = image.convert("RGBA")

            image.save(destination, format=image_format)

        return f"{category}/{filename}"

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ):
        raise ValueError("Invalid image file.")