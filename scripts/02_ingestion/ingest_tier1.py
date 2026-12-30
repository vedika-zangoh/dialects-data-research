#!/usr/bin/env python3
"""
Phase 3 (Tier 1 Ingestion):
Downloads lightweight, human-curated OPUS corpora (translatewiki, wikimedia, Tatoeba)
and GitHub Tulu-NMT, plus optional capped streaming from large corpora.
Standardizes all output to data/03_interim/<slug>_tier1.jsonl in x -> English schema.
"""

import io
import json
import unicodedata
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "01_raw"
INTERIM_DIR = ROOT / "data" / "03_interim"

# Lightweight OPUS Moses-format corpora (x-en)
# OPUS Moses zip URLs follow:
# https://object.pouta.csc.fi/OPUS-<corpus>/<version>/moses/<pair>.txt.zip
# We query opusapi first to get the exact download URL for each corpus.

OPUS_TARGETS = [
    {"slug": "bhojpuri_bho", "name": "Bhojpuri", "iso": "bho", "script": "Devanagari", "corpora": ["translatewiki", "wikimedia", "Tatoeba"]},
    {"slug": "magahi_mag", "name": "Magahi", "iso": "mag", "script": "Devanagari", "corpora": ["translatewiki"]},
    {"slug": "awadhi_awa", "name": "Awadhi", "iso": "awa", "script": "Devanagari", "corpora": ["translatewiki", "Tatoeba", "wikimedia"]},
    {"slug": "tulu_tcy", "name": "Tulu", "iso": "tcy", "script": "Kannada", "corpora": ["translatewiki", "wikimedia"]},
    {"slug": "rajasthani_raj", "name": "Rajasthani", "iso": "raj", "script": "Devanagari", "corpora": ["translatewiki"]},
]

MAX_PAIRS_PER_CORPUS = 10000


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return " ".join(text.strip().split())


def fetch_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": "dialects-data-research/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_opus_moses_url(corpus: str, iso: str):
    url = f"https://opus.nlpl.eu/opusapi/?corpus={corpus}&source={iso}&target=en&preprocessing=moses&version=latest"
    try:
        data = fetch_json(url)
        for c in data.get("corpora", []):
            if c.get("url", "").endswith(".txt.zip"):
                return c["url"]
    except Exception as e:
        print(f"  [WARN] OPUS API lookup failed for {corpus} ({iso}): {e}")
    return None


def download_and_parse_opus(corpus: str, iso: str, lang_name: str, script: str, max_pairs: int = MAX_PAIRS_PER_CORPUS):
    zip_url = get_opus_moses_url(corpus, iso)
    if not zip_url:
        print(f"  [SKIP] No Moses zip found for OPUS:{corpus} ({iso}-en)")
        return []

    print(f"  Downloading OPUS:{corpus} ({iso}-en) from {zip_url} ...")
    req = urllib.request.Request(zip_url, headers={"User-Agent": "dialects-data-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_bytes = resp.read()
    except Exception as e:
        print(f"  [WARN] Download failed for {zip_url}: {e}")
        return []

    records = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        names = zf.namelist()
        src_file = next((n for n in names if n.endswith(f".{iso}")), None)
        tgt_file = next((n for n in names if n.endswith(".en")), None)
        if not src_file or not tgt_file:
            print(f"  [WARN] Could not find .{iso} and .en in {names}")
            return []

        with zf.open(src_file) as sf, zf.open(tgt_file) as tf:
            for idx, (s_line, t_line) in enumerate(zip(sf, tf)):
                if len(records) >= max_pairs:
                    break
                s_txt = clean_text(s_line.decode("utf-8", errors="ignore"))
                t_txt = clean_text(t_line.decode("utf-8", errors="ignore"))
                if len(s_txt) < 2 or len(t_txt) < 2:
                    continue
                if s_txt.lower() == t_txt.lower():
                    continue
                records.append({
                    "source_text": s_txt,
                    "target_text": t_txt,
                    "source_lang": lang_name,
                    "source_lang_code": iso,
                    "target_lang": "English",
                    "target_lang_code": "eng",
                    "script": script,
                    "origin_type": "open_source",
                    "source_name": f"opus:{corpus}",
                    "original_direction": "x->en",
                    "license": "CC-BY-SA-4.0" if corpus in ("translatewiki", "wikimedia") else "CC-BY-2.0",
                })
    print(f"  -> Extracted {len(records)} clean pairs from OPUS:{corpus}")
    return records


def main():
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}

    for target in OPUS_TARGETS:
        slug = target["slug"]
        iso = target["iso"]
        name = target["name"]
        script = target["script"]
        print(f"\n=== Ingesting {name} ({iso}) ===")
        all_records = []
        for corpus in target["corpora"]:
            recs = download_and_parse_opus(corpus, iso, name, script)
            all_records.extend(recs)

        out_path = INTERIM_DIR / f"{slug}_tier1.jsonl"
        with out_path.open("w", encoding="utf-8") as f:
            for i, rec in enumerate(all_records, start=1):
                rec["id"] = f"{iso}_t1_{i:06d}"
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        summary[slug] = len(all_records)
        print(f"Saved {len(all_records)} pairs to {out_path}")

    print("\n=== Tier 1 Ingestion Summary ===")
    for slug, count in summary.items():
        print(f"  {slug}: {count} pairs")


if __name__ == "__main__":
    main()
