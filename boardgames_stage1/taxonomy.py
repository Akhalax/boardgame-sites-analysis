from __future__ import annotations

import re
from collections import OrderedDict, defaultdict

from .config import (
    ALLOWED_CLASS_GROUPS,
    AUTO_TRANSLATIONS,
    CANONICAL_CLASS_WHITELIST,
    CLASS_CANONICAL_EXACT,
    CLASS_CANONICAL_SUBSTRINGS,
    MECHANIC_ALIASES,
    MECHANIC_GROUPS,
    MECHANIC_SUBSTRING_RULES,
    NORMALIZED_VALUE_ALIASES,
    NORMALIZED_VALUE_SUBSTRING_RULES,
    TAXONOMY_ENABLED_SITES,
    VALUE_BLACKLIST,
    VALUE_CONTAINS_BLACKLIST,
    VALUE_PREFIX_BLACKLIST,
)
from .io_utils import read_csv, write_csv
from .models import DetailRecord, RawLabel

NUMERIC_VALUE_RE = re.compile(r'^(\d+\+?|\d+\s*[-–]\s*\d+|\d+\s*хв\.?|\d+\s*мин(ут)?|від\s+\d+\s+до\s+\d+\s+гравців)$', re.IGNORECASE)
AGE_VALUE_RE = re.compile(r'^\d+\s*[-–]\s*\d+\s*рок', re.IGNORECASE)
LATIN_HEAVY_RE = re.compile(r'[A-Za-z]{4,}')
PUBLISHER_HINT_RE = re.compile(r'(games|studio|studios|edition|publishing|llc|ltd|inc|gmbh)', re.IGNORECASE)
SERIES_QUOTE_RE = re.compile(r'^["«].+["»]$')
CANONICAL_CLASS_SET = set(CANONICAL_CLASS_WHITELIST)
TAXONOMY_ENABLED_SITE_SET = set(TAXONOMY_ENABLED_SITES)
MANUAL_MAPPING_STATUSES = {'mapped_manual', 'filtered_noise', 'contextual_manual'}

MAPPING_FIELDS = [
    'site',
    'raw_group',
    'raw_label',
    'is_game_class_candidate',
    'canonical_label',
    'canonical_type',
    'mapping_status',
    'mapping_note',
    'mapped_by',
    'confidence',
    'context_rule',
]

MECHANIC_FIELDS = ['raw_mechanic', 'normalized_mechanic', 'mapping_status', 'mapping_note']


def _normalize_key(value: str) -> str:
    return ' '.join(value.lower().replace('\xa0', ' ').split())


def _seed_normalized_value(value: str) -> str:
    normalized = AUTO_TRANSLATIONS.get(_normalize_key(value), _normalize_key(value))
    normalized = NORMALIZED_VALUE_ALIASES.get(normalized, normalized)
    for needles, target in NORMALIZED_VALUE_SUBSTRING_RULES:
        if any(needle in normalized for needle in needles):
            return target
    return normalized


def _seed_mechanic_value(value: str) -> str:
    normalized = _seed_normalized_value(value)
    normalized = MECHANIC_ALIASES.get(normalized, normalized)
    for needles, target in MECHANIC_SUBSTRING_RULES:
        if any(needle in normalized for needle in needles):
            return target
    return normalized


def _mechanic_groups_union() -> set[str]:
    groups: set[str] = set()
    for values in MECHANIC_GROUPS.values():
        groups.update(values)
    return groups


def _class_status(site: str, label: RawLabel) -> str:
    if site not in TAXONOMY_ENABLED_SITE_SET:
        return 'not_class'
    group = _normalize_key(label.group)
    value = _seed_normalized_value(label.value)
    allowed_groups = ALLOWED_CLASS_GROUPS.get(site, set())
    if group not in allowed_groups:
        return 'not_class'
    if value in VALUE_BLACKLIST:
        return 'filtered_noise'
    if NUMERIC_VALUE_RE.match(value) or AGE_VALUE_RE.match(value):
        return 'filtered_noise'
    if len(value) > 80:
        return 'filtered_noise'
    if any(value.startswith(prefix) for prefix in VALUE_PREFIX_BLACKLIST):
        return 'filtered_noise'
    if any(fragment in value for fragment in VALUE_CONTAINS_BLACKLIST):
        return 'filtered_noise'
    if SERIES_QUOTE_RE.match(label.value.strip()):
        return 'filtered_noise'
    if LATIN_HEAVY_RE.search(label.value) and PUBLISHER_HINT_RE.search(label.value):
        return 'filtered_noise'
    if not _suggest_canonical_labels(value):
        return 'filtered_noise'
    return 'candidate'


def _candidate_rows(record: DetailRecord) -> list[tuple[str, str]]:
    seen: OrderedDict[tuple[str, str], None] = OrderedDict()
    for label in record.labels_raw:
        if _class_status(record.site, label) != 'candidate':
            continue
        key = (_normalize_key(label.group), _seed_normalized_value(label.value))
        seen[key] = None
    return list(seen)


