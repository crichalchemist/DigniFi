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
    image = ImageOps.autocontrast(Image.open(io.BytesIO(image_bytes)).convert("L"))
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


def ocr_images(images: list[bytes], budget: float) -> str:
    """The text of each page in order. On a timeout, what was read so far."""
    program = shutil.which("tesseract")
    if program is None:
        return ""
    end = time.monotonic() + budget
    pages: list[str] = []
    for index, image in enumerate(images):
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        try:
            done = subprocess.run(
                [program, "stdin", "stdout", "--psm", "6", "-l", "eng"],
                input=_prepared(image),
                capture_output=True,
                timeout=remaining / (len(images) - index),
                check=False,
            )
        except subprocess.TimeoutExpired:
            break
        if done.returncode == 0:
            pages.append(done.stdout.decode("utf-8", errors="replace"))
    return "\n".join(pages)
