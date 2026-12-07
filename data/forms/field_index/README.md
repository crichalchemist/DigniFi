# Court-form field index

Ground truth for every fillable box on the 21 templates in `../pdfs/` that the app fills. Form 122B has no fillable fields. Built 2026-10-09.

## Files

- `<template-stem>.index.json`: one row per widget. Each row has `full_name`, `page`, `tag`, `rect`, `type`, `on_state`, `tooltip`, `line`, `label`, `column`, `kind`, `option_text` and `basis`.
- `ilnb_list_of_creditors.index.json`: the court's two-page List of Creditors, taken from its pro se bundle. Its rows were adjudicated by hand (every box read and rendered against the bundle) and are read off the template by `tools/build_list_of_creditors.py`, basis `adjudicated`, with no vision run. Never hand-edit it: change the tool and run it again.
- `form_b101.index.json`: Form 101 (12/26), written by `tools/build_form_101_index.py`. Never hand-edit it: change the tool and run it again. See "Form 101 (12/26)" below.
- `form_b101a_fillable.index.json`: Form 101A (12/15), the court's older fillable copy, written by `tools/build_form_101a_index.py`. Never hand-edit it: change the tool and run it again. See "Form 101A (12/15)" below.
- `form-106c-final.index.json`: Schedule C (Official Form 106C, 12/26), written by `tools/build_form_106c_index.py`. Never hand-edit it: change the tool and run it again. See "Schedule C (12/26)" below.
- `audit/<schema>.audit.json`: every schema binding checked against the index. For each binding it records the field it targets, what it writes, its verdicts and the correct target.
- `audit/<schema>.unbound.json`: boxes a complete filing needs that no binding fills.
- `audit/verification.json`: an independent re-check of every non-correct verdict, plus a sample of correct ones. **Where it disagrees with a per-schema audit file, `verification.json` wins.** It modifies 13 verdicts and adds 18 the audit files mark correct.
- `audit/step2_verification.json`: forms step 2's own placements, the bindings the audit never judged. Each row has `verification.json`'s shape plus `producer`, the whole binding key (`derived:phone`), and cites the box's label in the index. Tier 2 (`backend/apps/forms/tests/test_oracle_tier2.py`) reads these rows before the audit's, matching on box and binding key, and fails on a row that no binding matches.
- The audit, unbound and verification files are the 2026-10-09 audit's record. Later steps don't edit them, so some boxes listed as unbound are bound now.
- `audit/ocr_cross.json`: where the vision reading and the text-layer reading disagreed.
- `tools/`: the scripts that built the index (`form_ocr.py`, `ocr_crosscheck.py`, `field_index.py`), the one-off conversion of the schemas to full-name bindings (`convert_schemas.py`), the recorder of failing oracle cases in `known_defects.json` (`record_known_defects.py`), `build_list_of_creditors.py`, which extracts the List of Creditors template from the bundle and writes its index, its schema and its 32 audit rows in `audit/step2_verification.json`, `build_form_101_index.py`, which writes Form 101 (12/26)'s index and renders its tagged pages, `build_form_101a_index.py`, which does the same for Form 101A (12/15), and the schema-writing tools `build_schedule_a_b.py`, `build_claims_schedules.py`, `build_schedule_c.py`, `build_form_122a2.py`, `build_form_101.py` (which also writes `../schemas/form_101.limits.json`) and `build_form_101a.py` (which writes `../schemas/form_101a.json` and `../schemas/form_101a.limits.json`), each of which writes its form's schema in `../schemas/` and its own rows in `audit/step2_verification.json` (`build_form_101a.py` writes its seven rows there too). Never hand-edit a schema a tool writes: change the tool and run it again.

## How each row was established (`basis`)

