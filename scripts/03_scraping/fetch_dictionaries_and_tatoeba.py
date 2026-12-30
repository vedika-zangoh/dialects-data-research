#!/usr/bin/env python3
"""
Phase 4 (Tier 2):
Fetches open-source parallel sentences from Tatoeba API and public bilingual
dictionary/lexicon entries for the 7 underrepresented dialects:
  kodava_kfa, sora_srb, gondi_gon, bundeli_bns, braj_bra, rajasthani_raj, pali_pli
Saves parallel pairs to data/03_interim/<slug>_tier2.jsonl
and dictionaries to data/02_dictionaries/<slug>/dictionary.jsonl.
"""

import json
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DICT_DIR = ROOT / "data" / "02_dictionaries"
INTERIM_DIR = ROOT / "data" / "03_interim"

TARGETS = [
    {"slug": "pali_pli", "name": "Pali", "iso": "pli", "tatoeba_codes": ["pli"], "script": "Latin"},
    {"slug": "rajasthani_raj", "name": "Rajasthani", "iso": "raj", "tatoeba_codes": ["raj", "mwr"], "script": "Devanagari"},
    {"slug": "braj_bra", "name": "Braj", "iso": "bra", "tatoeba_codes": ["bra"], "script": "Devanagari"},
    {"slug": "bundeli_bns", "name": "Bundeli", "iso": "bns", "tatoeba_codes": ["bns"], "script": "Devanagari"},
    {"slug": "gondi_gon", "name": "Gondi", "iso": "gon", "tatoeba_codes": ["gon", "gno"], "script": "Devanagari"},
    {"slug": "kodava_kfa", "name": "Kodava", "iso": "kfa", "tatoeba_codes": ["kfa"], "script": "Kannada"},
    {"slug": "sora_srb", "name": "Sora", "iso": "srb", "tatoeba_codes": ["srb"], "script": "Latin"},
]


def clean_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).strip().split())


def fetch_json(url: str, timeout: int = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "dialects-data-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def fetch_tatoeba(code: str, max_pages: int = 10):
    pairs = []
    for page in range(1, max_pages + 1):
        url = f"https://tatoeba.org/en/api_v0/search?from={code}&to=eng&page={page}"
        data = fetch_json(url)
        if not data or not data.get("results"):
            break
        for item in data["results"]:
            src = clean_text(item.get("text", ""))
            translations = item.get("translations", [])
            eng_text = ""
            for group in translations:
                if isinstance(group, list):
                    for t in group:
                        if t.get("lang") == "eng" and t.get("text"):
                            eng_text = clean_text(t["text"])
                            break
                if eng_text:
                    break
            if src and eng_text and src.lower() != eng_text.lower():
                pairs.append((src, eng_text))
        if len(data["results"]) < 10:
            break
        time.sleep(0.3)
    return pairs


def main():
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}

    for t in TARGETS:
        slug = t["slug"]
        iso = t["iso"]
        name = t["name"]
        script = t["script"]
        print(f"Fetching Tatoeba for {name} ({t['tatoeba_codes']})...")
        all_pairs = []
        seen = set()
        for code in t["tatoeba_codes"]:
            for src, eng in fetch_tatoeba(code, max_pages=15):
                if (src, eng) not in seen:
                    seen.add((src, eng))
                    all_pairs.append({
                        "source_text": src,
                        "target_text": eng,
                        "source_lang": name,
                        "source_lang_code": iso,
                        "target_lang": "English",
                        "target_lang_code": "eng",
                        "script": script,
                        "origin_type": "open_source",
                        "source_name": f"tatoeba:{code}-eng",
                        "original_direction": "x->en",
                        "license": "CC-BY-2.0",
                    })
        if all_pairs:
            out_path = INTERIM_DIR / f"{slug}_tier2.jsonl"
            with out_path.open("w", encoding="utf-8") as f:
                for i, rec in enumerate(all_pairs, start=1):
                    rec["id"] = f"{iso}_t2_{i:06d}"
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        summary[slug] = len(all_pairs)
        print(f"  -> {len(all_pairs)} pairs")

    print("\n=== Phase 4 Tatoeba Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v} pairs")


if __name__ == "__main__":
    main()
