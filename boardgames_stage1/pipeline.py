from __future__ import annotations

import logging
from pathlib import Path

from .analysis import compute_statistics, plot_frequency, plot_npmi, write_matrix_csv
from .canonical import build_canonical, load_aliases
from .config import (
    DEFAULT_ALIAS_PATH,
    DEFAULT_ANALYSIS_ROOT,
    DEFAULT_CANONICAL_PATH,
    DEFAULT_COOCCURRENCE_PATH,
    DEFAULT_DETAILS_PATH,
    DEFAULT_FREQUENCY_PATH,
    DEFAULT_FREQUENCY_PNG,
    DEFAULT_LISTINGS_PATH,
    DEFAULT_MAPPING_PATH,
    DEFAULT_MECHANICS_MAPPING_PATH,
    DEFAULT_NPMI_PATH,
    DEFAULT_NPMI_PNG,
    DEFAULT_TAXONOMY_PATH,
    DEFAULT_UNMAPPED_PATH,
    TAXONOMY_ENABLED_SITES,
)
from .http import FetchError
from .io_utils import append_jsonl, read_jsonl, reset_jsonl, write_csv, write_jsonl
from .scrapers import SCRAPER_REGISTRY
from .taxonomy import (
    apply_mapping,
    extract_candidates,
    load_mapping,
    merge_mapping,
    merge_mechanic_mapping,
    seed_mapping_rows,
    seed_mechanic_rows,
    write_mapping,
    write_mechanic_mapping,
)

LOGGER = logging.getLogger(__name__)
BATCH_SIZE = 10


def selected_sites(site: str | None) -> list[str]:
    if not site or site == 'all':
        return list(SCRAPER_REGISTRY)
    return [site]


def _flush_batch(path: Path, batch: list[dict], total_written: int, label: str) -> int:
    if not batch:
        return total_written
    append_jsonl(path, batch)
    total_written += len(batch)
    LOGGER.info('%s: wrote %s records', label, total_written)
    batch.clear()
    return total_written


def _dedupe_rows(rows: list[dict], key_func) -> list[dict]:
    deduped: dict[tuple, dict] = {}
    for row in rows:
        deduped[key_func(row)] = row
    return list(deduped.values())


def _finalize_jsonl(path: Path, sort_key, dedupe_key) -> list[dict]:
    rows = read_jsonl(path)
    rows = _dedupe_rows(rows, dedupe_key)
    rows.sort(key=sort_key)
    write_jsonl(path, rows)
    return rows


def crawl_listings(site: str = 'all', output_path: Path = DEFAULT_LISTINGS_PATH) -> list[dict]:
    reset_jsonl(output_path)
    seen = set()
    batch: list[dict] = []
    total_written = 0
    for site_name in selected_sites(site):
        scraper = SCRAPER_REGISTRY[site_name]()
        for record in scraper.iter_listings():
            key = (record.site, record.game_url)
            if key in seen:
                continue
            seen.add(key)
            batch.append(record.to_dict())
            if len(batch) >= BATCH_SIZE:
                total_written = _flush_batch(output_path, batch, total_written, 'crawl-listings')
    total_written = _flush_batch(output_path, batch, total_written, 'crawl-listings')
    return _finalize_jsonl(output_path, lambda row: (row['site'], row['game_name']), lambda row: (row['site'], row['game_url']))


def crawl_details(site: str = 'all', listings_path: Path = DEFAULT_LISTINGS_PATH, output_path: Path = DEFAULT_DETAILS_PATH) -> list[dict]:
    reset_jsonl(output_path)
    listings = read_jsonl(listings_path)
    batch: list[dict] = []
    total_written = 0
    failed = 0
    for site_name in selected_sites(site):
        scraper = SCRAPER_REGISTRY[site_name]()
        for listing in listings:
            if listing['site'] != site_name or listing.get('exclusion_flag'):
                continue
            try:
                detail = scraper.fetch_detail(type('Listing', (), listing))
            except FetchError as exc:
                failed += 1
                LOGGER.error('Skipping %s %s: %s', listing['site'], listing['game_url'], exc)
                continue
            detail.labels_class_candidates = extract_candidates(detail)
            batch.append(detail.to_dict())
            if len(batch) >= BATCH_SIZE:
                total_written = _flush_batch(output_path, batch, total_written, 'crawl-details')
    total_written = _flush_batch(output_path, batch, total_written, 'crawl-details')
    if failed:
        LOGGER.warning('crawl-details finished with %s skipped pages', failed)
    return _finalize_jsonl(output_path, lambda row: (row['site'], row['game_name']), lambda row: (row['site'], row['game_url']))