| basis           | meaning                                                                             | rows |
| --------------- | ----------------------------------------------------------------------------------- | ---- |
| `adjudicated`   | a reviewer looked at the tagged page image and decided                              | 1350 |
| `sampled_ok`    | vision agreed with the text layer, and a reviewer spot-checked it against the image | 516  |
| `vision_agreed` | vision agreed with the text layer; not looked at                                    | 400  |
| `pattern`       | a table row extrapolated from one row checked in the image                          | 626  |
| `header`        | page header (name, case number, district)                                           | 132  |
| `form_control`  | the template's Print, Save As, Reset and Attach buttons                             | 66   |

- **Checked box by box:** every widget on 122A-1, 122A-1 Supp, 122A-2, Schedule I and Schedule J, and Form 107 lines 1–28 (rendered crops, `build_form_107.py render`, each label read and recorded in the row's evidence).
- **Checked by pattern:** the repeating rows on Schedules D, E/F, G and H.

## Method

1. Render each page with every widget outlined and tagged.
2. Ask OpenAI gpt-5.5 for each tag's printed line, label, column and kind. On calibration pages gpt-4o was wrong by one line while reporting high confidence, so it is not used.
3. Read the same line number from the PDF text layer, and compare checkbox export values with the option text.
4. Claude agents settle disagreements from the images, then an independent reviewer re-checks the binding verdicts.

## Form 101 (12/26)

- **The template.** `../pdfs/form_b101.pdf` is the court's file, downloaded on 2026-12-04 from https://www.uscourts.gov/sites/default/files/document/form_b101.pdf (433,045 bytes; a HEAD request on 2026-12-04 at 22:49 GMT gave `Last-Modified: Tue, 01 Dec 2026 12:54:02 GMT` and `ETag: "69b95-66192054ebcf7"`), sha256 `867ce4604177f0acb495b3bfb9e41f36aa4753e2a9c2ca2b69f260d78b00c4a3`. 8 pages, 279 widgets (177 text, 85 check boxes, 14 radio kids in 7 groups, 3 signature fields), 271 names.
- **From 11/26 to 12/26 (4i-0).** Only page 1's edition mark and page 2's line 4 changed. Line 4's question was reworded and a warning added. 40 page-2 widgets have a new rect: 38 moved down 28.8-29.0 pt, and the header's `First Name` and `Middle Name` stayed put, each 0.12 pt narrower. 14 boxes are 0.12 pt narrower in all (those two and 12 of the moved address boxes). No widget's name, type, state, `/MaxLen` or `/DA` changed. 39 `ROWS` keys were re-keyed (`Middle Name` keeps its rounded key), and 8 page-2 tags renumber. The 11/26 file (sha256 `f9b8f6b2…`, 432,125 bytes) is retired, and a Form 101 filed on it is refused (R8).
- **The method.** Every widget read on the tagged render by hand; no vision run. `tools/build_form_101_index.py render <dir>` draws every page with each widget outlined and tagged; `index` writes one row per widget from the tool's hand table, keyed by page and rectangle (not by name: the court's names are generated by position), with basis `adjudicated`. A box whose name and tooltip say nothing (`undefined`, `xx`, `fill_28`, `[1]`, `[2]`) has a label saying what the render shows, such as "Debtor 1, line 3: last 4 of the ITIN, digit 3 of 4" or "Part 7, attorney: date, the slash gap between month and day". `backend/apps/forms/tests/test_form_101_template.py` fails on any difference between the committed index and what the tool reads.
- **The 06/24 record.** `form_b_101_0624_fillable_clean.pdf` and its index are retired in forms step 4b. `audit/form_101.audit.json`, `audit/form_101.unbound.json` and the 71 `form_101` rows of `audit/verification.json` describe the 06/24 template and are kept unedited.

## Form 101A (12/15)

