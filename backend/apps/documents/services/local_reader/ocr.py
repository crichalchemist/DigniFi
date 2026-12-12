"""Tesseract on page images, as a subprocess with a timeout. Raw text is never logged."""

import io
import shutil
import subprocess
import time

from PIL import Image, ImageOps

_UPSCALE_BELOW = 1600
_MAX_SIDE = 2500


def _prepared(image_bytes: bytes) -> bytes:
    """Grayscale, autocontrast, 2x when small, capped on the long side. Defaults fail the
    spike's bar; this preparation is what passes it."""
    # Upright first: a phone stores a portrait photo landscape with an EXIF orientation,
    # and Tesseract (--psm 6) reads sideways text as nothing.
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes)))
    image = ImageOps.autocontrast(image.convert("L"))
    long_side = max(image.size)
    scale = 2 if long_side < _UPSCALE_BELOW else 1
    if long_side * scale > _MAX_SIDE:
        scale = _MAX_SIDE / long_side
    if scale != 1:
        image = image.resize(
            (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
            Image.LANCZOS,
        )
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def ocr_images(images: list[bytes], budget: float) -> tuple[str, bool]:
    """The text of each page in order, and whether every page was read. On a timeout,
    what was read so far."""
    program = shutil.which("tesseract")
    if program is None:
        return "", False
    end = time.monotonic() + budget
    pages: list[str] = []
    all_read = True
    for index, image in enumerate(images):
        remaining = end - time.monotonic()
        if remaining <= 0:
            return "\n".join(pages), False
        try:
            done = subprocess.run(
                [program, "stdin", "stdout", "--psm", "6", "-l", "eng"],
                input=_prepared(image),
                capture_output=True,
                timeout=remaining / (len(images) - index),
                check=False,
            )
        except subprocess.TimeoutExpired:
            return "\n".join(pages), False
        if done.returncode == 0:
            pages.append(done.stdout.decode("utf-8", errors="replace"))
        else:
            all_read = False  # this page is skipped; the next may still read
    return "\n".join(pages), all_read
