"""
Fitting a value into a template's text box the way pypdf will draw it.

check() (apps.forms.services.pdf_filler) plans each text and combo box with these
functions, without drawing: whether the box's font can print a letter, and the
largest size, from the box's own down to 6 pt (or, for a single-line box too short to print
at 6 pt, at the box's own size and never smaller, owner R3), at which the value fits. They mirror
the layout of pypdf 6.13.1's TextStreamAppearance (pypdf/generic/_appearance_stream.py):
the same font, glyph widths, padding, line spacing and clip.
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import pypdf
from django.conf import settings

# pypdf internals, pinned with pypdf==6.13.1; test_pdf_filler.py fails if they move.
from pypdf._codecs import adobe_glyphs
from pypdf._font import Font

from apps.forms.services.widgets import TemplateWidget

MIN_SIZE = 6.0  # the smallest print a value shrinks to
STEP = 0.5  # the size steps from a box's own size down to MIN_SIZE
_MULTILINE_AUTO_SIZE = 12.0  # where pypdf's auto size starts a multi-line box
# What every Helvetica digit leaves clear at its right, per point of size (its AFM's 4 and 7).
_DIGIT_RIGHT_BEARING = 0.033


@lru_cache(maxsize=64)
def font_for(template_filename: str, font_name: str) -> Font:
    """The font a /DA names, from the template's /AcroForm /DR, as pypdf builds it."""
    reader = pypdf.PdfReader(Path(settings.PDF_FORMS_DIRECTORY) / template_filename)
    return Font.from_font_resource(reader.root_object["/AcroForm"]["/DR"]["/Font"][font_name])


@lru_cache(maxsize=64)
def reverse_cmap_for(template_filename: str, font_name: str) -> dict[str, str]:
    """
    The font's map from each character to the glyph pypdf measures it by, built once:
    pypdf's Font._get_typographic_maps() builds it again on every call (R51).
    """
    reverse_cmap, _ = font_for(template_filename, font_name)._get_typographic_maps()
    return reverse_cmap


def printable(font: Font, letter: str) -> bool:
    """
    The font's encoding has the letter: pypdf draws it, not "?" or another glyph (R7). pypdf
    reads the glyph /.notdef as "□", which no font draws: a template's /Helv has it at 173,
    which prints a soft hyphen's code, so □ isn't printable.
    """
    return font.can_encode(letter) and letter != adobe_glyphs["/.notdef"]


def _escaped(text: str) -> str:
    """The text pypdf lays out: from_text_annotation escapes \\, ( and ) before measuring."""
    return text.replace("\\", "\\\\").replace("(", r"\(").replace(")", r"\)")


def _width(font: Font, reverse_cmap: dict[str, str], text: str, size: float) -> float:
    """The width in points pypdf gives text at size: each character's glyph, then its width."""
    glyphs = "".join(reverse_cmap.get(character, character) for character in _escaped(text))
    return font.get_text_width(glyphs) * size / 1000


def _leading(font: Font) -> float:
    """pypdf's line spacing per point of size, from the font's bounding box."""
    bbox = font.font_descriptor.bbox
    return (bbox[3] - bbox[1]) / 1000


def wrap(
    font: Font, reverse_cmap: dict[str, str], text: str, size: float, width: float
) -> list[str] | None:
    """
    One paragraph broken at spaces into lines no wider than width at size, each line
    taking as many words as fit. Spaces are kept as typed, except one at each break.
    reverse_cmap is the font's, from reverse_cmap_for().

    Returns None when a word is wider than width.
    """
    lines: list[str] = []
    line: str | None = None
    for word in text.split(" "):
        if _width(font, reverse_cmap, word, size) > width:
            return None
        joined = word if line is None else f"{line} {word}"
        if line is None or _width(font, reverse_cmap, joined, size) <= width:
            line = joined
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def _sizes(start: float) -> list[float]:
    """The start, then each 0.5 pt step below it down to MIN_SIZE: [9.3, 9.0, 8.5, …, 6.0]."""
    sizes = [start]
    size = math.floor(start / STEP) * STEP
    if size == start:
        size -= STEP
    while size >= MIN_SIZE:
        sizes.append(size)
        size -= STEP
    return [size for size in sizes if size >= MIN_SIZE]


