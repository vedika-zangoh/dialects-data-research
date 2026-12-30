#!/usr/bin/env python3
"""
Phase 5 (Tier 3: Dictionary-Grounded Local LLM Synthetic Data Generation):
Loads verified bilingual lexicon entries from data/02_dictionaries/<slug>/dictionary.jsonl
(Lexibank ASJP, CC-BY-4.0) and calls the local SGLang OpenAI-compatible endpoint
(http://192.168.50.12:8009/v1, model: qwen4-codex) to generate natural
English -> Dialect (x) parallel sentences grounded in those dictionary entries,
then reverses them to Dialect (x) -> English in our unified JSONL schema.

Outputs: data/03_interim/<slug>_tier3_dict_grounded.jsonl
"""

import argparse
import json
import time
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DICT_DIR = ROOT / "data" / "02_dictionaries"
INTERIM_DIR = ROOT / "data" / "03_interim"

BASE_URL = "http://192.168.50.12:8009/v1/chat/completions"
MODEL = "qwen4-codex"

LOW_RESOURCE_DIALECTS = [
    {"slug": "bundeli_bns", "name": "Bundeli", "iso": "bns", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin letters"},
    {"slug": "braj_bra", "name": "Braj", "iso": "bra", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin letters"},
    {"slug": "rajasthani_raj", "name": "Rajasthani", "iso": "raj", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin letters"},
    {"slug": "gondi_gon", "name": "Gondi", "iso": "gon", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin letters"},
    {"slug": "kodava_kfa", "name": "Kodava", "iso": "kfa", "script": "Kannada", "script_hint": "Kannada script (ಕನ್ನಡ) ONLY, no Latin letters"},
    {"slug": "sora_srb", "name": "Sora", "iso": "srb", "script": "Odia", "script_hint": "Odia script (ଓଡ଼ିଆ) ONLY, no Latin letters"},
    {"slug": "pali_pli", "name": "Pali", "iso": "pli", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin/IAST letters"},
]


def clean_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(text)).strip().split())


def load_dictionary(slug: str):
    path = DICT_DIR / slug / "dictionary.jsonl"
    if not path.exists():
        return []
    entries = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def call_llm(prompt: str, temperature: float = 0.4, max_tokens: int = 2048):
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert Indian linguist and translator. "
                    "Always respond with a valid JSON array of objects, each having keys "
                    "\"english\" and \"dialect\". Do not include markdown fences or extra commentary."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE_URL,
        data=data,
        headers={"Content-Type": "application/json", "Authorization": "Bearer EMPTY"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    content = res["choices"][0]["message"]["content"].strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        if content.endswith("```"):
            content = content.rsplit("```", 1)[0]
    return json.loads(content.strip())


def generate_grounded_for_dialect(d: dict, batch_size: int = 12, max_batches: int = 8, pairs_per_batch: int = 20):
    slug = d["slug"]
    iso = d["iso"]
    name = d["name"]
    script = d["script"]
    script_hint = d["script_hint"]

    dict_entries = load_dictionary(slug)
    if not dict_entries:
        print(f"  [SKIP] No dictionary found for {slug}", flush=True)
        return 0

    # Chunk dictionary entries into batches
    batches = [dict_entries[i:i + batch_size] for i in range(0, len(dict_entries), batch_size)][:max_batches]
    records = []
    seen = set()

    for b_idx, batch in enumerate(batches, start=1):
        glossary_lines = "\n".join(
            f"- {e['word_english']} -> phonetic/ASJP form: {e.get('word_dialect_asjp', e.get('word_dialect', ''))}"
            for e in batch
        )
        prompt = (
            f"Using the following verified {name} dictionary entries (from Lexibank ASJP), "
            f"generate {pairs_per_batch} natural, diverse, everyday English sentences and their accurate "
            f"{name} translations that incorporate these concepts and vocabulary:\n\n"
            f"{glossary_lines}\n\n"
            f"Rules:\n"
            f"1. Use authentic {name} vocabulary and grammar grounded in the glossary above.\n"
            f"2. Write the {name} translation strictly in {script_hint}. Do NOT include parenthetical transliterations or explanations.\n"
            f"3. Vary sentence length (short phrases, questions, everyday statements).\n"
            f"4. Return ONLY a JSON array of objects: [{{\"english\": \"...\", \"dialect\": \"...\"}}, ...]"
        )
        for attempt in range(3):
            try:
                items = call_llm(prompt)
                added = 0
                for item in items:
                    eng = clean_text(item.get("english", ""))
                    dia = clean_text(item.get("dialect", ""))
                    if len(eng) < 3 or len(dia) < 2 or eng.lower() == dia.lower():
                        continue
                    if (dia, eng) in seen:
                        continue
                    seen.add((dia, eng))
                    # Reverse en->x to x->en as required
                    records.append({
                        "source_text": dia,
                        "target_text": eng,
                        "source_lang": name,
                        "source_lang_code": iso,
                        "target_lang": "English",
                        "target_lang_code": "eng",
                        "script": script,
                        "origin_type": "llm_synthetic",
                        "source_name": f"local_llm:{MODEL}+lexibank:asjp",
                        "original_direction": "en->x",
                        "license": "synthetic",
                    })
                    added += 1
                print(f"  [{name}] batch {b_idx}/{len(batches)}: +{added} pairs (total: {len(records)})", flush=True)
                break
            except Exception as e:
                print(f"  [WARN] {name} batch {b_idx} attempt {attempt + 1} failed: {e}", flush=True)
                time.sleep(2)

    out_path = INTERIM_DIR / f"{slug}_tier3_dict_grounded.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for i, rec in enumerate(records, start=1):
            rec["id"] = f"{iso}_t3d_{i:06d}"
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} dictionary-grounded pairs to {out_path}", flush=True)
    return len(records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=12)
    parser.add_argument("--max-batches", type=int, default=5, help="Up to 5 batches x 20 pairs = ~100 dict-grounded pairs/dialect")
    parser.add_argument("--pairs-per-batch", type=int, default=20)
    parser.add_argument("--dialects", nargs="*", help="Optional subset of slugs")
    args = parser.parse_args()

    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    targets = LOW_RESOURCE_DIALECTS
    if args.dialects:
        targets = [d for d in LOW_RESOURCE_DIALECTS if d["slug"] in args.dialects]

    summary = {}
    for d in targets:
        print(f"\n=== Dictionary-grounded generation for {d['name']} ({d['iso']}) ===", flush=True)
        summary[d["slug"]] = generate_grounded_for_dialect(
            d,
            batch_size=args.batch_size,
            max_batches=args.max_batches,
            pairs_per_batch=args.pairs_per_batch,
        )

    print("\n=== Dictionary-Grounded Generation Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v} pairs")


if __name__ == "__main__":
    main()
