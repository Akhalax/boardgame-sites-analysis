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


def _normalize_bool_text(value: str | bool | None) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'
    normalized = _normalize_key(value or '')
    return 'true' if normalized in {'true', '1', 'yes', 'y', 'так'} else 'false'


def _normalize_confidence(value: str | float | int | None, default: str = '') -> str:
    if value in (None, ''):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return f'{number:.2f}'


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


def _normalize_existing_canonical_label(value: str) -> str:
    normalized = _seed_normalized_value(value)
    if normalized in CANONICAL_CLASS_SET:
        return normalized
    suggestions = _suggest_canonical_labels(normalized)
    if suggestions:
        return suggestions[0]
    return ''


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


def _normalize_mapping_row(row: dict[str, str]) -> dict[str, str]:
    if 'raw_group' not in row:
        raise ValueError('legacy row')
    mapping_status = _normalize_key(row.get('mapping_status', '')) or 'needs_review'
    if mapping_status == 'manual':
        mapping_status = 'mapped_manual'
    elif mapping_status == 'legacy_import':
        mapping_status = 'seeded_auto'
    return _mapping_row(
        site=row.get('site', '').strip(),
        raw_group=_normalize_key(row.get('raw_group', '')),
        raw_label=_seed_normalized_value(row.get('raw_label', '')),
        is_candidate=_normalize_bool_text(row.get('is_game_class_candidate', 'false')) == 'true',
        canonical_label=_normalize_existing_canonical_label(row.get('canonical_label', '')) if row.get('canonical_label') else '',
        canonical_type=_normalize_key(row.get('canonical_type', '')),
        mapping_status=mapping_status,
        mapping_note=row.get('mapping_note', '').strip(),
        mapped_by=_normalize_key(row.get('mapped_by', '')) or 'manual',
        confidence=_normalize_confidence(row.get('confidence', ''), ''),
        context_rule=row.get('context_rule', '').strip(),
    )


def _normalized_existing_rows(row: dict[str, str]) -> list[dict[str, str]]:
    normalized = _normalize_mapping_row(row)
    if normalized['mapping_status'] == 'not_class':
        return [
            _mapping_row(
                site=normalized['site'],
                raw_group=normalized['raw_group'],
                raw_label=normalized['raw_label'],
                is_candidate=False,
                mapping_status='not_class',
                mapping_note=normalized['mapping_note'],
                mapped_by=normalized['mapped_by'],
                confidence=normalized['confidence'] or '1.00',
                context_rule=normalized['context_rule'],
            )
        ]

    suggestions: OrderedDict[str, None] = OrderedDict()
    for source_value in (normalized['canonical_label'], normalized['raw_label']):
        if not source_value:
            continue
        for item in _suggest_canonical_labels(_seed_normalized_value(source_value)):
            suggestions[item] = None

    if suggestions:
        mapped_status = normalized['mapping_status']
        if mapped_status not in {'mapped_manual', 'contextual_manual'}:
            mapped_status = 'seeded_auto'
        mapped_by = normalized['mapped_by']
        if mapped_by == 'legacy_import':
            mapped_by = 'auto'
        confidence = normalized['confidence']
        if mapped_status not in {'mapped_manual', 'contextual_manual'} or not confidence or confidence == '1.00':
            confidence = '0.90' if mapped_status in {'mapped_manual', 'contextual_manual'} else '0.70'
        mapping_note = normalized['mapping_note']
        if mapping_note == 'auto mapping dropped because canonical label is outside whitelist':
            mapping_note = ''
        return [
            _mapping_row(
                site=normalized['site'],
                raw_group=normalized['raw_group'],
                raw_label=normalized['raw_label'],
                is_candidate=True,
                canonical_label=item,
                canonical_type='class',
                mapping_status=mapped_status,
                mapping_note=mapping_note,
                mapped_by=mapped_by,
                confidence=confidence,
                context_rule=normalized['context_rule'],
            )
            for item in suggestions
        ]

    if normalized['mapping_status'] in {'mapped_manual', 'contextual_manual'}:
        note = normalized['mapping_note'] or 'manual mapping moved outside canonical whitelist; review required'
        return [
            _mapping_row(
                site=normalized['site'],
                raw_group=normalized['raw_group'],
                raw_label=normalized['raw_label'],
                is_candidate=True,
                canonical_type='class',
                mapping_status='needs_review',
                mapping_note=note,
                mapped_by=normalized['mapped_by'],
                confidence='0.00',
                context_rule=normalized['context_rule'],
            )
        ]

    note = normalized['mapping_note'] or 'auto mapping dropped because canonical label is outside whitelist'
    return [
        _mapping_row(
            site=normalized['site'],
            raw_group=normalized['raw_group'],
            raw_label=normalized['raw_label'],
            is_candidate=False,
            mapping_status='filtered_noise',
            mapping_note=note,
            mapped_by='auto',
            confidence='1.00',
            context_rule=normalized['context_rule'],
        )
    ]


def _migrate_legacy_mapping(existing: list[dict[str, str]], seeded: list[dict[str, str]]) -> list[dict[str, str]]:
    seeded_groups: defaultdict[tuple[str, str], set[str]] = defaultdict(set)
    for row in seeded:
        seeded_groups[(row['site'], row['raw_label'])].add(row['raw_group'])
    migrated: list[dict[str, str]] = []
    for row in existing:
        site = row.get('site', '').strip()
        raw_label = _seed_normalized_value(row.get('raw_label', ''))
        canonical_label = _normalize_key(row.get('normalized_class_uk', ''))
        groups = seeded_groups.get((site, raw_label), {''})
        for raw_group in sorted(groups):
            migrated.append(
                _mapping_row(
                    site=site,
                    raw_group=raw_group,
                    raw_label=raw_label,
                    is_candidate=bool(canonical_label),
                    canonical_label=canonical_label,
                    canonical_type='class' if canonical_label else '',
                    mapping_status=_normalize_key(row.get('mapping_status', '')) or 'legacy_import',
                    mapped_by='legacy_import',
                    confidence='',
                )
            )
    return migrated


def merge_mapping(existing: list[dict[str, str]], seeded: list[dict[str, str]]) -> list[dict[str, str]]:
    normalized_existing: list[dict[str, str]] = []
    if existing:
        try:
            for row in existing:
                normalized_existing.extend(_normalized_existing_rows(row))
        except ValueError:
            normalized_existing = _migrate_legacy_mapping(existing, seeded)
    mechanic_groups = _mechanic_groups_union()
    normalized_existing = [row for row in normalized_existing if row['raw_group'] not in mechanic_groups]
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