def _candidate_sizes(
    widget: TemplateWidget,
    font: Font,
    reverse_cmap: dict[str, str],
    text: str,
    field_width: float,
) -> list[float]:
    """The sizes to try the text at, largest first."""
    own_size = None
    if widget.size:
        start = widget.size
    elif widget.multiline:
        start = _MULTILINE_AUTO_SIZE
    else:  # pypdf's auto size: as large as the box's height and width both allow
        at_one_point = _width(font, reverse_cmap, text, 1)
        field_height = widget.height - 2 * widget.margin
        start = round(min(field_height / _leading(font), field_width / (at_one_point or 1)), 1)
        own_size = round(field_height / _leading(font), 1)
    sizes = _sizes(start)
    if own_size is not None and own_size < MIN_SIZE and not widget.comb:
        sizes = [own_size]  # owner R3 (4i-c): too short for 6 pt, so its own size, never smaller
    return sizes


def _wrapped_at(
    font: Font, reverse_cmap: dict[str, str], paragraphs: list[str], size: float, width: float
) -> list[str] | None:
    """
    A multi-line box's lines at size, without the empty ones at the end. None when a word
    is wider than width.
    """
    wrapped = [wrap(font, reverse_cmap, paragraph, size, width) for paragraph in paragraphs]
    if None in wrapped:
        return None
    lines = [line for paragraph in wrapped for line in paragraph]
    while lines and not lines[-1]:  # empty lines at the end print nothing
        lines.pop()
    return lines


def fit(
    widget: TemplateWidget, template_filename: str, text: str, number_box: bool = False
) -> tuple[str, float] | None:
    """
    The text as the box will draw it and the size to draw it at: the box's own size,
    or the first 0.5 pt step below it at which the text fits, down to 6 pt, or, for a
    single-line box too short to print at 6 pt, at the box's own size and never smaller (R3).
    The box's font is the one its /DA names in the template.

    A group's number box (3c spec §5.4) skips /MaxLen, which only stops typing and nothing
    can type in a baked page. Only after every size has failed, so a number that fits keeps
    its size, it also takes the right bearing a last digit leaves clear, at 6 pt, and only in a
    single-line, fixed-size box (/DA size not 0): an auto-size box has no 6 pt floor to slacken
    (R15).

    A line break starts a new line in a multi-line box and is a space in any other
    box. A multi-line box leaves out empty lines at the end, so they take no room.
    Returns None when the text fits at no size.
    """
    font = font_for(template_filename, widget.font)
    reverse_cmap = reverse_cmap_for(template_filename, widget.font)
    field_width = widget.width - 4 * widget.margin
    paragraphs = text.splitlines()
    text = "\n".join(paragraphs) if widget.multiline else " ".join(paragraphs)
    if (
        widget.max_len is not None
        and not widget.comb
        and not number_box
        and len(text) > widget.max_len
    ):
        return None

    sizes = _candidate_sizes(widget, font, reverse_cmap, text, field_width)

    if widget.comb:
        # Each character has its own cell, so a smaller size can't make room.
        if sizes and (widget.max_len is None or len(_escaped(text)) <= widget.max_len):
            return text, sizes[0]
        return None
    for size in sizes:
        if not widget.multiline:
            if _width(font, reverse_cmap, text, size) <= field_width:
                return text, size
            continue
        lines = _wrapped_at(font, reverse_cmap, paragraphs, size, field_width)
        # Each line takes one line height below line 1, which T3 lowers by 2 × margin so the
        # font's top sits at the clip's top (R35): the last line then stays above its bottom.
        if lines is not None and (
            len(lines) * size * _leading(font) <= widget.height - 2 * widget.margin
        ):
            return "\n".join(lines), size
    if number_box and not widget.multiline and widget.size:
        room = field_width + _DIGIT_RIGHT_BEARING * MIN_SIZE
        if _width(font, reverse_cmap, text, MIN_SIZE) <= room:
            return text, MIN_SIZE
    return None