def _gameland_mechanics(record: DetailRecord) -> list[str]:
    groups = MECHANIC_GROUPS.get(record.site, set())
    seen: OrderedDict[str, None] = OrderedDict()
    for label in record.labels_raw:
        if _normalize_key(label.group) not in groups:
            continue
        seen[_seed_mechanic_value(label.value)] = None
    return list(seen)


def is_candidate_label(site: str, label: RawLabel) -> bool:
    return _class_status(site, label) == 'candidate'


def extract_candidates(record: DetailRecord) -> list[str]:
    return [value for _, value in _candidate_rows(record)]


def _suggest_canonical_labels(value: str) -> list[str]:
    suggestions: OrderedDict[str, None] = OrderedDict()
    for item in CLASS_CANONICAL_EXACT.get(value, ()):
        if item in CANONICAL_CLASS_SET:
            suggestions[item] = None
    for needles, targets in CLASS_CANONICAL_SUBSTRINGS:
        if any(needle in value for needle in needles):
            for item in targets:
                if item in CANONICAL_CLASS_SET:
                    suggestions[item] = None
    return list(suggestions)


def _mapping_row(
    *,
    site: str,
    raw_group: str,
    raw_label: str,
    is_candidate: bool,
    canonical_label: str = '',
    canonical_type: str = '',
    mapping_status: str,
    mapping_note: str = '',
    mapped_by: str = 'auto',
    confidence: str = '',
    context_rule: str = '',
) -> dict[str, str]:
    return {
        'site': site,
        'raw_group': raw_group,
        'raw_label': raw_label,
        'is_game_class_candidate': 'true' if is_candidate else 'false',
        'canonical_label': canonical_label,
        'canonical_type': canonical_type,
        'mapping_status': mapping_status,
        'mapping_note': mapping_note,
        'mapped_by': mapped_by,
        'confidence': confidence,
        'context_rule': context_rule,
    }


def _normalize_override_row(row: dict[str, str]) -> dict[str, str] | None:
    status = _normalize_key(row.get('mapping_status', '')) or 'mapped_manual'
    if status not in MANUAL_MAPPING_STATUSES:
        return None

    site = row.get('site', '').strip()
    if site not in TAXONOMY_ENABLED_SITE_SET:
        return None

    raw_group = _normalize_key(row.get('raw_group', ''))
    raw_label = _seed_normalized_value(row.get('raw_label', ''))
    if not raw_group or not raw_label or raw_group in _mechanic_groups_union():
        return None

    is_candidate = status in {'mapped_manual', 'contextual_manual'}
    canonical_label = ''
    canonical_type = ''
    if is_candidate:
        canonical_label = _normalize_key(row.get('canonical_label', ''))
        if canonical_label not in CANONICAL_CLASS_SET:
            raise ValueError(
                f'manual mapping points outside canonical whitelist: {site}/{raw_group}/{raw_label} -> {row.get("canonical_label", "")}'
            )
        canonical_type = 'class'

    confidence = str(row.get('confidence', '') or '').strip()
    if confidence:
        try:
            confidence = f'{float(confidence):.2f}'
        except ValueError:
            confidence = ''
    if not confidence:
        confidence = '1.00' if status == 'filtered_noise' else '0.90'

    return _mapping_row(
        site=site,
        raw_group=raw_group,
        raw_label=raw_label,
        is_candidate=is_candidate,
        canonical_label=canonical_label,
        canonical_type=canonical_type,
        mapping_status=status,
        mapping_note=row.get('mapping_note', '').strip(),
        mapped_by=_normalize_key(row.get('mapped_by', '')) or 'manual',
        confidence=confidence,
        context_rule=row.get('context_rule', '').strip(),
    )


def seed_mapping_rows(detail_records: list[DetailRecord]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    mechanic_groups = _mechanic_groups_union()
    for record in detail_records:
        for label in record.labels_raw:
            raw_group = _normalize_key(label.group)
            raw_label = _seed_normalized_value(label.value)
            if not raw_group or not raw_label:
                continue
            if raw_group in mechanic_groups:
                continue
            status = _class_status(record.site, label)
            if status == 'candidate':
                suggestions = _suggest_canonical_labels(raw_label)
                if suggestions:
                    for canonical_label in suggestions:
                        key = (record.site, raw_group, raw_label, canonical_label)
                        if key in seen:
                            continue
                        seen.add(key)
                        rows.append(
                            _mapping_row(
                                site=record.site,
                                raw_group=raw_group,
                                raw_label=raw_label,
                                is_candidate=True,
                                canonical_label=canonical_label,
                                canonical_type='class',
                                mapping_status='seeded_auto',
                                confidence='0.70',
                            )
                        )
                else:
                    key = (record.site, raw_group, raw_label, '')
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append(
                        _mapping_row(
                            site=record.site,
                            raw_group=raw_group,
                            raw_label=raw_label,
                            is_candidate=True,
                            canonical_type='class',
                            mapping_status='needs_review',
                            confidence='0.00',
                        )
                    )
            else:
                key = (record.site, raw_group, raw_label, '')
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    _mapping_row(
                        site=record.site,
                        raw_group=raw_group,
                        raw_label=raw_label,
                        is_candidate=False,
                        mapping_status=status,
                        confidence='1.00',
                    )
                )
    rows.sort(key=lambda row: (row['site'], row['raw_group'], row['raw_label'], row['canonical_label']))
    return rows


