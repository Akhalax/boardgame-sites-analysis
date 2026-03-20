from __future__ import annotations

import re
from collections import OrderedDict

from .config import (
    ALLOWED_CLASS_GROUPS,
    AUTO_TRANSLATIONS,
    NORMALIZED_VALUE_ALIASES,
    NORMALIZED_VALUE_SUBSTRING_RULES,
    VALUE_BLACKLIST,
    VALUE_PREFIX_BLACKLIST,
)
from .io_utils import read_csv, write_csv
from .models import DetailRecord, RawLabel

NUMERIC_VALUE_RE = re.compile(r'^(\d+\+?|\d+\s*[-–]\s*\d+|\d+\s*хв\.?|\d+\s*мин(ут)?|від\s+\d+\s+до\s+\d+\s+гравців)$', re.IGNORECASE)
AGE_VALUE_RE = re.compile(r'^\d+\s*[-–]\s*\d+\s*рок', re.IGNORECASE)
LATIN_HEAVY_RE = re.compile(r'[A-Za-z]{4,}')
PUBLISHER_HINT_RE = re.compile(r'(games|studio|studios|edition|publishing|llc|ltd|inc|gmbh)', re.IGNORECASE)
SERIES_QUOTE_RE = re.compile(r'^["«].+["»]$')


def _normalize_key(value: str) -> str:
    return ' '.join(value.lower().replace('\xa0', ' ').split())


def _seed_normalized_value(value: str) -> str:
    normalized = AUTO_TRANSLATIONS.get(_normalize_key(value), _normalize_key(value))
    normalized = NORMALIZED_VALUE_ALIASES.get(normalized, normalized)

    for needles, target in NORMALIZED_VALUE_SUBSTRING_RULES:
        if any(needle in normalized for needle in needles):
            return target

    return normalized


def is_candidate_label(site: str, label: RawLabel) -> bool:
    group = _normalize_key(label.group)
    value = _normalize_key(label.value)
    allowed_groups = ALLOWED_CLASS_GROUPS.get(site, set())
    if group not in allowed_groups:
        return False
    if value in VALUE_BLACKLIST:
        return False
    if NUMERIC_VALUE_RE.match(value) or AGE_VALUE_RE.match(value):
        return False
    if len(value) > 80:
        return False
    if any(value.startswith(prefix) for prefix in VALUE_PREFIX_BLACKLIST):
        return False
    if SERIES_QUOTE_RE.match(label.value.strip()):
        return False
    if LATIN_HEAVY_RE.search(label.value) and PUBLISHER_HINT_RE.search(label.value):
        return False
    return True


def extract_candidates(record: DetailRecord) -> list[str]:
    seen: OrderedDict[str, None] = OrderedDict()
    for label in record.labels_raw:
        if is_candidate_label(record.site, label):
            seeded = _seed_normalized_value(label.value)
            seen[seeded] = None
    return list(seen)


def seed_mapping_rows(detail_records: list[DetailRecord]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for record in detail_records:
        for label in record.labels_class_candidates:
            key = (record.site, label)
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                {
                    'site': record.site,
                    'raw_label': label,
                    'normalized_class_uk': _seed_normalized_value(label),
                    'mapping_status': 'seeded_auto',
                }
            )
    rows.sort(key=lambda row: (row['site'], row['raw_label']))
    return rows


def merge_mapping(existing: list[dict[str, str]], seeded: list[dict[str, str]]) -> list[dict[str, str]]:
    seeded_lookup = {(row['site'], row['raw_label']): row for row in seeded}
    for row in existing:
        key = (row['site'], row['raw_label'])
        normalized = _seed_normalized_value(row.get('normalized_class_uk', '')) if row.get('normalized_class_uk') else ''
        row = {**row, 'normalized_class_uk': normalized}
        if key in seeded_lookup:
            seeded_lookup[key] = row
        elif row.get('mapping_status') and row.get('mapping_status') != 'seeded_auto':
            seeded_lookup[key] = row
    merged = list(seeded_lookup.values())
    merged.sort(key=lambda row: (row['site'], row['raw_label']))
    return merged


def load_mapping(path) -> dict[tuple[str, str], dict[str, str]]:
    return {(row['site'], row['raw_label']): row for row in read_csv(path)}


def write_mapping(path, rows: list[dict[str, str]]) -> None:
    write_csv(path, rows, ['site', 'raw_label', 'normalized_class_uk', 'mapping_status'])


def apply_mapping(detail_records: list[DetailRecord], mapping_rows: list[dict[str, str]]) -> tuple[list[dict], list[dict[str, str]]]:
    mapping = {(row['site'], row['raw_label']): row for row in mapping_rows}
    enriched = []
    unmapped = []
    for record in detail_records:
        classes = []
        for label in record.labels_class_candidates:
            row = mapping.get((record.site, label))
            if row and row.get('normalized_class_uk'):
                classes.append(_seed_normalized_value(row['normalized_class_uk']))
            else:
                unmapped.append({'site': record.site, 'raw_label': label})
        payload = record.to_dict()
        payload['normalized_classes'] = sorted(set(classes))
        enriched.append(payload)
    deduped_unmapped = []
    seen = set()
    for row in unmapped:
        key = (row['site'], row['raw_label'])
        if key not in seen:
            seen.add(key)
            deduped_unmapped.append(row)
    deduped_unmapped.sort(key=lambda row: (row['site'], row['raw_label']))
    return enriched, deduped_unmapped
