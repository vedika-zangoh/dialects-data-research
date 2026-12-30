# Unified Data Schema Specification

All processed datasets in `data/04_processed/` follow this strict schema.

## File Formats
- **Primary**: JSON Lines (`.jsonl`), UTF-8 encoded, one JSON object per line.
- **Secondary**: Apache Parquet (`.parquet`) for fast analytical and Hugging Face `datasets` loading.

## Fields

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `id` | `string` | Yes | Deterministic unique ID: `<iso_639_3>_<6-digit-seq>` (e.g., `bns_000001`). |
| `source_text` | `string` | Yes | Text in the dialect (`x`), NFC-normalized and trimmed. |
| `target_text` | `string` | Yes | English translation (`en`), NFC-normalized and trimmed. |
| `source_lang` | `string` | Yes | Human-readable dialect name (e.g., `"Bundeli"`). |
| `source_lang_code` | `string` | Yes | ISO 639-3 code (e.g., `"bns"`). |
| `target_lang` | `string` | Yes | Always `"English"`. |
| `target_lang_code` | `string` | Yes | Always `"eng"`. |
| `script` | `string` | Yes | Script of `source_text` (e.g., `"Devanagari"`, `"Kannada"`, `"Latin"`). |
| `origin_type` | `string` | Yes | One of: `"open_source"`, `"scraped"`, `"dictionary"`, `"llm_synthetic"`. |
| `source_name` | `string` | Yes | Exact provenance (e.g., `"hf:ai4bharat/BPCC"`, `"opus:Tatoeba"`, `"dict:tulu_lexicon"`). |
| `original_direction` | `string` | Yes | `"x->en"` if collected natively, or `"en->x"` if reversed to `x->en`. |
| `license` | `string` | Yes | License identifier (e.g., `"CC-BY-4.0"`, `"MIT"`, `"CC0-1.0"`, `"synthetic"`). |

## Example Record

```json
{
  "id": "bho_000001",
  "source_text": "रउआ कइसे बानी?",
  "target_text": "How are you?",
  "source_lang": "Bhojpuri",
  "source_lang_code": "bho",
  "target_lang": "English",
  "target_lang_code": "eng",
  "script": "Devanagari",
  "origin_type": "open_source",
  "source_name": "hf:facebook/flores",
  "original_direction": "en->x",
  "license": "CC-BY-SA-4.0"
}
```
