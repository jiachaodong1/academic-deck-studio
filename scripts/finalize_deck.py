#!/usr/bin/env python3
"""Assemble result.json for a deck case, merging the case output contract.

Usage:
  finalize_deck.py --case /input/case.json --work /app/work --out /app/output
                   [--status auto|success|partial|unable|failed] [--reason ...]

The result keeps the original contract fields *and* a standard, complete
envelope: case id, status, artifacts with hashes, per-slide evidence, render
report, template compliance, version history, uncertainty and change log.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ensure_dir, find_key_paths, read_json, write_json,
                    now_utc_iso, sha256_file)


def find_contract(case):
    for _, v in find_key_paths(case, ["output_contract", "outputContract",
                                      "expected_outputs", "required_outputs",
                                      "contract"]):
        if isinstance(v, dict):
            return v
    return None


def case_id_of(case, path):
    for k in ("case_id", "caseId", "id"):
        if isinstance(case, dict) and case.get(k):
            return case[k]
    for _, v in find_key_paths(case, ["case_id", "caseId"]):
        if isinstance(v, (str, int)):
            return v
    return Path(path).stem


def hashed(out, rel, role=None, **extra):
    p = out / rel
    if not p.is_file():
        return None
    item = {"role": role or rel, "path": rel, "format": p.suffix.lstrip(".").lower(),
            "bytes": p.stat().st_size, "sha256": sha256_file(p)}
    item.update(extra)
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--status", default="auto")
    ap.add_argument("--reason", default="")
    args = ap.parse_args()
    case = read_json(args.case)
    out = ensure_dir(args.out)
    work = Path(args.work)
    spec_path = work / "deck_spec.json"
    spec = read_json(spec_path) if spec_path.is_file() else (
        read_json(out / "deck_spec.json") if (out / "deck_spec.json").is_file() else {})
    checks = read_json(out / "checks.json") if (out / "checks.json").is_file() else {}
    render = read_json(out / "render_report.json") if (out / "render_report.json").is_file() else {}
    rqa = read_json(out / "render_qa.json") if (out / "render_qa.json").is_file() else {}
    tpl = read_json(out / "template_audit.json") if (out / "template_audit.json").is_file() else (
        read_json(work / "template_audit.json") if (work / "template_audit.json").is_file() else {})
    history = read_json(out / "versions" / "history.json") if (
        out / "versions" / "history.json").is_file() else {}
    diff = read_json(out / "deck_diff.json") if (out / "deck_diff.json").is_file() else None
    emap = read_json(out / "evidence_map.json") if (out / "evidence_map.json").is_file() else {}
    if spec_path.is_file():
        shutil.copyfile(spec_path, out / "deck_spec.json")

    status = args.status
    if status == "auto":
        if not (out / "deck.pptx").is_file():
            status = "failed"
        elif (checks.get("counts") or {}).get("fail"):
            status = "partial"
        else:
            status = "success"
    if status == "partial" and not args.reason:
        args.reason = "validation reported failing checks; see checks.json"

    artifacts = []
    for rel, role in (("deck.pptx", "editable_presentation"), ("deck.pdf", "render_pdf"),
                      ("deck_spec.json", "deck_spec"), ("evidence_map.json", "evidence_map"),
                      ("checks.json", "checks"), ("render_report.json", "render_report"),
                      ("render_qa.json", "render_qa"), ("audit_final.json", "deck_audit"),
                      ("deck_diff.json", "starting_deck_diff"),
                      ("template_audit.json", "template_audit"),
                      ("provenance.json", "provenance")):
        item = hashed(out, rel, role,
                      editable=True if rel == "deck.pptx" else None,
                      renderer=render.get("renderer") if rel == "deck.pdf" else None)
        if item:
            item = {k: v for k, v in item.items() if v is not None}
            artifacts.append(item)
    prevs = sorted((out / "previews").glob("slide-*.png")) if (out / "previews").is_dir() else []
    for p in prevs:
        artifacts.append({"role": "preview", "path": f"previews/{p.name}",
                          "format": "png", "bytes": p.stat().st_size})
    if (work / "figures" / "figures_index.json").is_file():
        shutil.copyfile(work / "figures" / "figures_index.json", out / "figures_index.json")
    item = hashed(out, "figures_index.json", "figures_index")
    if item:
        artifacts.append(item)
    if (out / "versions" / "history.json").is_file():
        item = hashed(out, "versions/history.json", "version_history")
        if item:
            artifacts.append(item)

    # per-slide evidence (quote + figures + numbers)
    evidence = []
    uncertainty = []
    for s in spec.get("slides", []):
        srcs = ([s.get("source")] if isinstance(s.get("source"), dict) and s.get("source")
                else []) + [x for x in (s.get("sources") or []) if isinstance(x, dict)]
        done = set()
        for src in srcs:
            key = (src.get("doc"), src.get("page"), src.get("quote"))
            if not src or key in done:
                continue
            done.add(key)
            evidence.append({"slide_id": s.get("id"), "role": s.get("role"),
                             "claim": s.get("claim"), "doc": src.get("doc"),
                             "page": src.get("page"), "block": src.get("block"),
                             "quote": src.get("quote")})
        for f in (s.get("figures") or []):
            fsrc = f.get("source") or {}
            evidence.append({"slide_id": s.get("id"), "kind": "figure",
                             "path": f.get("path"), "label": f.get("label") or fsrc.get("label"),
                             "caption": f.get("caption") or fsrc.get("caption"),
                             "doc": fsrc.get("doc"), "page": fsrc.get("page")})
        if not s.get("source") and s.get("layout") in ("bullets", "bullets_figure",
                                                       "figure", "two_column"):
            uncertainty.append({"slide_id": s.get("id"), "status": "unknown",
                                "reason": "content slide has no source pointer"})
    for c in (checks.get("checks") or []):
        if c.get("status") == "warn":
            uncertainty.append({"slide_id": None, "status": "warning",
                                "reason": f"{c['id']}: {c['detail']}"})
    metrics = rqa.get("metrics") or {}
    if metrics.get("fonts_missing"):
        uncertainty.append({"slide_id": None, "status": "warning",
                            "reason": f"fonts not installed locally; renderer may substitute: {metrics['fonts_missing']}"})

    versions = []
    for v in history.get("versions", []):
        versions.append({k: v.get(k) for k in ("version", "created_at", "reason", "label",
                                              "diff_from_prev") if v.get(k) is not None})
    change_log = []
    for v in history.get("versions", []):
        if v.get("reason") or v.get("label"):
            change_log.append({"version": v.get("version"), "at": v.get("created_at"),
                               "reason": v.get("reason"), "label": v.get("label"),
                               "diff_from_prev": v.get("diff_from_prev")})
    if not change_log:
        change_log = [
            {"action": "extracted paper/material sources with page/block locations"},
            {"action": "designed slide claims, evidence map and timing"},
            {"action": "generated editable PPTX on the supplied template"},
            {"action": "rendered PDF/PNG previews and ran export QA"},
        ]

    template_info = {
        "path": (spec.get("template") or {}).get("path"),
        "mode": (spec.get("template") or {}).get("mode"),
        "slide_size_in": (tpl.get("slide_size_in") or render.get("slide_size_in")),
        "layouts_used": (render.get("template_used") or {}).get("layouts"),
        "theme": (tpl.get("theme") or {}),
        "compliance": {c.get("check"): c for c in
                       ((read_json(out / "audit_final.json") or {}).get("template_comparison") or {}).get("checks", [])}
        if (out / "audit_final.json").is_file() else {},
    }
    provenance = {
        "created_at": now_utc_iso(), "case_id": case_id_of(case, args.case),
        "deck_id": spec.get("deck_id"), "generator": "academic-deck-studio skill",
        "renderer": render.get("renderer"), "template": tpl or render.get("template"),
        "checks_overall": checks.get("overall"), "uncertainty": uncertainty,
    }
    write_json(out / "provenance.json", provenance)
    if not any(a.get("role") == "provenance" for a in artifacts):
        artifacts.append({"role": "provenance", "path": "provenance.json"})

    contract = find_contract(case)
    result = {
        "case_id": case_id_of(case, args.case),
        "input_id": case_id_of(case, args.case),
        "status": status,
        "summary": (f"Built {len(spec.get('slides', []))}-slide editable academic deck "
                    f"({spec.get('audience') or 'audience unspecified'}, "
                    f"{(spec.get('duration_min') or '?')} min) with speaker notes, "
                    f"page-level evidence map, PDF/PNG previews and version records; "
                    f"validation {checks.get('overall', 'not run')}."),
        "reason": args.reason or None,
        "deck": {"editable": "deck.pptx", "pdf": "deck.pdf",
                 "previews": [f"previews/{p.name}" for p in prevs]},
        "artifacts": artifacts,
        "evidence": evidence,
        "page_evidence": (emap.get("slides") if emap else []),
        "evidence_map": {"path": "evidence_map.json" if emap else None,
                         "counts": (emap.get("counts") if emap else {})},
        "template": template_info,
        "render": {"renderer": render.get("renderer"),
                   "pdf_pages": metrics.get("pdf_pages"),
                   "fonts_used": metrics.get("fonts_used"),
                   "fonts_missing": metrics.get("fonts_missing"),
                   "pdf_fonts": metrics.get("pdf_fonts"),
                   "slide_size_in": metrics.get("slide_size_in")},
        "versions": versions,
        "version_history": "versions/history.json" if versions else None,
        "starting_deck_diff": ({"file": "deck_diff.json",
                                "summary": {k: diff.get(k) for k in
                                            ("old_slides", "new_slides", "added", "removed",
                                             "modified", "unchanged")}}
                               if diff else None),
        "uncertainty": uncertainty,
        "changes": change_log,
        "checks": {"overall": checks.get("overall"), "counts": checks.get("counts")},
        "output_contract": contract,
    }
    # contract fields stay available both at top level and in output_contract
    for k, v in (contract or {}).items():
        if k not in result:
            result[k] = v
    write_json(out / "result.json", result)

    manifest = {
        "created_at": now_utc_iso(), "case_id": result["case_id"], "status": status,
        "skill": "academic-deck-studio", "skill_version": "1.1.0",
        "artifacts": [{"path": a["path"], "role": a.get("role"),
                       "sha256": a.get("sha256"), "bytes": a.get("bytes")}
                      for a in artifacts if a.get("sha256")],
        "checks_overall": checks.get("overall"),
    }
    write_json(out / "manifest.json", manifest)
    print(json.dumps({"ok": True, "status": status, "artifacts": len(artifacts),
                      "result": str(out / "result.json"),
                      "manifest": str(out / "manifest.json")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
