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
    DEFAULT_NPMI_PATH,
    DEFAULT_NPMI_PNG,
    DEFAULT_TAXONOMY_PATH,
    DEFAULT_UNMAPPED_PATH,
)
from .io_utils import read_jsonl, write_csv, write_jsonl
from .scrapers import SCRAPER_REGISTRY
from .taxonomy import apply_mapping, extract_candidates, merge_mapping, seed_mapping_rows, write_mapping

LOGGER = logging.getLogger(__name__)


def selected_sites(site: str | None) -> list[str]:
    if not site or site == 'all':
        return list(SCRAPER_REGISTRY)
    return [site]


def crawl_listings(site: str = 'all', output_path: Path = DEFAULT_LISTINGS_PATH) -> list[dict]:
    seen = set()
    rows = []
    for site_name in selected_sites(site):
        scraper = SCRAPER_REGISTRY[site_name]()
        for record in scraper.iter_listings():
            key = (record.site, record.game_url)
            if key in seen:
                continue
            seen.add(key)
            rows.append(record.to_dict())
    rows.sort(key=lambda row: (row['site'], row['game_name']))
    write_jsonl(output_path, rows)
    return rows


def crawl_details(site: str = 'all', listings_path: Path = DEFAULT_LISTINGS_PATH, output_path: Path = DEFAULT_DETAILS_PATH) -> list[dict]:
    listings = read_jsonl(listings_path)
    rows = []
    for site_name in selected_sites(site):
        scraper = SCRAPER_REGISTRY[site_name]()
        for listing in listings:
            if listing['site'] != site_name or listing.get('exclusion_flag'):
                continue
            detail = scraper.fetch_detail(type('Listing', (), listing))
            detail.labels_class_candidates = extract_candidates(detail)
            rows.append(detail.to_dict())
    rows.sort(key=lambda row: (row['site'], row['game_name']))
    write_jsonl(output_path, rows)
    return rows


def build_taxonomy(details_path: Path = DEFAULT_DETAILS_PATH, mapping_path: Path = DEFAULT_MAPPING_PATH, taxonomy_path: Path = DEFAULT_TAXONOMY_PATH, unmapped_path: Path = DEFAULT_UNMAPPED_PATH) -> list[dict]:
    from .models import DetailRecord, RawLabel
    detail_rows = []
    for row in read_jsonl(details_path):
        detail = DetailRecord(
            site=row['site'],
            game_name=row['game_name'],
            game_url=row['game_url'],
            description_raw=row.get('description_raw', ''),
            labels_raw=[RawLabel(**label) for label in row.get('labels_raw', [])],
            labels_class_candidates=row.get('labels_class_candidates', []),
            exclusion_flag=row.get('exclusion_flag', False),
            exclusion_reason=row.get('exclusion_reason', ''),
            metadata=row.get('metadata', {}),
        )
        if not detail.labels_class_candidates:
            detail.labels_class_candidates = extract_candidates(detail)
        detail_rows.append(detail)
    seeded = seed_mapping_rows(detail_rows)
    existing = []
    if mapping_path.exists():
        import csv
        with mapping_path.open('r', encoding='utf-8', newline='') as handle:
            existing = list(csv.DictReader(handle))
    merged = merge_mapping(existing, seeded)
    write_mapping(mapping_path, merged)
    enriched, unmapped = apply_mapping(detail_rows, merged)
    write_csv(taxonomy_path, merged, ['site', 'raw_label', 'normalized_class_uk', 'mapping_status'])
    write_csv(unmapped_path, unmapped, ['site', 'raw_label'])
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
