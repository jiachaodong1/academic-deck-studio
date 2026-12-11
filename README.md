# academic-deck-studio

A text-only Agent Skill that turns a research paper/report into an editable academic
slide deck on a supplied PowerPoint template (or adapts a starting deck), with
page-level evidence, speaker notes, checked exports and version history.

## Install / use

Copy this directory to the skill root expected by the harness (the platform installs
it at `/skills/weekly-skill`). The entry point is `SKILL.md`; an Agent should read it
and call `scripts/run_case.py`.

Requirements: Python 3.9+ (tested 3.14), `python-pptx`, `PyMuPDF` (pymupdf/fitz),
`Pillow`, `jsonschema` optionally. `pdftotext`/`pdfinfo`/`pdftoppm` (poppler) and
LibreOffice Impress improve extraction/rendering; each has a recorded fallback.
OCR uses `tesseract`/`pytesseract` when present.

```bash
python3 scripts/run_case.py --input /input --work /app/work --out /app/output --stage prepare
# read work/*.json, improve work/deck_spec.json
python3 scripts/run_case.py --input /input --work /app/work --out /app/output --stage all \
  --reason "evidence-first build"
```

Stages: `prepare | draft | build | qa | validate | version | finalize | all`.
`--stage all` auto-drafts a spec from real sentences if none exists, so a usable
deck is produced even without an authoring loop.

## Inputs

`case.json` with `case_id`, `materials`, optional `template`/`starting_deck`,
`audience`, `duration_min`, slide limit and `output_contract`. Materials may be PDF,
text/MD, CSV/TSV, JSON or images. The task may also be described in `task.md`.

## Outputs (under `/app/output`)

| File | Meaning |
|---|---|
| `deck.pptx` | editable deck on the template/master, with speaker notes |
| `deck.pdf` | export (LibreOffice when available, otherwise a recorded vector fallback) |
| `previews/slide-NN.png` | one preview per exported page |
| `deck_spec.json` | the semantic source of truth (claims, bullets, notes, evidence) |
| `evidence_map.json` | page-level quote/number/figure map with verification status |
| `checks.json`, `render_qa.json`, `render_report.json` | gates and export metrics |
| `template_audit.json`, `audit_final.json`, `deck_diff.json` | template compliance and starting-deck diff |
| `versions/history.json`, `versions/vNNN/` | immutable snapshots, manifests, per-slide diffs |
| `result.json`, `manifest.json`, `provenance.json` | structured result (contract fields), hashes, provenance |

## Key guarantees

- Template masters/layouts/theme/size are preserved; titles and body text use real
  placeholders when available.
- Every content slide carries a verbatim source quote on the cited page; every
  figure carries its original caption; every number is located in the materials.
- Pictures are aspect-preserving; no invented chart or placeholder image.
- PDF page count equals slide count; text coverage, fonts and geometry are measured.
- Every build can be snapshotted (`version_deck.py`) and rolled back (`--rollback vNNN`).
- Failures and gaps are reported in `result.json.uncertainty`; nothing is fabricated.

## Limits / known issues

- Scientific interpretation (which claim matters, entity identity, causality) stays
  with the author/reviewer.
- Scanned PDFs need OCR; without it the pages are marked uncertain.
- Vector figures/table crops may include surrounding text; inspect the crop.
- Without LibreOffice Impress the PDF is a PyMuPDF vector render: text is
  extractable but layout is approximate; `render_report.json` says so.
- Missing template fonts are substituted by the renderer; the substitution is
  recorded rather than hidden.
- Auto-draft is extractive and conservative: it omits a section without evidence
  instead of inventing filler; the agent should improve the narrative.

## Reproduce the self-test

```bash
python3 tests/run_selftest.py
```

It creates a synthetic paper + template (clearly not an official case), runs the
documented path, and checks PPTX/PDF/previews/evidence/result with zero failing checks.

License: text and scripts in this directory may be reused with attribution.
