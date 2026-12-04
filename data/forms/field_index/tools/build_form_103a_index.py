"""
Writes the field index of the court's Form 103A, Application for Individuals to Pay the Filing Fee
in Installments (12/15) (forms step 4h). Run it from the repo root:

    python -I data/forms/field_index/tools/build_form_103a_index.py index
    python -I data/forms/field_index/tools/build_form_103a_index.py render <dir>

The template is `form_b103a.pdf`, committed with the other court templates on 2026-06-05; its
sha256 is TEMPLATE_SHA256 and its page 1 reads "Official Form 103A ... 12/15". The court's page for
B 103A, read on 2026-11-30, says "Effective on December 1, 2015" and links SOURCE_URL; the
committed bytes were not compared with a fresh download. It has 51 widgets on 2 pages, and every
one has a tooltip.

`render` writes one PNG per page with every widget outlined and tagged as `index` tags it, and one
crop per widget (`p<page>-T<n>.png`): a band the page's width around the widget, so the words that
name it are in the image. The PNGs are scratch and never committed. `index` reads one row per
widget off the committed PDF and takes each row's line, label, column, kind and option text from
ROWS, a hand table keyed by page and rectangle (top-left points, rounded to 1 pt) as PyMuPDF
reports it, never the raw PDF /Rect or the widget order. Several widgets share a full name (the
four chapter boxes on each page, and the two `Application.Fee.Amt.1st.When` boxes on each page),
so a rectangle is the only thing that names a kid. Every widget was read by eye on its crop, so
each row's `basis` is "adjudicated" (no vision run), and the four push buttons are `form_control`
rows.

Page 2 is the court's order. It repeats page 1's names, states and tooltips: its two "[ ]" boxes
are `Application.Fee.Amt.1st.When` (`WithPetition`, `OtherDate`), tooltip "When are you sending
1st installment?", yet they are the judge's choice between the terms the filer proposed and terms
the court sets. So every page 2 row below the caption (tags T1-T8: the names, the court, the case
number and the four chapter boxes) that isn't a push button is labelled "Court's order: ...", and
the tool exits on one that isn't. It also exits on a widget with no row, a row with no widget, two
rows with one label, or a widget type outside TYPES, and `test_form_103a_template.py` fails on any
difference between the committed index and what this tool reads. Never hand-edit the index: change
this tool and run it again.

Like `build_form_108_index.py`, it reads only the repo and copies its helpers rather than
importing them: the tools folder isn't a package.
"""

import json
import re
import sys
from pathlib import Path

import fitz
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[4]
PDFS = ROOT / "data" / "forms" / "pdfs"
INDEX_DIR = ROOT / "data" / "forms" / "field_index"

TEMPLATE = "form_b103a.pdf"
SOURCE_URL = "https://www.uscourts.gov/sites/default/files/form_b103a.pdf"
TEMPLATE_SHA256 = "0f25f8fc11c6b562c551c3efdf326672f9dc3c8f9c4ec5cb51ba38651ea6ba5b"

# The index's widget types, shared with the court's other hand-adjudicated forms: each type's
# `basis`. A push button is a `form_control` row.
TYPES = {
    "Text": "adjudicated",
    "ComboBox": "adjudicated",
    "CheckBox": "adjudicated",
    "RadioButton": "adjudicated",
    "Signature": "adjudicated",
    "Button": "form_control",
}

# Page 2's caption is its first eight widgets in reading order; every later widget but a push
# button belongs to the court's order.
CAPTION_ROWS = 8
COURTS_ORDER = "Court's order: "

# Each page's caption boxes: Debtor 1's name, Debtor 2's name, the court and the case number.
CAPTION = (
    ("Debtor 1's name", "text"),
    ("Debtor 2's name", "text"),
    ("the court (district)", "choice"),
    ("case number", "text"),
)
CAPTION_BOXES = {
    1: ((89, 64, 346, 78), (89, 84, 346, 98), (166, 109, 328, 126), (90, 128, 261, 143)),
    2: ((91, 81, 348, 96), (91, 102, 348, 116), (170, 129, 332, 143), (92, 145, 263, 159)),
}

CHAPTERS = ("7", "11", "12", "13")

# Each chapter box, top to bottom, as PyMuPDF reports it. Page 2's boxes overlap their
# neighbours by 4 to 5 pt.
CHAPTER_BOXES = {
    1: ((238, 302, 252, 316), (238, 317, 252, 332), (238, 332, 252, 346), (238, 348, 252, 362)),
    2: ((267, 170, 281, 184), (267, 179, 281, 193), (267, 189, 281, 203), (267, 198, 281, 212)),
}

# Line 2's payments 1 to 4 (amount, date), and the order's payments 1 to 4 on page 2.
PAYMENTS = {
    1: (
        ((245, 408, 315, 426), (444, 409, 518, 426)),
        ((245, 445, 315, 462), (444, 445, 518, 462)),
        ((245, 468, 314, 485), (444, 468, 518, 485)),
        ((244, 491, 314, 510), (444, 492, 518, 510)),
    ),
    2: (
        ((120, 409, 189, 427), (209, 409, 283, 427)),
        ((120, 436, 189, 454), (209, 436, 283, 454)),
        ((119, 465, 189, 483), (209, 465, 283, 483)),
        ((118, 491, 188, 509), (209, 491, 283, 509)),
    ),
}


