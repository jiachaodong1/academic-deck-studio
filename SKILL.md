---
name: academic-deck-studio
description: Build or adapt an editable academic slide deck from a paper/report and a real PowerPoint template or starting deck, with one claim per slide, speaker notes, page-level evidence for every number and figure, template/masters compliance, rendered PDF/PNG previews, and a versioned, re-runnable result. Use when a case supplies research materials plus a talk audience/time/slide count and asks for a seminar, group-meeting, thesis-defense, grant-review, or conference presentation.
---

# Academic Deck Studio

Turn a paper into a **page-level argument** that survives review: one claim per
slide, every number and figure traced to a page of the source, the supplied
master/layout used as-is, notes that add explanation, checked PDF export, and a
change history that can be replayed or rolled back.

## Non-negotiables

1. **One slide, one claim.** Put the claim in the title; bullets are evidence, not
   pasted abstract text.
2. **Every scientific number has a page.** `source`/`sources` in the spec carry a
   verbatim quote; the validator resolves it on the cited page. Never invent,
   round silently, or move a value to another condition.
3. **Figures keep their identity.** Keep figure/table numbers, panels, axes,
   units, scale bars and the original caption. Never present a schematic as
   measured data or another paper's result as this paper's result.
4. **The template is the design authority.** Masters, layouts, theme fonts,
   colours, slide size and footer policy are preserved. Titles go into title
   placeholders, bullets into body placeholders when the layout has them.
5. **The PPTX is editable.** Text stays text, pictures stay replaceable, slide
   ids survive edits.
6. **Exports are checked, not assumed.** PDF page count equals slide count, text
   is extractable, pictures keep their aspect ratio, and previews exist.
7. **Be honest about gaps.** Missing figures, OCR-only text, substituted fonts,
   a missing renderer and unverified numbers go into `uncertainty`, not into
   invented content.

## Inputs

- `/input/case.json` (or `--case`): case id, materials, optional template or
  starting deck, audience, duration, slide limit and `output_contract`.
- `/input/task.md`: the task statement.
- Materials: PDF, text/MD, CSV/TSV, JSON, images; optional `.pptx` template or
  starting deck.
- Output root: `/app/output`; work root: `/app/work`.

Read the actual files first; never infer content from a filename or a domain
label. Inventory and audits are written to the work directory.

## Quick start

```bash
# 1. inspect + extract + audit template/starting deck + draft outline
python3 /skills/weekly-skill/scripts/run_case.py \
  --input /input --work /app/work --out /app/output --stage prepare

# 2. READ /app/work/inventory.json, sources.json, figures/figures_index.json,
#    template_audit.json, starting_deck.json and deck_outline.json.
#    Improve /app/work/deck_spec.json (or author it from the schema).

# 3. build -> export QA -> evidence gate -> version -> result.json
python3 /skills/weekly-skill/scripts/run_case.py \
  --input /input --work /app/work --out /app/output --stage all \
  --reason "initial evidence-first build"
```

`--stage all` auto-drafts a complete, evidence-backed `deck_spec.json` if the
agent has not written one, so a usable deck exists even under a tight budget.
Review and improve that draft; never replace source sentences with invented
ones.

## Stage-by-stage

### prepare — inventory, sources, figures, template, starting deck

```bash
python3 /skills/weekly-skill/scripts/inventory_case.py --case /input/case.json --out /app/work/inventory.json
python3 /skills/weekly-skill/scripts/extract_sources.py --case /input/case.json --out /app/work/sources.json
python3 /skills/weekly-skill/scripts/extract_figures.py --case /input/case.json \
  --sources /app/work/sources.json --out /app/work/figures
python3 /skills/weekly-skill/scripts/audit_deck.py --pptx TEMPLATE.pptx --role template \
  --out /app/work/template_audit.json
python3 /skills/weekly-skill/scripts/audit_deck.py --pptx STARTING.pptx --role starting \
  --out /app/work/starting_deck.json
python3 /skills/weekly-skill/scripts/outline_paper.py --sources /app/work/sources.json \
  --out /app/work/deck_outline.json --duration 12 --audience "lab meeting"
```

- `sources.json`: page/block/bbox text in reading order, sections, tables with
  cells, figure/table captions, formulas, references. Line breaks are joined and
  hyphenation repaired. `pdftotext` fallback; OCR for image-only pages when
  available.
- `figures_index.json`: original embedded rasters at full resolution; vector
  figures/tables as page-region crops (marked, inspect before use). Each asset
  carries doc/page/caption/label.
- `template_audit.json`: slide size, masters/layouts/placeholders, theme fonts
  and colours, and hashes of theme/master/layout parts.
- `starting_deck.json`: per-slide layout, title, body, notes, pictures and
  placeholder use — the baseline for adaptation and diffing.
- `deck_outline.json`: an extractive, sentence-level draft. It never writes
  filler text: a section without evidence is omitted.

### draft — a complete spec from real sentences

