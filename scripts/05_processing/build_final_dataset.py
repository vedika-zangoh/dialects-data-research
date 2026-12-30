#!/usr/bin/env python3
"""
Phase 6: Cleaning, Deduplication, Validation & Final Export.
Reads all interim JSONL files from data/03_interim/, applies quality_guidelines.md,
deduplicates with tier priority (open_source > scraped > dictionary > llm_synthetic),
and exports:
  - data/04_processed/by_dialect/<slug>-eng.jsonl
  - data/04_processed/combined/all_dialects-eng.jsonl
  - data/04_processed/stats/dataset_summary.md
  - data/04_processed/stats/spot_check_samples.md
"""

import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTERIM_DIR = ROOT / "data" / "03_interim"
PROCESSED_DIR = ROOT / "data" / "04_processed"
BY_DIALECT_DIR = PROCESSED_DIR / "by_dialect"
COMBINED_DIR = PROCESSED_DIR / "combined"
STATS_DIR = PROCESSED_DIR / "stats"

DIALECT_ORDER = [
    ("bundeli_bns", "Bundeli", "bns"),
    ("magahi_mag", "Magahi", "mag"),
    ("sora_srb", "Sora", "srb"),
    ("tulu_tcy", "Tulu", "tcy"),
    ("awadhi_awa", "Awadhi", "awa"),
    ("braj_bra", "Braj", "bra"),
    ("gondi_gon", "Gondi", "gon"),
    ("rajasthani_raj", "Rajasthani", "raj"),
    ("bhojpuri_bho", "Bhojpuri", "bho"),
    ("kodava_kfa", "Kodava", "kfa"),
    ("pali_pli", "Pali", "pli"),
]

ORIGIN_PRIORITY = {
    "open_source": 0,
    "scraped": 1,
    "dictionary": 2,
    "llm_synthetic": 3,
}


def clean_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(text)).strip().split())


WIKI_NOISE_RE = re.compile(r"(\{\{|\}\}|\[\[|\]\]|\$[0-9]+|Retrieved\s+\d|Archived from the original)", re.IGNORECASE)
INDIC_SCRIPT_ISOS = {"bns", "mag", "tcy", "awa", "bra", "gon", "raj", "bho", "kfa", "srb", "pli"}


def has_non_ascii(text: str) -> bool:
    return any(ord(ch) > 127 for ch in text)


def is_valid_pair(src: str, tgt: str, iso: str = "") -> bool:
    if len(src) < 2 or len(tgt) < 2:
        return False
    if src.lower() == tgt.lower():
        return False
    if WIKI_NOISE_RE.search(src) or WIKI_NOISE_RE.search(tgt):
        return False
    if iso in INDIC_SCRIPT_ISOS and not has_non_ascii(src):
        return False
    if len(src) > 30 and len(tgt) > 30:
        ratio = max(len(src), len(tgt)) / max(1, min(len(src), len(tgt)))
        if ratio > 5.0:
            return False
    return True


def main():
    BY_DIALECT_DIR.mkdir(parents=True, exist_ok=True)
    COMBINED_DIR.mkdir(parents=True, exist_ok=True)
    STATS_DIR.mkdir(parents=True, exist_ok=True)

    # Group all interim records by dialect ISO
    by_iso = defaultdict(list)
    for path in sorted(INTERIM_DIR.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                src = clean_text(rec.get("source_text", ""))
                tgt = clean_text(rec.get("target_text", ""))
                if not is_valid_pair(src, tgt, rec.get("source_lang_code", "")):
                    continue
                rec["source_text"] = src
                rec["target_text"] = tgt
                by_iso[rec["source_lang_code"]].append(rec)

    combined_records = []
    summary_rows = []
    sample_lines = [
        "# Spot-Check Quality Samples (10 Random Pairs per Dialect)",
        "",
        "Format: `Dialect (x) → English`",
        "",
    ]

    random.seed(42)

    for slug, name, iso in DIALECT_ORDER:
        raw_recs = by_iso.get(iso, [])
        # Sort by origin priority so higher-trust sources win deduplication
        raw_recs.sort(key=lambda r: ORIGIN_PRIORITY.get(r.get("origin_type", "llm_synthetic"), 99))

        deduped = []
        seen = set()
        for r in raw_recs:
            key = (r["source_text"], r["target_text"])
            if key in seen:
                continue
            seen.add(key)
            deduped.append(r)

        # Assign final sequential IDs and write per-dialect file
        out_path = BY_DIALECT_DIR / f"{slug}-eng.jsonl"
        origin_counts = Counter()
        with out_path.open("w", encoding="utf-8") as f:
            for idx, r in enumerate(deduped, start=1):
                r["id"] = f"{iso}_{idx:06d}"
                origin_counts[r["origin_type"]] += 1
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                combined_records.append(r)

        summary_rows.append({
            "name": name,
            "iso": iso,
            "slug": slug,
            "total": len(deduped),
            "open_source": origin_counts["open_source"],
            "llm_synthetic": origin_counts["llm_synthetic"],
            "file": f"data/04_processed/by_dialect/{slug}-eng.jsonl",
        })

        # Add spot-check samples
        sample_lines.append(f"## {name} (`{iso}`) — {len(deduped):,} pairs")
        sample_lines.append("")
        sample_lines.append("| Source (`x`) | Target (`English`) | Origin |")
        sample_lines.append("| :--- | :--- | :--- |")
        sample = random.sample(deduped, min(10, len(deduped)))
        for s in sample:
            src_esc = s["source_text"].replace("|", "\\|")
            tgt_esc = s["target_text"].replace("|", "\\|")
            sample_lines.append(f"| {src_esc} | {tgt_esc} | `{s['origin_type']}` (`{s['source_name']}`) |")
        sample_lines.append("")

    # Write combined JSONL
    combined_path = COMBINED_DIR / "all_dialects-eng.jsonl"
    with combined_path.open("w", encoding="utf-8") as f:
        for r in combined_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Write summary markdown
    total_all = sum(r["total"] for r in summary_rows)
    total_os = sum(r["open_source"] for r in summary_rows)
    total_syn = sum(r["llm_synthetic"] for r in summary_rows)

    md_lines = [
        "# Final Dataset Summary (`Dialect → English`)",
        "",
        f"- **Total Parallel Pairs**: **{total_all:,}** across all **11 dialects**",
        f"- **Open-Source Pairs**: **{total_os:,}**",
        f"- **Local LLM Synthetic Pairs (`qwen4-codex`)**: **{total_syn:,}**",
        f"- **Combined File**: `data/04_processed/combined/all_dialects-eng.jsonl`",
        "",
        "| # | Dialect | ISO | Total Pairs | Open-Source | LLM Synthetic | File |",
        "| :-: | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for i, r in enumerate(summary_rows, start=1):
        md_lines.append(
            f"| {i} | **{r['name']}** | `{r['iso']}` | **{r['total']:,}** | {r['open_source']:,} | {r['llm_synthetic']:,} | `{r['slug']}-eng.jsonl` |"
        )

    (STATS_DIR / "dataset_summary.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (STATS_DIR / "spot_check_samples.md").write_text("\n".join(sample_lines) + "\n", encoding="utf-8")

    print(f"Exported {total_all:,} total clean pairs across 11 dialects!")
    print(f"Summary: {STATS_DIR / 'dataset_summary.md'}")
    print(f"Samples: {STATS_DIR / 'spot_check_samples.md'}")


if __name__ == "__main__":
    main()