def merge_mapping(existing: list[dict[str, str]], seeded: list[dict[str, str]]) -> list[dict[str, str]]:
    normalized_existing = [row for row in (_normalize_override_row(item) for item in existing) if row]
    by_prefix_existing: defaultdict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    by_prefix_seeded: defaultdict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in normalized_existing:
        by_prefix_existing[(row['site'], row['raw_group'], row['raw_label'])].append(row)
    for row in seeded:
        by_prefix_seeded[(row['site'], row['raw_group'], row['raw_label'])].append(row)
    merged: list[dict[str, str]] = []
    for prefix in sorted(set(by_prefix_existing) | set(by_prefix_seeded)):
        rows = by_prefix_existing.get(prefix) or by_prefix_seeded.get(prefix, [])
        deduped: dict[tuple[str, str], dict[str, str]] = {}
        for row in rows:
            deduped[(row['canonical_label'], row['mapping_status'])] = row
        merged.extend(sorted(deduped.values(), key=lambda row: (row['canonical_label'], row['mapping_status'])))
    return merged


def write_mapping(path, rows: list[dict[str, str]]) -> None:
    write_csv(path, rows, MAPPING_FIELDS)


def seed_mechanic_rows(detail_records: list[DetailRecord]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for record in detail_records:
        for raw_mechanic in _gameland_mechanics(record):
            if raw_mechanic in seen:
                continue
            seen.add(raw_mechanic)
            rows.append(
                {
                    'raw_mechanic': raw_mechanic,
                    'normalized_mechanic': _seed_mechanic_value(raw_mechanic),
                    'mapping_status': 'seeded_auto',
                    'mapping_note': '',
                }
            )
    rows.sort(key=lambda row: row['raw_mechanic'])
    return rows


def merge_mechanic_mapping(existing: list[dict[str, str]], seeded: list[dict[str, str]]) -> list[dict[str, str]]:
    normalized_existing = {
        _seed_mechanic_value(row.get('raw_mechanic', '')): {
            'raw_mechanic': _seed_mechanic_value(row.get('raw_mechanic', '')),
            'normalized_mechanic': _seed_mechanic_value(row.get('normalized_mechanic', '')),
            'mapping_status': _normalize_key(row.get('mapping_status', '')) or 'needs_review',
            'mapping_note': row.get('mapping_note', '').strip(),
        }
        for row in existing
        if row.get('raw_mechanic')
    }
    for row in seeded:
        normalized_existing.setdefault(row['raw_mechanic'], row)
    return sorted(normalized_existing.values(), key=lambda row: row['raw_mechanic'])


def write_mechanic_mapping(path, rows: list[dict[str, str]]) -> None:
    write_csv(path, rows, MECHANIC_FIELDS)


def apply_mapping(
    detail_records: list[DetailRecord],
    mapping_rows: list[dict[str, str]],
    mechanic_rows: list[dict[str, str]] | None = None,
) -> tuple[list[dict], list[dict[str, str]]]:
    class_lookup: defaultdict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in mapping_rows:
        if row.get('is_game_class_candidate') != 'true':
            continue
        class_lookup[(row['site'], row['raw_group'], row['raw_label'])].append(row)
    mechanic_lookup = {row['raw_mechanic']: row for row in (mechanic_rows or [])}

    enriched = []
    unmapped: list[dict[str, str]] = []
    for record in detail_records:
        classes: set[str] = set()
        candidates = _candidate_rows(record)
        for raw_group, raw_label in candidates:
            mapped_rows = class_lookup.get((record.site, raw_group, raw_label), [])
            canonical = {
                row['canonical_label']
                for row in mapped_rows
                if row.get('canonical_label') and row.get('canonical_type') == 'class'
            }
            if canonical:
                classes.update(canonical)
            else:
                unmapped.append({'site': record.site, 'raw_group': raw_group, 'raw_label': raw_label})

        mechanics = []
        for raw_mechanic in _gameland_mechanics(record):
            row = mechanic_lookup.get(raw_mechanic)
            if row and row.get('normalized_mechanic'):
                mechanics.append(row['normalized_mechanic'])

        payload = record.to_dict()
        payload['labels_class_candidates'] = [value for _, value in candidates]
        payload['normalized_classes'] = sorted(classes)
        payload['normalized_mechanics'] = sorted(set(mechanics))
        enriched.append(payload)

    deduped_unmapped = []
    seen = set()
    for row in unmapped:
        key = (row['site'], row['raw_group'], row['raw_label'])
        if key in seen:
            continue
        seen.add(key)
        deduped_unmapped.append(row)
    deduped_unmapped.sort(key=lambda row: (row['site'], row['raw_group'], row['raw_label']))
    return enriched, deduped_unmapped


def load_mapping(path) -> list[dict[str, str]]:
    return read_csv(path)
