# Dialects Data Research — Master Execution Plan

## 1. Objective & Scope

Build a clean, well-documented, parallel translation dataset for **11 Indian & classical dialects/languages** mapped to **English**:

- **Final Direction**: `Dialect (x) → English (en)`
  - `source_text`: Dialect text (`x`)
  - `target_text`: English text (`en`)
  - Any data collected or generated in `English → x` order will be standardized and reversed to `x → English` (with `original_direction` tracked in metadata).
- **Target Dialects (11 total)**:
  1. **Bundeli** (`bns`) — Indo-Aryan | Devanagari
  2. **Magahi** (`mag`) — Indo-Aryan | Devanagari
  3. **Sora** (`srb`) — Austroasiatic (Munda) | Sorang Sompeng / Odia / Latin / Telugu
  4. **Tulu** (`tcy`) — Dravidian | Kannada / Tigalari / Latin
  5. **Awadhi** (`awa`) — Indo-Aryan | Devanagari
  6. **Braj** (`bra`) — Indo-Aryan | Devanagari
  7. **Gondi** (`gon`) — Dravidian | Devanagari / Telugu / Gondi scripts
  8. **Rajasthani** (`raj`) — Indo-Aryan (macrolanguage: Marwari, Mewari, etc.) | Devanagari
  9. **Bhojpuri** (`bho`) — Indo-Aryan | Devanagari
  10. **Kodava** (`kfa`) — Dravidian | Kannada / Latin
  11. **Pali** (`pli`) — Indo-Aryan (Classical) | Devanagari / Latin (IAST) / Sinhala / Thai

---

## 2. Repository Structure & Naming Conventions

### 2.1 Directory Layout

Follows standard ML/NLP data engineering conventions (immutable raw data, numbered pipeline stages, separated configs/scripts/docs):

```text
dialects-data-research/
├── PLAN.md                          # This master technical & execution plan
├── PLAN_EXPLAINED.md                # Plain-language guide to the plan
├── README.md                        # Project overview, setup, and final dataset card
├── requirements.txt                 # Pinned Python dependencies
├── .gitignore                       # Ignores venvs, caches, temp files, OS artifacts
├── configs/
│   ├── dialects.yaml                # Master registry: 11 dialects, ISO codes, scripts, sources
│   └── llm_generation.yaml          # Local LLM config (model, prompts, batching, params)
├── docs/
│   ├── research_audit.md            # Availability audit across HF, OPUS, AI4Bharat, GitHub, etc.
│   ├── data_schema.md               # Strict schema specification & field definitions
│   └── quality_guidelines.md        # Cleaning, normalization, deduplication, and QA rules
├── data/
│   ├── 01_raw/                      # Immutable raw downloads & raw scrapes (never edited in-place)
│   │   ├── awadhi_awa/
│   │   ├── bhojpuri_bho/
│   │   ├── braj_bra/
│   │   ├── bundeli_bns/
│   │   ├── gondi_gon/
│   │   ├── kodava_kfa/
│   │   ├── magahi_mag/
│   │   ├── pali_pli/
│   │   ├── rajasthani_raj/
│   │   ├── sora_srb/
│   │   └── tulu_tcy/
│   ├── 02_dictionaries/             # Cleaned bilingual lexicons/glossaries per dialect
│   ├── 03_interim/                  # Parsed, normalized, and synthetic intermediate pairs
│   └── 04_processed/                # Final clean, deduplicated, unified deliverables
│       ├── by_dialect/              # One file per dialect: <dialect>_<iso>-eng.jsonl
│       ├── combined/                # Merged dataset: all_dialects-eng.jsonl & .parquet
│       └── stats/                   # Row counts, coverage reports, sample QA sheets
├── scripts/
│   ├── 01_discovery/                # Automated search across HF Hub, OPUS, Tatoeba, GitHub
│   ├── 02_ingestion/                # Download & standardize open-source datasets
│   ├── 03_scraping/                 # Ethical, rate-limited scrapers for public parallel/dict sites
│   ├── 04_synthetic/                # Dictionary-grounded local LLM data generation pipeline
│   ├── 05_processing/               # Normalization, direction reversal, filtering, deduplication
│   └── 06_validation/               # Schema checks, quality metrics, human spot-check exports
└── logs/                            # Execution, scraping, and LLM generation logs
```

### 2.2 Naming Conventions

- **Folders**: `lowercase_snake_case`. Pipeline stages use zero-padded numeric prefixes (`01_raw`, `02_dictionaries`, `03_interim`, `04_processed`) so execution order is immediately obvious.
- **Dialect Folders**: `<dialect_name>_<iso639_3>` (e.g., `bundeli_bns/`, `kodava_kfa/`).
- **Processed Dataset Files**: `<dialect_name>_<iso639_3>-eng.jsonl` (e.g., `bhojpuri_bho-eng.jsonl`).
- **Scripts**: `snake_case.py` with verb-first names (e.g., `fetch_hf_datasets.py`, `scrape_tulu_dict.py`, `generate_from_dict.py`, `merge_and_dedupe.py`).
- **Configs & Docs**: `snake_case.yaml` / `snake_case.md` (except root-level standard files `README.md`, `PLAN.md`, `PLAN_EXPLAINED.md`).

---

## 3. Unified Data Schema

All processed files will use **JSON Lines (`.jsonl`)** as the primary human-inspectable format, plus **Apache Parquet (`.parquet`)** for fast loading in Hugging Face `datasets` / pandas.

