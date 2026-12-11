# Examples (illustrative only)

These files show the interface; they are **not** official case answers and do not
contain real paper results. The deck spec below is a hand-written illustration for
the synthetic self-test paper.

- `example_case.json` — case shape (materials, template, contract).
- `deck_spec.json` — a complete spec with claims, bullets, notes, sources, figures.
- `example_sources.md` — the synthetic source text used for the illustration.

Run the full pipeline on the synthetic self-test material:

```bash
python3 tests/run_selftest.py
```

Run on a real case (what the harness does):

```bash
python3 scripts/run_case.py --input /input --work /app/work --out /app/output --stage prepare
# author or improve /app/work/deck_spec.json
python3 scripts/run_case.py --input /input --work /app/work --out /app/output --stage all
```