def build_taxonomy(
    details_path: Path = DEFAULT_DETAILS_PATH,
    mapping_path: Path = DEFAULT_MAPPING_PATH,
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH,
    unmapped_path: Path = DEFAULT_UNMAPPED_PATH,
    mechanics_mapping_path: Path = DEFAULT_MECHANICS_MAPPING_PATH,
) -> list[dict]:
    from .models import DetailRecord, RawLabel

    taxonomy_enabled_sites = set(TAXONOMY_ENABLED_SITES)
    detail_rows = []
    for row in read_jsonl(details_path):
        detail = DetailRecord(
            site=row['site'],
            game_name=row['game_name'],
            game_url=row['game_url'],
            description_raw=row.get('description_raw', ''),
            labels_raw=[RawLabel(**label) for label in row.get('labels_raw', [])],
            labels_class_candidates=[],
            normalized_classes=[],
            normalized_mechanics=[],
            exclusion_flag=row.get('exclusion_flag', False),
            exclusion_reason=row.get('exclusion_reason', ''),
            metadata=row.get('metadata', {}),
        )
        detail.labels_class_candidates = extract_candidates(detail)
        detail_rows.append(detail)

    # Keep scrapers and detail records for all sites, but build the unified taxonomy
    # only from the currently enabled taxonomy sources.
    taxonomy_rows = [detail for detail in detail_rows if detail.site in taxonomy_enabled_sites]
    seeded = seed_mapping_rows(taxonomy_rows)
    existing = load_mapping(mapping_path) if mapping_path.exists() else []
    merged = merge_mapping(existing, seeded)

    seeded_mechanics = seed_mechanic_rows(taxonomy_rows)
    existing_mechanics = []
    if mechanics_mapping_path.exists():
        import csv
        with mechanics_mapping_path.open('r', encoding='utf-8', newline='') as handle:
            existing_mechanics = list(csv.DictReader(handle))
    merged_mechanics = merge_mechanic_mapping(existing_mechanics, seeded_mechanics)
    write_mechanic_mapping(mechanics_mapping_path, merged_mechanics)

    enriched, unmapped = apply_mapping(detail_rows, merged, merged_mechanics)
    write_mapping(taxonomy_path, merged)
    write_csv(unmapped_path, unmapped, ['site', 'raw_group', 'raw_label'])
    write_jsonl(details_path, enriched)
    return enriched


def build_canonical_dataset(details_path: Path = DEFAULT_DETAILS_PATH, alias_path: Path = DEFAULT_ALIAS_PATH, output_path: Path = DEFAULT_CANONICAL_PATH) -> list[dict]:
    enriched = read_jsonl(details_path)
    aliases = load_aliases(alias_path)
    canonical = [record.to_dict() for record in build_canonical(enriched, aliases)]
    write_jsonl(output_path, canonical)
    return canonical


def analyze_classes(canonical_path: Path = DEFAULT_CANONICAL_PATH, analysis_root: Path = DEFAULT_ANALYSIS_ROOT) -> None:
    records = read_jsonl(canonical_path)
    frequency_rows, co_rows, npmi_rows = compute_statistics(records)
    write_csv(DEFAULT_FREQUENCY_PATH, frequency_rows, ['normalized_class_uk', 'count'])
    write_matrix_csv(DEFAULT_COOCCURRENCE_PATH, co_rows)
    write_matrix_csv(DEFAULT_NPMI_PATH, npmi_rows)
    plot_frequency(DEFAULT_FREQUENCY_PNG, frequency_rows)
    plot_npmi(DEFAULT_NPMI_PNG, npmi_rows)


def run_stage1() -> None:
    crawl_listings()
    crawl_details()
    build_taxonomy()
    build_canonical_dataset()
    analyze_classes()
    LOGGER.info('Stage 1 pipeline completed.')
