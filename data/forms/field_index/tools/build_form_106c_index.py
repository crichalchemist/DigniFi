"""
Writes the field index of the court's Schedule C: The Property You Claim as Exempt (Official Form
106C, 12/26) (forms step 4i-c). Run it from the repo root:

    python -I data/forms/field_index/tools/build_form_106c_index.py index
    python -I data/forms/field_index/tools/build_form_106c_index.py render <dir>

The template is `form-106c-final.pdf`, 278,814 bytes, downloaded on 2026-12-04 from SOURCE_URL; its
sha256 is TEMPLATE_SHA256 and its page 1 reads "Schedule C: The Property You Claim as Exempt 12/26".
The court's server answered a HEAD request with `Last-Modified: Tue, 03 Nov 2026 15:46:59 GMT` and
`ETag "4411e-65f612c4af345"` (0x4411e is 278,814). It has 145 widgets on 2 pages: 112 text boxes,
31 check boxes and 2 radio kids. The edition it replaces is the court's 04/25 one; this tool never
reads it.

`render` writes one PNG per page with every widget outlined and tagged as `index` tags it, one crop
per widget (`p<page>-T<n>.png`: a band the page's width around the widget, so the words that name
it are in the image) and contact sheets (`p<page>-sheet-<k>.png`, 12 crops a sheet in tag order,
each captioned with its tag and label). The PNGs are scratch and never committed. `index` reads one
row per widget off the committed PDF and takes each row's line, label, column, kind and option text
from ROWS, a hand table keyed by page and rectangle (top-left points, each value rounded to 1 pt)
as PyMuPDF reports it, never the widget order or the field names, because the names mislead:

- The names reuse the 04/25 edition's spellings with other meanings: `description_3` is page 2's
  first row, `undefined_7` is line 2.1's total.
- The four law lines of a claim row are named in no order (row 4's first law line is `limit 2`,
  its second `undefined_15`), so only the rectangles say which is line 1 and which is line 4.
- Line 3-1 is a radio group (`undefined_8`) whose two kids are `/No_2` and `/Yes`; its tag order
  is the reading order, with No above Yes.
- Page 2's name box is `Debtor 1_2`, on that one page.
- Every text widget carries its own `/DR` with no `/Encoding`.

Every row was judged on tagged page renders and per-widget crop bands, with its rectangle, name and
type checked against the PDF, so each row's `basis` is "adjudicated" (no vision run).
A tooltip (`/TU`) goes only into `tooltip`, never into a label: the court's tooltips are, for
example, "undefined", "[1]" and "[2]". The tool exits on a template whose sha256 isn't
TEMPLATE_SHA256, a widget type outside TYPES, a widget with no row, a row with no widget, or a
label on more than one row, and `test_form_106c_template.py` fails on any difference between the
committed index and what this tool reads. Never hand-edit the index: change this tool and run it
again.

Like `build_form_103a_index.py`, it reads only the repo and copies its helpers rather than
importing them: the tools folder isn't a package.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

import fitz
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[4]
PDFS = ROOT / "data" / "forms" / "pdfs"
INDEX_DIR = ROOT / "data" / "forms" / "field_index"

TEMPLATE = "form-106c-final.pdf"
SOURCE_URL = "https://www.uscourts.gov/sites/default/files/document/form-106c-final.pdf"
TEMPLATE_SHA256 = "e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42"

# The index's widget types: each type's `basis`. This form has no push button.
TYPES = {
    "Text": "adjudicated",
    "CheckBox": "adjudicated",
    "RadioButton": "adjudicated",
}

# A claim row's ten boxes, in the form's order: the cell's key, its words, its kind, and the words
# beside a tick. The label of each is "Row {n}: {words}".
CELLS = (
    ("description", "Brief description of the property", "text", ""),
    ("line", "Line from Schedule A/B", "text", ""),
    ("value", "Current value of the portion you own", "amount", ""),
    ("dollars", "Amount of the exemption you claim, $", "checkbox", "$"),
    (
        "fair_market_value",
        "Amount of the exemption you claim, 100% of fair market value",
        "checkbox",
        "100% of fair market value, up to any applicable statutory limit",
    ),
    ("amount", "Amount of the exemption you claim, specific dollar amount", "amount", ""),
    ("law_1", "Specific laws that allow exemption, line 1", "text", ""),
    ("law_2", "Specific laws that allow exemption, line 2", "text", ""),
    ("law_3", "Specific laws that allow exemption, line 3", "text", ""),
    ("law_4", "Specific laws that allow exemption, line 4", "text", ""),
)

# The column head page 1 prints over each cell ("" would mean none); nothing reads it.
COLUMNS = {
    "description": "Brief description of the property and line on Schedule A/B that lists this "
    "property",
    "line": "Brief description of the property and line on Schedule A/B that lists this property",
    "value": "Current value of the portion you own",
    "dollars": "Amount of the exemption you claim",
    "fair_market_value": "Amount of the exemption you claim",
    "amount": "Amount of the exemption you claim",
    "law_1": "Specific laws that allow exemption",
    "law_2": "Specific laws that allow exemption",
    "law_3": "Specific laws that allow exemption",
    "law_4": "Specific laws that allow exemption",
}

# Claim row n: (page, the ten boxes' rectangles in CELLS' order). Rows 1 and 2 are on page 1 and
# rows 3 to 13 are page 2's first to eleventh.
CLAIM_BOXES = {
    1: (
        1,
        (
            (120, 519, 217, 527),
            (120, 545, 146, 553),
            (237, 520, 308, 528),
            (318, 519, 328, 528),
            (318, 531, 328, 540),
            (336, 520, 390, 529),
            (457, 514, 582, 522),
            (457, 523, 582, 531),
            (457, 532, 582, 541),
            (457, 541, 582, 550),
        ),
    ),
    2: (
        1,
        (
            (120, 572, 217, 580),
            (120, 591, 146, 600),
            (237, 573, 308, 581),
            (318, 572, 328, 581),
            (318, 584, 328, 593),
            (336, 573, 390, 582),
            (457, 567, 582, 575),
            (457, 576, 582, 584),
            (457, 585, 582, 594),
            (457, 594, 582, 603),
        ),
    ),
    3: (
        2,
        (
            (120, 157, 217, 166),
            (120, 175, 146, 183),
            (237, 158, 308, 167),
            (318, 157, 328, 166),
            (318, 170, 328, 178),
            (336, 158, 390, 167),
            (457, 152, 582, 161),
            (457, 161, 582, 170),
            (457, 170, 582, 179),
            (457, 180, 582, 188),
        ),
    ),
    4: (
        2,
        (
            (120, 204, 217, 213),
            (120, 227, 146, 235),
            (237, 205, 308, 214),
            (318, 204, 328, 213),
            (318, 217, 328, 225),
            (336, 205, 390, 214),
            (457, 199, 582, 208),
            (457, 208, 582, 217),
            (457, 217, 582, 226),
            (457, 227, 582, 235),
        ),
    ),
    5: (
        2,
        (
            (120, 258, 217, 267),
            (120, 278, 146, 287),
            (237, 259, 308, 268),
            (318, 259, 328, 267),
            (318, 271, 328, 279),
            (336, 259, 390, 268),
            (457, 253, 582, 262),
            (457, 262, 582, 271),
            (457, 272, 582, 280),
            (457, 281, 582, 289),
        ),
    ),
    6: (
        2,
        (
            (120, 310, 217, 318),
            (120, 328, 146, 336),
            (237, 311, 308, 319),
            (318, 310, 328, 319),
            (318, 322, 328, 331),
            (336, 311, 390, 320),
            (457, 305, 582, 313),
            (457, 314, 582, 323),
            (457, 323, 582, 332),
            (457, 332, 582, 341),
        ),
    ),
    7: (
        2,
        (
            (120, 357, 217, 365),
            (120, 379, 146, 388),
            (237, 358, 308, 366),
            (318, 357, 328, 366),
            (318, 369, 328, 378),
            (336, 358, 390, 367),
            (457, 352, 582, 360),
            (457, 361, 582, 370),
            (457, 370, 582, 379),
            (457, 379, 582, 388),
        ),
    ),
    8: (
        2,
        (
            (120, 411, 217, 420),
            (120, 431, 146, 440),
            (237, 412, 308, 420),
            (318, 411, 328, 420),
            (318, 424, 328, 432),
            (336, 412, 390, 421),
            (457, 406, 582, 414),
            (457, 415, 582, 424),
            (457, 424, 582, 433),
            (457, 433, 582, 442),
        ),
    ),
    9: (
        2,
        (
            (120, 462, 217, 471),
            (120, 480, 146, 489),
            (237, 463, 308, 472),
            (318, 463, 328, 471),
            (318, 475, 328, 484),
            (336, 464, 390, 472),
            (457, 457, 582, 466),
            (457, 467, 582, 475),
            (457, 476, 582, 484),
            (457, 485, 582, 494),
        ),
    ),
    10: (
        2,
        (
            (120, 510, 217, 518),
            (120, 532, 146, 541),
            (237, 510, 308, 519),
            (318, 510, 328, 519),
            (318, 522, 328, 531),
            (336, 511, 390, 519),
            (457, 504, 582, 513),
            (457, 514, 582, 522),
            (457, 523, 582, 531),
            (457, 532, 582, 541),
        ),
    ),
    11: (
        2,
        (
            (120, 564, 217, 573),
            (120, 584, 146, 593),
            (237, 565, 308, 574),
            (318, 565, 328, 573),
            (318, 577, 328, 585),
            (336, 565, 390, 574),
            (457, 559, 582, 568),
            (457, 568, 582, 577),
            (457, 577, 582, 586),
            (457, 587, 582, 595),
        ),
    ),
    12: (
        2,
        (
            (120, 616, 217, 624),
            (120, 634, 146, 642),
            (237, 617, 308, 625),
            (318, 616, 328, 625),
            (318, 628, 328, 637),
            (336, 617, 390, 626),
            (457, 611, 582, 619),
            (457, 620, 582, 628),
            (457, 629, 582, 638),
            (457, 638, 582, 647),
        ),
    ),
    13: (
        2,
        (
            (120, 663, 217, 671),
            (120, 686, 146, 694),
            (237, 664, 308, 672),
            (318, 663, 328, 672),
            (318, 675, 328, 684),
            (336, 664, 390, 673),
            (457, 658, 582, 666),
            (457, 667, 582, 675),
            (457, 676, 582, 685),
            (457, 685, 582, 694),
        ),
    ),
}

# The other 15 boxes: (page, rect) -> (line, label, kind, option_text). Their column is "".
OTHER_BOXES = {
    (1, (87, 64, 344, 73)): (
        "",
        "Debtor 1 (First Name, Middle Name, Last Name)",
        "text",
        "",
    ),
    (1, (92, 84, 341, 92)): (
        "",
        "Debtor 2 (Spouse, if filing) (First Name, Middle Name, Last Name)",
        "text",
        "",
    ),
    (1, (169, 109, 266, 117)): (
        "",
        "United States Bankruptcy Court for the: district",
        "text",
        "",
    ),
    (1, (299, 109, 344, 117)): (
        "",
        "United States Bankruptcy Court for the: District of (state)",
        "text",
        "",
    ),
    (1, (92, 126, 259, 135)): ("", "Case number (if known)", "text", ""),
    (1, (498, 126, 509, 135)): (
        "",
        "Check if this is an amended filing",
        "checkbox",
        "Check if this is an amended filing",
    ),
    (1, (60, 388, 70, 397)): (
        "1",
        "Line 1: state and federal nonbankruptcy exemptions",
        "checkbox",
        "You are claiming state and federal nonbankruptcy exemptions. 11 U.S.C. § 522(b)(3)",
    ),
    (1, (60, 400, 70, 409)): (
        "1",
        "Line 1: federal exemptions",
        "checkbox",
        "You are claiming federal exemptions. 11 U.S.C. § 522(b)(2)",
    ),
    (1, (334, 660, 392, 669)): (
        "2",
        "Line 2.1: total of Column C's specific dollar amounts",
        "amount",
        "",
    ),
    (1, (60, 707, 70, 716)): ("3", "Line 3: No", "checkbox", "No"),
    (1, (60, 720, 70, 728)): ("3", "Line 3: Yes", "checkbox", "Yes"),
    (1, (73, 734, 83, 742)): ("3", "Line 3-1: No", "checkbox", "No"),
    (1, (73, 746, 83, 754)): ("3", "Line 3-1: Yes", "checkbox", "Yes"),
    (2, (85, 32, 300, 40)): ("", "Page 2 header: Debtor 1", "text", ""),
    (2, (430, 32, 574, 40)): ("", "Page 2 header: Case number (if known)", "text", ""),
}


def _build_rows():
    """ROWS, (page, rect) -> (line, label, column, kind, option_text), from the tables above."""
    rows = {}
    for n, (page, boxes) in CLAIM_BOXES.items():
        for (cell, words, kind, option), box in zip(CELLS, boxes, strict=True):
            rows[(page, box)] = ("2", f"Row {n}: {words}", COLUMNS[cell], kind, option)
    for key, (line, label, kind, option) in OTHER_BOXES.items():
        rows[key] = (line, label, "", kind, option)
    return rows


ROWS = _build_rows()


def _key(page, rect):
    return (page, tuple(round(v) for v in rect))


def _in_reading_order(page):
    """The page's widgets in reading order, the order their tags T1, T2, ... count."""
    return sorted(page.widgets(), key=lambda w: (round(w.rect.y0 / 4), w.rect.x0))


