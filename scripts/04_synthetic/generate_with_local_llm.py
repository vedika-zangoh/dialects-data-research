#!/usr/bin/env python3
"""
Phase 5 (Tier 3: Local LLM Synthetic Data Generation):
Calls the local SGLang OpenAI-compatible endpoint (http://192.168.50.12:8009/v1, model: qwen4-codex)
to generate diverse English -> Dialect (x) parallel sentences for low-resource dialects,
then reverses them to Dialect (x) -> English in our unified JSONL schema.

Outputs: data/03_interim/<slug>_tier3_synthetic.jsonl
"""

import argparse
import json
import sys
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
    {"slug": "bundeli_bns", "name": "Bundeli", "iso": "bns", "script": "Devanagari", "script_hint": "Devanagari script"},
    {"slug": "braj_bra", "name": "Braj", "iso": "bra", "script": "Devanagari", "script_hint": "Devanagari script (Braj Bhasha)"},
    {"slug": "rajasthani_raj", "name": "Rajasthani", "iso": "raj", "script": "Devanagari", "script_hint": "Devanagari script (Rajasthani / Marwari)"},
    {"slug": "gondi_gon", "name": "Gondi", "iso": "gon", "script": "Devanagari", "script_hint": "Devanagari script (Gondi)"},
    {"slug": "kodava_kfa", "name": "Kodava", "iso": "kfa", "script": "Kannada", "script_hint": "Kannada script (Kodava Takk)"},
    {"slug": "sora_srb", "name": "Sora", "iso": "srb", "script": "Odia", "script_hint": "Odia script (ଓଡ଼ିଆ) ONLY, no Latin letters"},
    {"slug": "pali_pli", "name": "Pali", "iso": "pli", "script": "Devanagari", "script_hint": "Devanagari script (देवनागरी) ONLY, no Latin/IAST letters"},
]

DOMAINS = [
    "daily greetings and polite conversation",
    "family, relationships, and home life",
    "food, cooking, and local market shopping",
    "weather, seasons, nature, and farming",
    "travel, directions, and village/town life",
    "health, body, and well-being",
    "work, education, and learning",
    "time, numbers, days, and planning",
    "emotions, opinions, and advice",
    "short proverbs, stories, and cultural expressions",
]


def clean_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(text)).strip().split())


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
    # Strip markdown fences if present
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        if content.endswith("```"):
            content = content.rsplit("```", 1)[0]
    return json.loads(content.strip())


def generate_for_dialect(d: dict, pairs_per_domain: int = 25):
    slug = d["slug"]
    iso = d["iso"]
    name = d["name"]
    script = d["script"]
    script_hint = d["script_hint"]

    records = []
    seen = set()

    for domain in DOMAINS:
        prompt = (
            f"Generate {pairs_per_domain} natural, diverse, authentic English sentences and their accurate "
            f"translations into {name} ({script_hint}) on the topic of: {domain}.\n"
            f"Rules:\n"
            f"1. Use authentic {name} vocabulary and grammar (not generic Standard Hindi/Kannada).\n"
            f"2. Write the {name} translation strictly in {script_hint}. Do NOT include parenthetical transliterations, romanizations, or explanations.\n"
            f"3. Vary sentence length (short phrases, questions, statements).\n"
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
                        "source_name": f"local_llm:{MODEL}",
                        "original_direction": "en->x",
                        "license": "synthetic",
                    })
                    added += 1
                print(f"  [{name}] {domain}: +{added} pairs (total: {len(records)})", flush=True)
                break
            except Exception as e:
                print(f"  [WARN] {name} / {domain} attempt {attempt + 1} failed: {e}", flush=True)
                time.sleep(2)

    out_path = INTERIM_DIR / f"{slug}_tier3_synthetic.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for i, rec in enumerate(records, start=1):
            rec["id"] = f"{iso}_t3_{i:06d}"
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} synthetic pairs to {out_path}", flush=True)
    return len(records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs-per-domain", type=int, default=25, help="Pairs per domain (10 domains => 250/dialect)")
    parser.add_argument("--dialects", nargs="*", help="Optional subset of slugs to generate")
    args = parser.parse_args()

    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    targets = LOW_RESOURCE_DIALECTS
    if args.dialects:
        targets = [d for d in LOW_RESOURCE_DIALECTS if d["slug"] in args.dialects]

    summary = {}
    for d in targets:
        print(f"\n=== Generating synthetic pairs for {d['name']} ({d['iso']}) ===", flush=True)
        summary[d["slug"]] = generate_for_dialect(d, pairs_per_domain=args.pairs_per_domain)

    print("\n=== Tier 3 Synthetic Generation Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v} pairs")


if __name__ == "__main__":
    main()