```json
{
  "id": "bns_000001",
  "source_text": "तुम्हार नाम का आय?",
  "target_text": "What is your name?",
  "source_lang": "Bundeli",
  "source_lang_code": "bns",
  "target_lang": "English",
  "target_lang_code": "eng",
  "script": "Devanagari",
  "origin_type": "open_source",
  "source_name": "hf:example/bundeli-en",
  "original_direction": "en->x",
  "license": "CC-BY-4.0"
}
```

- `origin_type` allowed values: `"open_source"` | `"scraped"` | `"dictionary"` | `"llm_synthetic"`
- `original_direction` allowed values: `"x->en"` | `"en->x"`

---

## 4. Three-Tier Data Sourcing Strategy

Each dialect will be evaluated and populated using a prioritized 3-tier funnel:

### Tier 1: Open-Source Datasets (Highest Priority)
Search and ingest existing parallel corpora from:
- **Hugging Face Hub** (NLLB/FLORES, AI4Bharat / BPCC / Samanantar / IndicCorp extensions, community datasets)
- **OPUS** (Tatoeba, Wikimedia, Bible/JW300-free open corpora, QED, etc.)
- **GitHub / Academic Repositories** (IITs, IIIT-H, ACL/LREC Indian low-resource NLP papers)
- **Expected Resource Tiers**:
  - *Higher availability*: Bhojpuri (`bho`), Awadhi (`awa`), Magahi (`mag`), Rajasthani (`raj`), Pali (`pli`), Tulu (`tcy`)
  - *Moderate/Low availability*: Braj (`bra`), Bundeli (`bns`), Gondi (`gon`)
  - *Very Low availability*: Sora (`srb`), Kodava (`kfa`)

### Tier 2: Ethical Web Scraping (Where Tier 1 is Scarce)
- Target publicly accessible bilingual dictionaries, phrasebooks, Wikisource/Wiktionary, and open linguistic portals.
- Strictly respect `robots.txt`, rate limits, attribution, and licensing.
- Store raw scraped responses in `data/01_raw/<dialect>/` and extracted lexicons in `data/02_dictionaries/<dialect>/`.

### Tier 3: Dictionary-Grounded Local LLM Synthesis (For Low-Resource Gaps)
- For dialects with scarce parallel sentences, use curated bilingual dictionaries (`data/02_dictionaries/`) as grounding.
- Run a **local LLM** (e.g., via **Ollama** or **llama.cpp** using strong multilingual open-weights models such as Qwen2.5 / Gemma / Llama 3.x) to:
  1. Generate diverse, natural English sentences using dictionary concepts, paired with grounded dialect translations (`English → x`).
  2. Apply back-translation / lexical-coverage checks to verify dictionary words are used accurately.
  3. Reverse to `x → English` and tag clearly with `"origin_type": "llm_synthetic"`.

---

## 5. Phased Execution Roadmap

We will work in **6 clean, reviewable phases**:

| Phase | Name | Key Deliverables |
| :--- | :--- | :--- |
| **Phase 1** | **Project Scaffolding & Configs** | Create folder structure, `.gitignore`, `requirements.txt`, `configs/dialects.yaml`, `docs/data_schema.md`, and `README.md`. |
| **Phase 2** | **Open-Source Discovery & Audit** | Search HF, OPUS, Tatoeba, AI4Bharat, GitHub for all 11 dialects. Produce `docs/research_audit.md` classifying each dialect's available data & gaps. |
| **Phase 3** | **Tier 1 Ingestion (Open-Source)** | Download and standardize all viable open-source datasets into `01_raw/` and `03_interim/`. |
| **Phase 4** | **Tier 2 Scraping & Dictionary Curation** | Scrape public dictionaries/parallel texts for underrepresented dialects; build clean lexicons in `02_dictionaries/`. |
| **Phase 5** | **Tier 3 Local LLM Synthesis** | Set up local LLM pipeline (`04_synthetic/`), generate dictionary-grounded `en → x` pairs for low-resource dialects, and filter low-quality outputs. |
| **Phase 6** | **Cleaning, Reversal, Validation & Delivery** | Normalize Unicode, reverse all `en → x` to `x → en`, deduplicate, run schema/QA validation, export `04_processed/` (JSONL + Parquet + stats report). |

---

## 6. Quality Assurance & Best Practices

1. **Unicode Normalization**: Apply NFC normalization to all Indic/Latin scripts; strip zero-width garbage and HTML artifacts.
2. **Exact & Near Deduplication**: Remove duplicate `(source_text, target_text)` pairs across sources.
3. **Length & Ratio Filtering**: Flag/remove empty strings, untranslated copies (`source_text == target_text`), and extreme length-ratio outliers.
4. **Provenance Tracking**: Every single row retains its exact `origin_type`, `source_name`, and `license` so downstream consumers can filter (e.g., real-only vs. real + synthetic).
5. **Human Spot-Check**: Export a small random sample (e.g., 25–50 pairs per dialect) in `data/04_processed/stats/` for quick manual review before final handoff.

---

## 7. Decisions to Confirm Before Phase 1

Before we start building, please confirm (or adjust) any preferences:
1. **Target row count per dialect**: Do you have a minimum target (e.g., 1,000 / 5,000 / 10,000 pairs per dialect), or "collect as much high-quality data as possible"?
2. **Local LLM setup**: Do you already have **Ollama** (or another local LLM runtime) installed on this Mac, and how much RAM/GPU headroom do we have?
3. **Script preference**: For multi-script dialects (e.g., Tulu in Kannada vs. Latin, Pali in Devanagari vs. Latin IAST), should we keep their native/primary script as-is and tag the `script` column? (Recommended: Yes.)
