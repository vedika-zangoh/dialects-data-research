# Open-Source Data Discovery Audit (Phase 2)

Curated audit of **NEW** open-source parallel corpora, dictionaries, and scraping targets for all **11 dialects**, explicitly excluding the 32 sources already explored by the team (see `configs/excluded_sources.yaml`).

> **Note on HF False Positives**: Automated keyword search on Hugging Face returned unrelated datasets for several short codes (`bns` = Indian legal BNS, `srb` = Open-Sora / SRBench, `tulu` = AllenAI Tulu-3 LLM SFT, `gno`/`esg` = Genomics/ESG, `kfa` = KFAC, `pli` = Pliny). These have been filtered out below.

---

## Summary & Recommended Action Plan (New Sources Only)

| Dialect | ISO | Best **NEW** Tier 1 Sources (Open-Source) | Best **NEW** Tier 2 Sources (Dict/Scrape) | Needs Tier 3 (Local LLM)? |
| :--- | :---: | :--- | :--- | :---: |
| **Bhojpuri** | `bho` | **OPUS**: `NLLB` (2.43M), `translatewiki` (2.9k), `wikimedia` (2.0k), `Tatoeba` (42); HF `kumarmanishiiit/bhojpuri` | Optional | No (abundant) |
| **Magahi** | `mag` | **OPUS**: `NLLB` (2.22M), `translatewiki` (5.5k); HF `Rutts07/mgap-mag_Deva` | Optional | No (abundant) |
| **Awadhi** | `awa` | **OPUS**: `NLLB` (2.20M), `translatewiki` (5.7k), `Tatoeba` (279), `wikimedia` (61); HF `kumarmanishiiit/awadhibhojpuri` | Optional | No (abundant) |
| **Tulu** | `tcy` | **OPUS**: `translatewiki` (7.5k), `wikimedia` (981); **GitHub**: `manunarayanan/Tulu-NMT` (~1.3k FLORES-derived) | Glosbe Tulu–English | Optional |
| **Kodava** | `kfa` | **Kodavāme** (`kodavame.com`) open parallel corpus | **Kodavāme** (~14,000-word Kodava–English dictionary) | Yes (grounded on Kodavāme dict) |
| **Sora** | `srb` | Very scarce | **Sora Living Dictionary** (`livingdictionaries.app`), SIL Sora–English lexicon | **Yes** (dictionary-grounded) |
| **Gondi** | `gon` | CGNet Swara / Indic NLP Catalog Hindi–Gondi (pivotable via Hindi → English) | Glosbe / Webonary Gondi–English dictionaries | **Yes** (dictionary-grounded) |
| **Bundeli** | `bns` | Very scarce outside Google SMOL / Karya (already explored) | Glosbe Bundeli–English, public Bundeli glossaries | **Yes** (dictionary-grounded) |
| **Braj** | `bra` | BhashaVerse ecosystem; very scarce outside Karya / SMOL | Glosbe Braj–English, public Braj glossaries | **Yes** (dictionary-grounded) |
| **Rajasthani** | `raj` | **OPUS**: `translatewiki` (38); BhashaVerse / Marwari (`mwr`) resources | Glosbe Rajasthani/Marwari–English | **Yes** (dictionary-grounded) |
| **Pali** | `pli` | **OPUS / Helsinki-NLP** Pali–English, **Tatoeba** Pali | Glosbe Pali–English (outside SuttaCentral / DPD) | Optional |

---

## Overlap Check Against `configs/excluded_sources.yaml`

The following sources surfaced during research but were **skipped** because the team already explored them:
- `google/smol` (Google SMOL / GATITOS)
- `google/IndicGenBench_*` / `FLORES-IN`
- `ai4bharat/BPCC`
- `1rsh/*-karya` (Karya)
- SuttaCentral Bilara, Digital Pāḷi Dictionary, English Wiktionary / Kaikki, Wikisource, Project Gutenberg

---

## Next Step: Phase 3 (Tier 1 Ingestion)

Start by ingesting the highest-yield **NEW** open-source datasets:
1. **OPUS** (`translatewiki`, `wikimedia`, `Tatoeba`, and sampled/filtered `NLLB`) for `bho`, `mag`, `awa`, `tcy`, `raj`, `pli`.
2. **GitHub `manunarayanan/Tulu-NMT`** for `tcy`.
3. Standardize all ingested pairs directly into `data/03_interim/` in our unified `x → English` schema.