def _build_rows():
    """ROWS, (page, rect) -> (line, label, column, kind, option_text), from the tables above."""
    rows = {}
    for page, boxes in CAPTION_BOXES.items():
        for (words, kind), box in zip(CAPTION, boxes, strict=True):
            rows[(page, box)] = ("", f"Caption: {words} (page {page})", "", kind, "")
    rows[(1, (502, 152, 513, 163))] = (
        "",
        "Caption: amended filing",
        "",
        "checkbox",
        "Check if this is an amended filing",
    )
    for chapter, box in zip(CHAPTERS, CHAPTER_BOXES[1], strict=True):
        rows[(1, box)] = (
            "1",
            f"Part 1, line 1: chapter, Chapter {chapter}",
            "",
            "checkbox",
            f"Chapter {chapter}",
        )
    for chapter, box in zip(CHAPTERS, CHAPTER_BOXES[2], strict=True):
        rows[(2, box)] = (
            "",
            f"Caption: chapter filing under, Chapter {chapter} (page 2)",
            "",
            "checkbox",
            f"Chapter {chapter}",
        )

    # Page 1, line 2: what the filer proposes. Payment 1's "when" is one of two boxes.
    rows[(1, (332, 404, 346, 418))] = (
        "2",
        "Part 1, line 2: payment 1, when: with the filing of the petition",
        "",
        "checkbox",
        "With the filing of the petition",
    )
    rows[(1, (332, 425, 346, 439))] = (
        "2",
        "Part 1, line 2: payment 1, when: on or before a date",
        "",
        "checkbox",
        "On or before this date",
    )
    for n, (amount, date) in enumerate(PAYMENTS[1], start=1):
        rows[(1, amount)] = ("2", f"Part 1, line 2: payment {n}, amount", "", "text", "")
        rows[(1, date)] = ("2", f"Part 1, line 2: payment {n}, date", "", "text", "")
    rows[(1, (243, 523, 315, 541))] = ("2", "Part 1, line 2: total", "", "text", "")
    rows[(1, (49, 691, 200, 709))] = ("", "Part 2: Debtor 1's signature", "", "signature", "")
    rows[(1, (217, 691, 367, 709))] = ("", "Part 2: Debtor 2's signature", "", "signature", "")
    rows[(1, (401, 691, 575, 709))] = (
        "",
        "Part 2: the attorney's name and signature",
        "",
        "signature",
        "",
    )
    rows[(1, (75, 722, 150, 740))] = ("", "Part 2: Debtor 1's signing date", "", "text", "")
    rows[(1, (243, 722, 317, 740))] = ("", "Part 2: Debtor 2's signing date", "", "text", "")
    rows[(1, (426, 722, 501, 740))] = ("", "Part 2: the attorney's signing date", "", "text", "")

    # Page 2: the court's order.
    rows[(2, (37, 317, 51, 331))] = (
        "",
        COURTS_ORDER + "the debtor(s) may pay on the terms proposed",
        "",
        "checkbox",
        "The debtor(s) may pay the filing fee in installments on the terms proposed in the "
        "application.",
    )
    rows[(2, (37, 341, 51, 355))] = (
        "",
        COURTS_ORDER + "the debtor(s) must pay on the following terms",
        "",
        "checkbox",
        "The debtor(s) must pay the filing fee according to the following terms:",
    )
    for n, (amount, date) in enumerate(PAYMENTS[2], start=1):
        rows[(2, amount)] = ("", COURTS_ORDER + f"payment {n}, amount", "", "text", "")
        rows[(2, date)] = ("", COURTS_ORDER + f"payment {n}, date", "", "text", "")
    rows[(2, (117, 523, 190, 541))] = ("", COURTS_ORDER + "total", "", "text", "")
    rows[(2, (113, 666, 188, 685))] = (
        "",
        COURTS_ORDER + "the judge's signing date",
        "",
        "text",
        "",
    )
    rows[(2, (274, 667, 490, 685))] = (
        "",
        COURTS_ORDER + "the judge's signature",
        "",
        "signature",
        "",
    )
    rows[(2, (31, 765, 133, 781))] = ("", "Print", "", "other", "")
    rows[(2, (143, 765, 244, 781))] = ("", "Save As...", "", "other", "")
    rows[(2, (252, 765, 354, 781))] = ("", "Add Attachment", "", "other", "")
    rows[(2, (479, 765, 581, 781))] = ("", "Reset", "", "other", "")
    return rows


ROWS = _build_rows()


def _key(page, rect):
    return (page, tuple(round(v) for v in rect))


def _in_reading_order(page):
    """The page's widgets in reading order, the order their tags T1, T2, ... count."""
    return sorted(page.widgets(), key=lambda w: (round(w.rect.y0 / 4), w.rect.x0))