```bash
python3 /skills/weekly-skill/scripts/draft_spec.py --case /input/case.json \
  --work /app/work --out /app/work/deck_spec.json
```

Read it, then improve the story: rewrite slide titles as claims, trim bullets to
<= 6 per slide and <= 12 words where possible, move detail to notes, reorder so
Question -> gap -> approach -> result(s) -> limitation -> conclusion. Keep every
`source.quote` verbatim and every `figures[].path` real.

### build — template-faithful PPTX + PDF + previews

```bash
python3 /skills/weekly-skill/scripts/build_deck.py --spec /app/work/deck_spec.json \
  --out /app/output --dpi 150
```

- `template.path` + `mode: "layout"`: opens the template, keeps master/theme/
  size, removes only demo slides, fills real placeholders. `mode: "starter"`:
  opens the starting deck itself; retained slides keep decorative shapes, logos
  and their layout; old content text is replaced; extra spec slides are added
  on the same layouts.
- `base_slide` (1-based) pins a spec slide to a starting-deck slide.
- Without a template a clean 16:9 deck is written; `minimal_pptx.py` is the
  stdlib fallback writer.
- `deck.pdf` comes from LibreOffice/Impress when available; otherwise a
  PyMuPDF vector render (text extractable, layout approximate) is recorded as
  such. `previews/slide-NN.png` always come from the produced PDF.

### qa — export and geometry checks

```bash
python3 /skills/weekly-skill/scripts/render_qa.py --spec /app/work/deck_spec.json \
  --out /app/output --pptx /app/output/deck.pptx --pdf /app/output/deck.pdf
```

Checks: PDF page count, per-page text coverage against the spec (catches
clipping/overlap), text blocks outside the page, blank pages, shape geometry
outside the slide, estimated text overflow, picture aspect distortion, fonts
used/available, and theme-font substitution in the PDF. All results go to
`render_qa.json`; warnings are disclosed, fails block success.

### validate — evidence, numbers, template and contract gate

```bash
python3 /skills/weekly-skill/scripts/validate_deck.py \
  --spec /app/work/deck_spec.json --out /app/output \
  --sources /app/work/sources.json --case /input/case.json \
  --template-audit /app/work/template_audit.json \
  --starting-audit /app/work/starting_deck.json
```

- Every `source`/`sources` quote must resolve **verbatim on the cited page**;
  quotes found on another page fail the page-locator check.
- Every numeric token is located in the materials; a number not found anywhere
  is a warning with its slide id, and numbers found only on another page are
  flagged.
- Figure files must exist; captions must resolve to the cited page; text
  citations such as "Figure 3"/"Table 2"/"图 3" must match a real caption and an
  inserted asset.
- Template: slide size, layout membership, theme/master integrity.
- Starting deck: `deck_diff.json` records added/removed/modified/unchanged
  slides against the starting deck.
- Contract: slide count/limit, notes, format, evidence map, previews.
- Writes `evidence_map.json` (per-slide quotes, numbers with locations,
  figures), `audit_final.json`, `checks.json`, `render_summary.json`.

### version — immutable snapshot + per-slide diff

```bash
python3 /skills/weekly-skill/scripts/version_deck.py --out /app/output \
  --reason "what changed and why"
```

Copies deck/spec/evidence/checks into `versions/vNNN/` with a SHA-256 manifest
and `diff_from_prev.json`. `--list` shows history; `--rollback vNNN` restores a
previous version (recording the rollback).

### finalize — `result.json` + manifest

```bash
python3 /skills/weekly-skill/scripts/finalize_deck.py --case /input/case.json \
  --work /app/work --out /app/output --status auto
```

`result.json` keeps the case's `output_contract` fields (also top-level), plus:
`case_id`, `status` (`success|partial|unable|failed`), `summary`, `reason`,
`artifacts` with hashes, `evidence`, `page_evidence`, `evidence_map`,
`template`, `render`, `versions`, `starting_deck_diff`, `uncertainty`,
`changes`, `checks`. `manifest.json` hashes every artifact.

## deck_spec essentials

```json
{
  "title": "...", "audience": "lab meeting", "duration_min": 12,
  "target_slides": 10, "language": "en",
  "template": {"path": "/input/template.pptx", "mode": "layout"},
  "slides": [
    {"id": "s-title", "layout": "title", "role": "title", "title": "...",
     "subtitle": "audience · 12 min",
     "notes": "transition, not a copy of the slide", "timing_s": 30},
    {"id": "s-result-1", "layout": "bullets_figure", "role": "result",
     "title": "Claim sentence from the evidence",
     "claim": "one-line claim",
     "bullets": ["evidence 1", "evidence 2"],
     "notes": "what to say beyond the slide; caveat; Q&A cue",
     "timing_s": 120,
     "source": {"doc": "paper.pdf", "page": 4, "block": "d1-p4-b3",
                "quote": "verbatim sentence from page 4"},
     "sources": [{"doc": "paper.pdf", "page": 4, "quote": "..."}],
     "figures": [{"path": "figures/paper-p4-img1.png", "label": "Figure 2",
                  "caption": "Figure 2. ...",
                  "source": {"doc": "paper.pdf", "page": 4, "caption": "Figure 2. ..."}}]}
  ]
}
```