def index_rows(template):
    """One index row per widget of the template, tagged in reading order on each page."""
    digest = hashlib.sha256(Path(template).read_bytes()).hexdigest()
    if digest != TEMPLATE_SHA256:
        raise SystemExit(f"{template} has sha256 {digest}, not the court's 12/26 {TEMPLATE_SHA256}")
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
    return rows


def render_tagged(template, out_dir):
    """
    One PNG per page, every widget outlined in red and tagged as `index_rows` tags it; one crop per
    widget, `p<page>-T<n>.png`: the page's width, 25 pt above and below the widget; and contact
    sheets, `p<page>-sheet-<k>.png`, 12 crops a sheet in tag order, each captioned with its tag
    and label. Built with PyMuPDF alone.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    labels = {(row["page"], row["tag"]): row["label"] for row in index_rows(template)}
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
            crops = []
            for tag, rect in tagged:
                band = fitz.Rect(page.rect.x0, rect.y0 - 25, page.rect.x1, rect.y1 + 25)
                pixmap = page.get_pixmap(dpi=144, clip=band & page.rect)
                path = out_dir / f"p{number}-{tag}.png"
                pixmap.save(path)
                written.append(path)
                crops.append((tag, path, pixmap.width, pixmap.height))
            for k, start in enumerate(range(0, len(crops), 12), start=1):
                chunk = crops[start : start + 12]
                height = sum(h * 0.5 + 14 for _, _, _, h in chunk) + 10
                sheet = fitz.open()
                sheet_page = sheet.new_page(width=page.rect.width + 20, height=height)
                y = 5
                for tag, crop, width, h in chunk:
                    sheet_page.insert_text(
                        (10, y + 9), f"{tag}  {labels[(number, tag)]}", fontsize=8, color=(0, 0, 1)
                    )
                    target = fitz.Rect(10, y + 12, 10 + width * 0.5, y + 12 + h * 0.5)
                    sheet_page.insert_image(target, filename=str(crop))
                    y += h * 0.5 + 14
                path = out_dir / f"p{number}-sheet-{k}.png"
                sheet_page.get_pixmap(dpi=144).save(path)
                sheet.close()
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
    usage = "usage: build_form_106c_index.py index | render <dir>"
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
