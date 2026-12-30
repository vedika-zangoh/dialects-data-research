#!/usr/bin/env python3
"""
Phase 2 Discovery Script:
Queries Hugging Face Hub API and OPUS API for all 11 target dialects
defined in configs/dialects.yaml and writes a structured audit report
to logs/discovery_audit.json and docs/research_audit.md.
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = ROOT / "logs"
DOCS_DIR = ROOT / "docs"

DIALECTS = [
    {"name": "Bundeli", "slug": "bundeli_bns", "iso": "bns", "queries": ["bundeli", "bns"]},
    {"name": "Magahi", "slug": "magahi_mag", "iso": "mag", "queries": ["magahi", "mag_Deva"]},
    {"name": "Sora", "slug": "sora_srb", "iso": "srb", "queries": ["sora language", "srb", "savara"]},
    {"name": "Tulu", "slug": "tulu_tcy", "iso": "tcy", "queries": ["tulu", "tcy"]},
    {"name": "Awadhi", "slug": "awadhi_awa", "iso": "awa", "queries": ["awadhi", "awa_Deva"]},
    {"name": "Braj", "slug": "braj_bra", "iso": "bra", "queries": ["braj", "braj bhasha"]},
    {"name": "Gondi", "slug": "gondi_gon", "iso": "gon", "queries": ["gondi", "gno", "esg", "wsg"]},
    {"name": "Rajasthani", "slug": "rajasthani_raj", "iso": "raj", "queries": ["rajasthani", "marwari", "mwr"]},
    {"name": "Bhojpuri", "slug": "bhojpuri_bho", "iso": "bho", "queries": ["bhojpuri", "bho_Deva"]},
    {"name": "Kodava", "slug": "kodava_kfa", "iso": "kfa", "queries": ["kodava", "kodagu", "kfa"]},
    {"name": "Pali", "slug": "pali_pli", "iso": "pli", "queries": ["pali", "pli", "pali english"]},
]


def fetch_json(url: str, timeout: int = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "dialects-data-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"_error": str(e)}


def search_hf(query: str, limit: int = 10):
    encoded = urllib.parse.quote(query)
    url = f"https://huggingface.co/api/datasets?search={encoded}&sort=downloads&direction=-1&limit={limit}"
    data = fetch_json(url)
    if isinstance(data, dict) and "_error" in data:
        return []
    results = []
    for item in data:
        results.append({
            "id": item.get("id"),
            "downloads": item.get("downloads", 0),
            "likes": item.get("likes", 0),
            "tags": item.get("tags", [])[:8],
        })
    return results


def search_opus(iso_code: str):
    # Query OPUS for iso <-> en
    url = f"https://opus.nlpl.eu/opusapi/?source={iso_code}&target=en&preprocessing=moses&version=latest"
    data = fetch_json(url)
    if isinstance(data, dict) and "corpora" in data:
        corpora = []
        seen = set()
        for c in data["corpora"]:
            name = c.get("corpus")
            if name and name not in seen:
                seen.add(name)
                corpora.append({
                    "corpus": name,
                    "alignment_pairs": c.get("alignment_pairs", 0),
                    "source_tokens": c.get("source_tokens", 0),
                })
        return corpora
    return []


def main():
    audit = {}
    for d in DIALECTS:
        print(f"Auditing {d['name']} ({d['iso']})...")
        hf_seen = {}
        for q in d["queries"]:
            for ds in search_hf(q, limit=8):
                ds_id = ds["id"]
                if ds_id and ds_id not in hf_seen:
                    hf_seen[ds_id] = ds
        # Sort HF hits by downloads desc
        hf_hits = sorted(hf_seen.values(), key=lambda x: x["downloads"], reverse=True)[:10]
        opus_hits = search_opus(d["iso"])
        audit[d["slug"]] = {
            "name": d["name"],
            "iso": d["iso"],
            "hf_hits": hf_hits,
            "opus_hits": opus_hits,
        }

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    out_json = LOGS_DIR / "discovery_audit.json"
    out_json.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved raw audit to {out_json}")

    # Generate concise markdown summary
    lines = [
        "# Open-Source Data Discovery Audit (Phase 2)",
        "",
        "Automated scan of **Hugging Face Hub** and **OPUS** for all 11 target dialects.",
        "",
        "## Summary Table",
        "",
        "| Dialect | ISO | Top HF Hits (count) | OPUS Corpora (count) | Recommended Strategy |",
        "| :--- | :---: | :---: | :---: | :--- |",
    ]
    for slug, info in audit.items():
        hf_n = len(info["hf_hits"])
        opus_n = len(info["opus_hits"])
        if opus_n > 0 or hf_n >= 5:
            strat = "Tier 1 (Open-Source) + verify quality"
        elif hf_n > 0:
            strat = "Tier 1 + Tier 2 (Scrape) + Tier 3 (LLM)"
        else:
            strat = "Tier 2 (Scrape/Dict) + Tier 3 (Local LLM)"
        lines.append(f"| {info['name']} | `{info['iso']}` | {hf_n} | {opus_n} | {strat} |")

    lines.append("")
    lines.append("## Detailed Findings per Dialect")
    lines.append("")
    for slug, info in audit.items():
        lines.append(f"### {info['name']} (`{info['iso']}`)")
        if info["hf_hits"]:
            lines.append("**Hugging Face Datasets:**")
            for h in info["hf_hits"][:6]:
                lines.append(f"- `{h['id']}` (downloads: {h['downloads']}, likes: {h['likes']})")
        else:
            lines.append("- **Hugging Face Datasets:** None found via direct keyword search.")

        if info["opus_hits"]:
            lines.append("**OPUS Parallel Corpora (`x-en`):**")
            for o in info["opus_hits"][:6]:
                lines.append(f"- `{o['corpus']}` (pairs: {o['alignment_pairs']})")
        else:
            lines.append("- **OPUS Parallel Corpora:** None found.")
        lines.append("")

    out_md = DOCS_DIR / "research_audit.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved markdown audit to {out_md}")


if __name__ == "__main__":
    main()