def index_rows(template):
    """One index row per widget of the template, tagged in reading order on each page."""
    reader = PdfReader(template)
    tooltips = {}
    for number, page in enumerate(reader.pages, start=1):
        for annot in page.get("/Annots") or []:
            node = annot.get_object()
            while "/TU" not in node and "/Parent" in node:
                node = node["/Parent"].get_object()
            tooltips[(number, annot.idnum)] = str(node.get("/TU", ""))

    rows, seen = [], set()
    with fitz.open(template) as doc:
        for number, page in enumerate(doc, start=1):
            for i, w in enumerate(_in_reading_order(page), start=1):
                kind_of_widget = w.field_type_string
                if kind_of_widget not in TYPES:
                    raise SystemExit(f"unexpected {kind_of_widget} box {w.field_name!r}")
                key = _key(number, w.rect)
                if key not in ROWS:
                    raise SystemExit(f"no row for the widget {w.field_name!r} at {key}")
                seen.add(key)
                line, label, column, kind, option = ROWS[key]
                boxed = kind_of_widget in ("CheckBox", "RadioButton")
                rows.append(
                    {
                        "full_name": w.field_name,
                        "page": number,
                        "tag": f"T{i}",
                        "rect": [round(v, 1) for v in w.rect],
                        "type": kind_of_widget,
                        "on_state": w.on_state() if boxed else None,
                        "tooltip": tooltips.get((number, w.xref), "").strip(),
                        "line": line,
                        "label": label,
                        "column": column,
                        "kind": kind,
                        "option_text": option,
                        "basis": TYPES[kind_of_widget],
                    }
                )
    unused = sorted(set(ROWS) - seen)
    if unused:
        raise SystemExit(f"rows with no widget: {unused}")
    labels = [row["label"] for row in rows]
    repeated = sorted({label for label in labels if labels.count(label) > 1})
    if repeated:
        raise SystemExit(f"labels on more than one row: {repeated}")
    # Page 2 repeats page 1's names and tooltips, so a label read from either would let a binding
    # tick the judge's choice or fill the court's terms for the filer. Below the caption, every
    # page 2 row but a push button must name the court's order.
    for row in rows:
        below_caption = int(row["tag"][1:]) > CAPTION_ROWS
        if row["page"] == 2 and below_caption and row["type"] != "Button":
            if not row["label"].startswith(COURTS_ORDER):
                raise SystemExit(f"page 2's {row['tag']} is the court's order: {row['label']!r}")
    return rows


def render_tagged(template, out_dir):
    """
    One PNG per page, every widget outlined in red and tagged as `index_rows` tags it, and one
    crop per widget, `p<page>-T<n>.png`: the page's width, 25 pt above and below the widget.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with fitz.open(template) as doc:
        for number, page in enumerate(doc, start=1):
            tagged = [(f"T{i}", w.rect) for i, w in enumerate(_in_reading_order(page), start=1)]
            for tag, rect in tagged:
                page.draw_rect(rect, color=(1, 0, 0), width=0.6)
                page.insert_text((rect.x0 + 0.5, rect.y0 + 5), tag, fontsize=5, color=(0, 0, 1))
            path = out_dir / f"page-{number}.png"
            page.get_pixmap(dpi=144).save(path)
            written.append(path)
            for tag, rect in tagged:
                band = fitz.Rect(page.rect.x0, rect.y0 - 25, page.rect.x1, rect.y1 + 25)
                path = out_dir / f"p{number}-{tag}.png"
                page.get_pixmap(dpi=144, clip=band & page.rect).save(path)
                written.append(path)
    return written


_SCALAR_ARRAY = re.compile(
    r'^( *(?:"[^"\n]*": )?)\[\n((?: *(?:"(?:[^"\\\n]|\\.)*"|-?\d+(?:\.\d+)?),?\n)+) *\](,?)$',
    re.M,
)


def _on_one_line(match):
    items = [item.strip().rstrip(",") for item in match[2].splitlines()]
    line = f"{match[1]}[{', '.join(items)}]{match[3]}"
    return line if len(line) <= 80 else match[0]


def dumps(data):
    """json.dumps as prettier writes it: a short list of scalars on one line."""
    return _SCALAR_ARRAY.sub(_on_one_line, json.dumps(data, indent=2, ensure_ascii=False)) + "\n"


def main(argv):
    usage = "usage: build_form_103a_index.py index | render <dir>"
    if argv == ["index"]:
        rows = index_rows(PDFS / TEMPLATE)
        path = INDEX_DIR / f"{Path(TEMPLATE).stem}.index.json"
        path.write_text(dumps(rows))
        print(f"wrote {path}: {len(rows)} rows")
    elif argv[:1] == ["render"] and len(argv) == 2:
        for path in render_tagged(PDFS / TEMPLATE, argv[1]):
            print(f"wrote {path}")
    else:
        raise SystemExit(usage)


if __name__ == "__main__":
    main(sys.argv[1:])
