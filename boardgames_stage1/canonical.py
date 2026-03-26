from __future__ import annotations

import hashlib
import re
from collections import defaultdict

from .io_utils import read_csv
from .models import CanonicalRecord

PREFIX_RE = re.compile(r'^(настільна гра|настольная игра)\s+', re.IGNORECASE)
LANG_RE = re.compile(r'\((ua|укр\.?|eng|en)\)', re.IGNORECASE)
PARENS_RE = re.compile(r'\([^)]*\)')
NON_WORD_RE = re.compile(r'[^\w\s]+', re.UNICODE)
SPACE_RE = re.compile(r'\s+')


def normalize_title(title: str) -> str:
    value = title.strip()
    if '/' in value:
        value = value.split('/', 1)[0]
    value = PREFIX_RE.sub('', value)
    value = LANG_RE.sub('', value)
    value = PARENS_RE.sub('', value)
    value = NON_WORD_RE.sub(' ', value.casefold())
    return SPACE_RE.sub(' ', value).strip()


def load_aliases(path) -> dict[str, str]:
    aliases = {}
    for row in read_csv(path):
        alias = row.get('alias_name', '').strip()
        canonical = row.get('canonical_name', '').strip()
        if alias and canonical:
            aliases[normalize_title(alias)] = canonical
    return aliases


def build_canonical(records: list[dict], aliases: dict[str, str]) -> list[CanonicalRecord]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        key = normalize_title(record['game_name'])
        key = aliases.get(key, key)
        if key:
            grouped[key].append(record)
    canonical_records: list[CanonicalRecord] = []
    for key, items in sorted(grouped.items()):
        canonical_name = max((item['game_name'] for item in items), key=len)
        classes = sorted({label for item in items for label in item.get('normalized_classes', [])})
        mechanics = sorted({label for item in items for label in item.get('normalized_mechanics', [])})
        description = max((item.get('description_raw', '') for item in items), key=len, default='')
        source_records = [
            {'site': item['site'], 'game_name': item['game_name'], 'game_url': item['game_url']}
            for item in items
        ]
        digest = hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]
        canonical_records.append(
            CanonicalRecord(
                canonical_game_id=f'game-{digest}',
                canonical_name=canonical_name,
                normalized_classes=classes,
                description_raw=description,
                source_records=source_records,
                normalized_mechanics=mechanics,
            )
        )
    return canonical_records
