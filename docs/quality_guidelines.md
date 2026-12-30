# Quality Assurance & Cleaning Guidelines

Every record entering `data/04_processed/` must pass the following checks:

## 1. Text Normalization
- Apply Unicode **NFC** normalization to both `source_text` and `target_text`.
- Strip leading/trailing whitespace and collapse internal runs of multiple spaces/tabs into a single space.
- Remove HTML tags, control characters, and stray zero-width formatting artifacts (while preserving valid Indic ZWJ/ZWNJ where linguistically required).

## 2. Direction Standardization
- Final `source_text` is **always** the dialect (`x`) and `target_text` is **always** English (`eng`).
- If an upstream source provides `English → x`, swap the fields and record `"original_direction": "en->x"`.

## 3. Filtering Rules
- Drop rows where `source_text` or `target_text` is empty or `< 2` characters.
- Drop rows where `source_text.lower() == target_text.lower()` (untranslated copies).
- Drop extreme length-ratio outliers (e.g., character ratio > 5x for sentences longer than 30 characters).

## 4. Deduplication
- Exact deduplication on `(source_lang_code, source_text, target_text)`.
- When duplicates exist across tiers, prefer: `open_source` > `scraped` > `dictionary` > `llm_synthetic`.

## 5. Spot-Check Sampling
- Export 25–50 random rows per dialect to `data/04_processed/stats/spot_check_samples.md` for human review.