- **The template.** `../pdfs/form_b101a_fillable.pdf` is the court's older fillable copy of Form 101A, Initial Statement About an Eviction Judgment Against You, downloaded on 2026-11-18 from https://www.uscourts.gov/sites/default/files/form_b101a.pdf, 75,274 bytes, sha256 `4c79ea2730408b7bbc28a22a86e3698187f960eb5d97d11be4b671cdf62c327b`. 1 page, 18 widgets (12 text, 1 combo, 2 check boxes, 3 push buttons). The owner chose it on 2026-11-18 (B57), and counsel C-46 sees the choice.
- **Same words as the current publication.** Read with pypdf and with whitespace removed, its page text equals `form_b101a_0.pdf`'s except the two footer URLs, the lengths of the underscore blanks and `(State)`, which only `_0` prints; `test_form_101a_template.py` proves exactly this (pypdf returns no button caption). `form_b101a_0.pdf` stays as the current publication, and the eviction quotes are pinned to it.
- **The method.** As for Form 101: `tools/build_form_101a_index.py render <dir>` tags the widgets on the page image, and `index` writes one row each from a hand table keyed by page and rectangle (PyMuPDF's normalised rectangle, never the PDF `/Rect`), basis `adjudicated`; the three push buttons are `form_control` rows.
- **The revision check.** The court's Form 101A page was read on 2026-11-18 and again on 2026-11-22 (revision 12/15, effective 2015-12-01, no newer one), and the court's "Pending or Recent Changes" page was read whole on 2026-11-22: it lists no change to Form 101A or 101B.
- **Two traps.** `Check Box12`'s on-state is literally `No` (it is the first certification box, the state-law right to stay, not an answer), and `Check Box13`'s is `Yes` (the rent deposit); neither is ever ticked by DigniFi, since the certification is sworn. `Name of landlord` and `Date` have inverted rectangles in the PDF, so the tool keys its table on the normalised ones.

## Form 108 (12/15)

- **The template.** `../pdfs/form_b108.pdf` is the court's Form 108, Statement of Intention for Individuals Filing Under Chapter 7, read on 2026-11-24 from https://www.uscourts.gov/sites/default/files/form_b108.pdf, 87,667 bytes, sha256 `fe51d222d87f461b8695e3d9b7a061e768b2a75824511d167cfba736ca35e8fe`. 2 pages, 83 widgets (39 text, 39 check boxes, 1 combo, 4 push buttons) under 58 full names. Every widget has a tooltip, so no vision run was needed.
- **The method.** As for Form 101A: `tools/build_form_108_index.py render <dir>` tags the widgets on the page image, and `index` writes one row each from a hand table keyed by page and rectangle (PyMuPDF's normalised rectangle), basis `adjudicated`; the four push buttons are `form_control` rows. `form_b108.index.json` is written by the tool and never hand-edited.
- **Traps.** Kids share names: the four intention boxes of a creditor row share `check1 1<row>`, its No and Yes share `check2 1<row>`, and a lease row's No and Yes share `check2<row>` (one space apart from Part 1's, and a different question). Only the rectangle names a kid, so each carries the form's own words in `option_text`. In Part 1's row d the Yes box sits above the redeem box, the other way round in rows a to c. `Explain1 <row>` (50.5 pt) and `Explain2 <row>` (169.8 pt) are the two boxes of one wrapped line.

## Form 103A (12/15)

- **The template.** `../pdfs/form_b103a.pdf` is the court's Form 103A, Application for Individuals to Pay the Filing Fee in Installments, committed with the other court templates on 2026-06-05: 101,213 bytes, sha256 `0f25f8fc11c6b562c551c3efdf326672f9dc3c8f9c4ec5cb51ba38651ea6ba5b`, and page 1 reads "Official Form 103A … 12/15". The court's page for B 103A, https://www.uscourts.gov/forms-rules/forms/application-individuals-pay-filing-fee-installments-0, read on 2026-11-30, says "Effective on December 1, 2015" and links https://www.uscourts.gov/sites/default/files/form_b103a.pdf; the committed bytes were not compared with a fresh download. 2 pages, 51 widgets (32 text, 13 check boxes, 2 combos, 4 push buttons) under 37 full names. Every widget has a tooltip, so no vision run was needed.
- **The method.** As for Form 108: `tools/build_form_103a_index.py render <dir>` tags the widgets on the page images and writes one crop per widget (`p<page>-T<n>.png`, a band the page's width around the box), and `index` writes one row each from a hand table keyed by page and rectangle (PyMuPDF's normalised rectangle), basis `adjudicated`; the four push buttons are `form_control` rows. All 51 crops were viewed. `form_b103a.index.json` is written by the tool and never hand-edited, and `backend/apps/forms/tests/test_form_103a_template.py` fails on any difference.
- **Traps.** Page 2 is the court's order, and it repeats page 1's names, states and tooltips. Its two "[ ]" boxes (T9, T10) are `Application.Fee.Amt.1st.When` with the states `WithPetition` and `OtherDate` and the tooltip "When are you sending 1st installment?", yet they are the judge's choice between "may pay … on the terms proposed" and "must pay … according to the following terms". So every page 2 row below the caption (T1–T8) but the push buttons is labelled "Court's order: …", and the tool exits on one that isn't. Page 1's own first-payment choice is the same name's T10 (`WithPetition`) and T13 (`OtherDate`), so a binding names each by its tag. Page 1's payment boxes end in `.0` (`Install.1.0`, `1st.Date.0`, `Ttl.0`) and the order's in `.1`. Page 2's four `Filing Chapter1` boxes overlap their neighbours by 4.5–5 pt, less than half a box, so none is the second of a stacked pair.

## Schedule C (12/26)

- **The template.** `../pdfs/form-106c-final.pdf` is the court's Schedule C: The Property You Claim as Exempt (Official Form 106C, 12/26), downloaded on 2026-12-04 from https://www.uscourts.gov/sites/default/files/document/form-106c-final.pdf: 278,814 bytes, sha256 `e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42`. The court's server answered a HEAD request with `Last-Modified: Tue, 03 Nov 2026 15:46:59 GMT` and `ETag "4411e-65f612c4af345"` (0x4411e is 278,814). 2 pages, 145 widgets (112 text, 31 check boxes, 2 radio kids), no push button.
- **The method.** `tools/build_form_106c_index.py render <dir>` tags the widgets on the page images and writes one crop per widget, and `index` writes one row each from a hand table keyed by page and rectangle, basis `adjudicated`. Every row was judged on tagged page renders and per-widget crop bands, and its rectangle, name and type were checked against the PDF. `form-106c-final.index.json` is written by the tool and never hand-edited, and `backend/apps/forms/tests/test_form_106c_template.py` fails on any difference.
- **The edition it replaced.** The 04/25 template `b_106c_0425-form.pdf` and its index were deleted in 4i-c. Its sha256 was `913519a5c94e449d98e57dc5b5fef00be0c096725b51d404d75694710d4e2a88`, the `template_version` a Schedule C filed on 04/25 carries, which `SCHEDULE_C_FILED_ON_EARLIER_REVISION` refuses.
- **Traps.**
  - The names reuse the 04/25 edition's spellings with other meanings: `description_3` is page 2's first row, `undefined_7` is line 2.1's total.
  - The four law lines of a claim row are named in no order (row 4's first law line is `limit 2`, its second `undefined_15`), so only the rectangles say which is line 1 and which is line 4.
  - Line 3-1 is a radio group (`undefined_8`) whose two kids are `/No_2` and `/Yes`; its tag order is the reading order, with No above Yes.
  - Page 2's name box is `Debtor 1_2`, on that one page.
  - Every text widget carries its own `/DR` with no `/Encoding`.

## Filling facts

- pypdf fills a key into every field whose full name **or short name** matches. Bind by full name. Some fields (`Quest11` on 122A-1, `Executed on`) can be targeted alone only by a filler that matches full names.
- A checkbox ticks only when the value equals its decoded export value. `/Chapter 7` works; `/Yes` and `/Chapter#207` do not.

Tracked in Plane as DIG-67 (this index) and DIG-63 and DIG-68 to DIG-83 (the defects it found).
