#!/usr/bin/env python3
"""
Phase 4b: Fetch standard academic bilingual lexicons from Lexibank ASJP
(Max Planck Institute for Evolutionary Anthropology, CLDF standard, CC-BY-4.0)
for all 11 target dialects.
Saves clean entries to data/02_dictionaries/<slug>/dictionary.jsonl.
"""

import csv
import io
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DICT_DIR = ROOT / "data" / "02_dictionaries"

ISO_TO_SLUG = {
    "bns": ("bundeli_bns", "Bundeli", "Devanagari"),
    "mag": ("magahi_mag", "Magahi", "Devanagari"),
    "srb": ("sora_srb", "Sora", "Odia"),
    "tcy": ("tulu_tcy", "Tulu", "Kannada"),
    "awa": ("awadhi_awa", "Awadhi", "Devanagari"),
    "bra": ("braj_bra", "Braj", "Devanagari"),
    "gon": ("gondi_gon", "Gondi", "Devanagari"),
    "gno": ("gondi_gon", "Gondi", "Devanagari"),
    "esg": ("gondi_gon", "Gondi", "Devanagari"),
    "wsg": ("gondi_gon", "Gondi", "Devanagari"),
    "raj": ("rajasthani_raj", "Rajasthani", "Devanagari"),
    "mwr": ("rajasthani_raj", "Rajasthani", "Devanagari"),
    "mtr": ("rajasthani_raj", "Rajasthani", "Devanagari"),
    "dhd": ("rajasthani_raj", "Rajasthani", "Devanagari"),
    "rwr": ("rajasthani_raj", "Rajasthani", "Devanagari"),
    "bho": ("bhojpuri_bho", "Bhojpuri", "Devanagari"),
    "kfa": ("kodava_kfa", "Kodava", "Kannada"),
    "pli": ("pali_pli", "Pali", "Devanagari"),
}

BASE = "https://raw.githubusercontent.com/lexibank/asjp/master/cldf"


def fetch_csv_stream(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "dialects-data-research/1.0"})
    resp = urllib.request.urlopen(req, timeout=120)
    return csv.DictReader(io.TextIOWrapper(resp, encoding="utf-8", errors="ignore"))


def main():
    print("Fetching Lexibank ASJP languages.csv ...")
    matched_lang_ids = {}
    for row in fetch_csv_stream(f"{BASE}/languages.csv"):
        iso = (row.get("ISO639P3code") or "").strip().lower()
        name = (row.get("Name") or "").strip()
        if iso in ISO_TO_SLUG:
            matched_lang_ids[row["ID"]] = (iso, name)

    print(f"Matched {len(matched_lang_ids)} ASJP language entries across target dialects.")

    print("Fetching Lexibank ASJP parameters.csv (English concepts) ...")
    param_to_eng = {}
    for p in fetch_csv_stream(f"{BASE}/parameters.csv"):
        param_to_eng[p["ID"]] = (p.get("Name") or p.get("Concepticon_Gloss") or "").strip()

    print("Streaming Lexibank ASJP forms.csv ...")
    by_slug = defaultdict(list)
    seen = defaultdict(set)
    for row in fetch_csv_stream(f"{BASE}/forms.csv"):
        lid = row.get("Language_ID")
        if lid not in matched_lang_ids:
            continue
        iso, asjp_name = matched_lang_ids[lid]
        slug, lang_name, target_script = ISO_TO_SLUG[iso]
        word = (row.get("Form") or row.get("Value") or "").strip()
        eng = param_to_eng.get(row.get("Parameter_ID", ""), "")
        if not word or not eng:
            continue
        key = (word.lower(), eng.lower())
        if key in seen[slug]:
            continue
        seen[slug].add(key)
        by_slug[slug].append({
            "word_dialect_asjp": word,
            "word_english": eng,
            "dialect": lang_name,
            "iso_639_3": iso,
            "target_script": target_script,
            "source_name": f"lexibank:asjp ({asjp_name})",
            "license": "CC-BY-4.0",
        })

    print("\n=== Standard Dictionary Summary (Lexibank ASJP) ===")
    total = 0
    for slug in sorted(by_slug.keys()):
        entries = by_slug[slug]
        out_dir = DICT_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "dictionary.jsonl"
        with out_path.open("w", encoding="utf-8") as f:
            for e in entries:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        total += len(entries)
        print(f"  {slug}: {len(entries)} entries -> {out_path}")
    print(f"Total dictionary entries saved: {total}")


if __name__ == "__main__":
    main()
