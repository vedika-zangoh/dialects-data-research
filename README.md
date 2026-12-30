# Dialects Data Research

Parallel translation dataset research, collection, and curation for **11 Indian & classical dialects/languages** mapped to **English** (`Dialect (x) → English`).

## Target Dialects

| # | Dialect | ISO 639-3 | Language Family | Primary Script(s) |
| :-: | :--- | :---: | :--- | :--- |
| 1 | Bundeli | `bns` | Indo-Aryan | Devanagari |
| 2 | Magahi | `mag` | Indo-Aryan | Devanagari |
| 3 | Sora | `srb` | Austroasiatic (Munda) | Sorang Sompeng, Odia, Latin, Telugu |
| 4 | Tulu | `tcy` | Dravidian | Kannada, Tigalari, Latin |
| 5 | Awadhi | `awa` | Indo-Aryan | Devanagari |
| 6 | Braj | `bra` | Indo-Aryan | Devanagari |
| 7 | Gondi | `gon` | Dravidian | Devanagari, Telugu, Gondi |
| 8 | Rajasthani | `raj` | Indo-Aryan | Devanagari |
| 9 | Bhojpuri | `bho` | Indo-Aryan | Devanagari |
| 10 | Kodava | `kfa` | Dravidian | Kannada, Latin |
| 11 | Pali | `pli` | Indo-Aryan (Classical) | Devanagari, Latin (IAST), Sinhala, Thai |

## Project Structure

See [PLAN.md](PLAN.md) for the full technical architecture and [PLAN_EXPLAINED.md](PLAN_EXPLAINED.md) for a plain-language overview.

- `configs/` — Dialect registry and local LLM generation configs
- `docs/` — Research audit, data schema, and quality guidelines
- `data/01_raw/` — Immutable raw downloads & scrapes
- `data/02_dictionaries/` — Cleaned bilingual lexicons per dialect
- `data/03_interim/` — Parsed, normalized, and synthetic intermediate pairs
- `data/04_processed/` — Final clean `x → English` datasets (`.jsonl`, `.parquet`, and stats)
- `scripts/` — Numbered pipeline scripts (`01_discovery` through `06_validation`)

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