- Layouts: `title | section | bullets | bullets_figure | figure | two_column |
  quote | closing`.
- `source.quote` must be a verbatim fragment; `sources` may carry one pointer per
  bullet. Numbers are matched against these documents.
- `base_slide` (1-based) reuses a starting-deck slide in `starter` mode.
- `style` only overrides a blank deck; a real template's theme wins.
- Timing should sum to the talk length (±20%); the validator checks.

## Editing and iteration

```bash
python3 scripts/edit_deck.py --spec deck_spec.json --patch patch.json --out deck_edited.json
python3 scripts/build_deck.py --spec deck_edited.json --out /app/output
python3 scripts/audit_deck.py --pptx /app/output/deck.pptx --compare old/deck.pptx --out diff.json
python3 scripts/version_deck.py --out /app/output --reason "compressed methods to one slide"
```

`patch.json` supports `set_title`, `set_style`, `set_slide` by slide id,
`add_slides`, `remove_slides`, `reorder` and `replace_figures`. Never hand-edit
the binary PPTX; edit the spec and rebuild so ids, evidence and diffs stay valid.

## Failure handling

| Situation | Action |
|---|---|
| Encrypted/unreadable PDF | `pdftotext` fallback; if still unreadable, stop and return `unable` with the exact error. Never invent content. |
| Scanned pages, no OCR | Mark the pages in `uncertainty`; use only text you can read. |
| No figure extractable | Text-only deck; say so in `uncertainty`; do not draw a fake chart. |
| Formula is an image | Reference it as a figure with its page; never retype from memory. |
| Template unreadable | Fall back to a clean default theme; record which template attributes failed. |
| Layout has no body placeholder | Use fitted text boxes inside the layout's safe area, keeping theme fonts/colours. |
| Long title/bullets | Cut words or move detail to notes; never shrink below 10 pt. |
| LibreOffice/Impress missing | PyMuPDF vector PDF + PNG previews; the renderer is named in `render_report.json` and `result.json.render`. |
| Missing fonts | Keep the template font, record the substitution in `render_qa.json` and `uncertainty`; never embed unreviewed font binaries. |
| Page/slide limit exceeded | Cut supporting detail first, never result evidence; one claim per slide. |
| Number not found | Do not "fix" it by inventing a source; correct the value/locator or remove the claim. |
| Edit case | Patch the spec by slide id, rebuild, snapshot a version, keep the diff. |

## Files

- `scripts/run_case.py` — orchestrator (`prepare|draft|build|qa|validate|version|finalize|all`).
- `scripts/inventory_case.py` — case, materials, template/starting deck, contract.
- `scripts/extract_sources.py` — PDF/text/CSV/JSON page/block/bbox extraction.
- `scripts/extract_figures.py` — original rasters + vector/table page crops.
- `scripts/audit_deck.py` — template/starting/final deck audit and per-slide diff.
- `scripts/outline_paper.py` — extractive, sentence-level claim outline.
- `scripts/draft_spec.py` — complete draft spec from real sentences.
- `scripts/build_deck.py`, `scripts/template_deck.py`, `scripts/minimal_pptx.py` — deck writers.
- `scripts/render_qa.py` — PDF/PNG export and geometry checks.
- `scripts/validate_deck.py` — evidence/number/figure/template/contract gate.
- `scripts/edit_deck.py`, `scripts/version_deck.py` — edits, snapshots, rollback.
- `scripts/finalize_deck.py` — `result.json`, provenance, manifest, contract merge.
- `schema/deck_spec.schema.json`, `examples/`, `tests/run_selftest.py`, `README.md`.

## Self-check before declaring success

- [ ] `deck.pptx` opens with python-pptx; slide count matches the contract.
- [ ] Every slide has a claim-like title; every content slide has a source quote.
- [ ] Every scientific number appears in the materials; page locators are right.
- [ ] Every figure is a real extracted/provided asset with its original caption.
- [ ] Slides use the template's layouts; theme/master parts unchanged.
- [ ] Notes exist and explain rather than repeat.
- [ ] PDF page count == slide count; previews exist for every page.
- [ ] `checks.json` has no fail; every warn is in `result.json.uncertainty`.
- [ ] `versions/history.json` names the current version and why it changed.

## Boundaries

This skill organises and edits presentations; it does not perform literature
review, invent scientific findings, run new experiments, or design new data
visualisations. Scientific interpretation (which claim matters, entity identity,
causal direction) remains the author's/reviewer's responsibility. Scanned PDFs
need OCR or visual inspection; vector-figure page crops may include body text;
a missing Impress installation yields an approximate vector PDF, clearly
recorded. Never claim a benchmark score or a comparison that was not actually
run.
