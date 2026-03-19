# Board Game Sites Parsing

Python CLI pipeline for Stage 1 of collecting, normalizing, deduplicating, and analyzing board-game classes from:

- `planeta-igr.com/ua/`
- `desktopgames.com.ua/ua/`
- `gameland.com.ua/`

## Quick start

```powershell
py -3 -m pip install -e .[dev]
py -3 -m boardgames_stage1.cli run-stage1
```

Outputs are written under `data/`.

## Project structure

The program is organized as a file-based ETL pipeline with separate layers for scraping, taxonomy cleanup, canonicalization, and analysis.

- `boardgames_stage1/cli.py` exposes the CLI commands and keeps argument parsing separate from the business logic.
- `boardgames_stage1/pipeline.py` orchestrates the end-to-end flow: listings crawl, detail crawl, taxonomy build, canonical dataset build, and class analysis.
- `boardgames_stage1/scrapers/` contains one adapter per site (`planeta`, `desktopgames`, `gameland`) behind a shared interface, so site-specific HTML parsing is isolated.
- `boardgames_stage1/http.py` provides shared HTTP clients, including the special cookie-based challenge handling needed for `gameland.com.ua`.
- `boardgames_stage1/models.py` defines the core data contracts: listing records, detail records, raw labels, and canonical records.
- `boardgames_stage1/taxonomy.py` converts raw site labels into class candidates, seeds the mapping table, and applies normalized Ukrainian classes.
- `boardgames_stage1/canonical.py` deduplicates the same game across multiple sites by normalizing titles and applying optional alias overrides.
- `boardgames_stage1/analysis.py` computes frequency tables, co-occurrence matrices, NPMI matrices, and chart outputs from the canonical dataset.
- `boardgames_stage1/io_utils.py` contains the JSONL and CSV helpers used as the storage layer for the pipeline.
- `config/` stores human-editable mapping files such as `class_mapping.csv` and `canonical_aliases.csv`.
- `tests/` contains regression tests and HTML fixtures captured from the target sites, so parser behavior can be verified without depending on live pages.

## Data flow

1. `crawl-listings` writes raw catalog entries to `data/raw/listings.jsonl`.
2. `crawl-details` reads those entries, fetches product pages, and writes enriched records to `data/raw/details.jsonl`.
3. `build-taxonomy` extracts class candidates, updates the mapping CSV, and appends `normalized_classes` to the detail records.
4. `build-canonical` groups duplicate games from different sites into a canonical game-level dataset.
5. `analyze-classes` generates the final CSV and PNG artifacts under `data/analysis/`.

The design is intentionally simple: scraping is site-specific, taxonomy rules are editable, canonicalization is a separate concern, and analysis only works with already cleaned data.
