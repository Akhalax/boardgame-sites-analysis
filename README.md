# Board Game Sites Parsing

Python CLI pipeline for Stage 1 of collecting, normalizing, deduplicating, and analyzing board-game classes from:

- `planeta-igr.com/ua/`
- `desktopgames.com.ua/ua/`
- `gameland.com.ua/`

## Quick start

Install the project in editable mode:

```powershell
py -3 -m pip install -e .[dev]
```

Run the full Stage 1 pipeline:

```powershell
$env:PYTHONIOENCODING='utf-8'
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
py -3 -m boardgames_stage1.cli --log-level INFO run-stage1
```

Outputs are written under `data/`.

## UTF-8 console usage

Use PowerShell with explicit UTF-8 settings when running the CLI, so Ukrainian text is handled correctly in logs, JSONL, and CSV workflows.

Full pipeline:

```powershell
$env:PYTHONIOENCODING='utf-8'
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
py -3 -m boardgames_stage1.cli --log-level INFO run-stage1
```

Run a single command, for example `crawl-details` for one site:

```powershell
$env:PYTHONIOENCODING='utf-8'
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
py -3 -m boardgames_stage1.cli --log-level INFO crawl-details --site gameland
```

Run tests:

```powershell
$env:PYTHONIOENCODING='utf-8'
py -3 -m pytest -q
```

## CLI commands

Available commands:

- `crawl-listings`
- `crawl-details`
- `build-taxonomy`
- `build-canonical`
- `analyze-classes`
- `run-stage1`

Examples:

```powershell
py -3 -m boardgames_stage1.cli crawl-listings --site planeta
py -3 -m boardgames_stage1.cli crawl-details --site desktopgames
py -3 -m boardgames_stage1.cli build-taxonomy
py -3 -m boardgames_stage1.cli build-canonical
py -3 -m boardgames_stage1.cli analyze-classes
```

## Common workflows

All examples below assume PowerShell with UTF-8 configured first:

```powershell
$env:PYTHONIOENCODING='utf-8'
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

Crawl listings for one site:

```powershell
py -3 -m boardgames_stage1.cli --log-level INFO crawl-listings --site planeta
```

Crawl details for one site:

```powershell
py -3 -m boardgames_stage1.cli --log-level INFO crawl-details --site gameland
```

Rebuild taxonomy from the current `details.jsonl`:

```powershell
py -3 -m boardgames_stage1.cli build-taxonomy
```

Rebuild canonical records and analysis after taxonomy changes:

```powershell
py -3 -m boardgames_stage1.cli build-canonical
py -3 -m boardgames_stage1.cli analyze-classes
```

Run the full Stage 1 pipeline from scratch:

```powershell
py -3 -m boardgames_stage1.cli --log-level INFO run-stage1
```

Run only the post-crawl rebuild path when raw details are already available:

```powershell
py -3 -m boardgames_stage1.cli build-taxonomy
py -3 -m boardgames_stage1.cli build-canonical
py -3 -m boardgames_stage1.cli analyze-classes
```

## Project structure

The program is organized as a file-based ETL pipeline with separate layers for scraping, taxonomy cleanup, canonicalization, and analysis.

- `boardgames_stage1/cli.py` exposes the CLI commands and keeps argument parsing separate from the business logic.
- `boardgames_stage1/pipeline.py` orchestrates the end-to-end flow: listings crawl, detail crawl, taxonomy build, canonical dataset build, and class analysis.
- `boardgames_stage1/scrapers/` contains one adapter per site (`planeta`, `desktopgames`, `gameland`) behind a shared interface, so site-specific HTML parsing is isolated.
- `boardgames_stage1/http.py` provides shared HTTP clients, including the special cookie-based challenge handling needed for `gameland.com.ua`.
- `boardgames_stage1/models.py` defines the core data contracts: listing records, detail records, raw labels, and canonical records.
- `boardgames_stage1/taxonomy.py` converts raw site labels into class candidates, seeds the mapping table, and applies normalized classes.
- `boardgames_stage1/config.py` contains editable taxonomy rules, allowed label groups, blacklists, direct translations, and semantic normalization aliases/substrings.
- `boardgames_stage1/canonical.py` deduplicates the same game across multiple sites by normalizing titles and applying optional alias overrides.
- `boardgames_stage1/analysis.py` computes frequency tables, co-occurrence matrices, NPMI matrices, and chart outputs from the canonical dataset.
- `boardgames_stage1/io_utils.py` contains the JSONL and CSV helpers used as the storage layer for the pipeline, including conditional backups before real overwrites.
- `config/` stores human-editable mapping files such as `class_mapping.csv` and `canonical_aliases.csv`.
- `tests/` contains regression tests and HTML fixtures captured from the target sites, so parser behavior can be verified without depending on live pages.

## Data flow

1. `crawl-listings` writes raw catalog entries to `data/raw/listings.jsonl`.
2. `crawl-details` reads those entries, fetches product pages, and writes enriched records to `data/raw/details.jsonl`.
3. `build-taxonomy` recomputes class candidates from `labels_raw`, updates the mapping CSV, and appends `normalized_classes` to the detail records.
4. `build-canonical` groups duplicate games from different sites into a canonical game-level dataset.
5. `analyze-classes` generates the final CSV and PNG artifacts under `data/analysis/`.

## Storage behavior

The pipeline is designed to make long runs observable and recoverable.

- `crawl-listings` and `crawl-details` append JSONL output in batches of 10 records, so progress is visible during long crawls.
- At the end of each crawl step, the output file is re-read, deduplicated, sorted, and rewritten in stable order.
- Backups are created only before actual overwrites of existing non-empty files.
- If a write would produce the exact same JSONL or CSV content, the file is left unchanged and no backup is created.
- Reset operations such as starting a fresh `crawl-listings` or `crawl-details` run still create a backup of the previous non-empty file before truncation.

## Main artifacts

Raw and intermediate data:

- `data/raw/listings.jsonl`
- `data/raw/details.jsonl`

Processed data:

- `data/processed/taxonomy.csv`
- `data/processed/taxonomy_unmapped.csv`
- `data/processed/canonical_games.jsonl`

Analysis outputs:

- `data/analysis/class_frequency.csv`
- `data/analysis/class_cooccurrence.csv`
- `data/analysis/class_npmi.csv`
- `data/analysis/class_frequency.png`
- `data/analysis/class_npmi.png`

The design is intentionally simple: scraping is site-specific, taxonomy rules are editable, canonicalization is a separate concern, and analysis only works with already cleaned data.
