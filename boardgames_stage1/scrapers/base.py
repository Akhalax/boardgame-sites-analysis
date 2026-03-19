from __future__ import annotations

import logging
import re
from collections.abc import Iterable
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from ..config import EXPANSION_KEYWORDS
from ..models import DetailRecord, ListingRecord, RawLabel

LOGGER = logging.getLogger(__name__)


class SiteScraper:
    site_name: str
    listing_url: str

    def iter_listings(self) -> Iterable[ListingRecord]:
        raise NotImplementedError

    def fetch_detail(self, listing: ListingRecord) -> DetailRecord:
        raise NotImplementedError

    @staticmethod
    def normalize_space(value: str) -> str:
        return ' '.join(value.split())

    @staticmethod
    def strip_html_text(node: BeautifulSoup | None) -> str:
        if not node:
            return ''
        return ' '.join(node.get_text(' ', strip=True).split())

    @staticmethod
    def label_objects(items: Iterable[tuple[str, str]]) -> list[RawLabel]:
        labels: list[RawLabel] = []
        for group, raw_value in items:
            for value in [part.strip() for part in raw_value.split(',') if part.strip()]:
                labels.append(RawLabel(group=group.strip(), value=value))
        return labels

    def classify_listing(self, name: str, url: str) -> tuple[bool, str]:
        haystack = f'{name} {url}'.lower()
        for keyword in EXPANSION_KEYWORDS:
            if keyword in haystack:
                return True, f'keyword:{keyword}'
        return False, ''

    def page_range(self, soup: BeautifulSoup) -> range:
        pages = {1}
        for anchor in soup.select('a[href]'):
            text = self.normalize_space(anchor.get_text())
            href = anchor.get('href', '')
            if text.isdigit():
                pages.add(int(text))
            match = re.search(r'page=(\d+)', href)
            if match:
                pages.add(int(match.group(1)))
        return range(1, max(pages) + 1)

    @staticmethod
    def host_path(url: str) -> str:
        parsed = urlparse(url)
        return parsed.path.rstrip('/')
