from __future__ import annotations

from bs4 import BeautifulSoup, NavigableString

from ..config import SITE_CATALOG_URLS
from ..http import GamelandHtmlClient
from ..models import DetailRecord, ListingRecord
from .base import SiteScraper


class GamelandScraper(SiteScraper):
    site_name = 'gameland'
    listing_url = SITE_CATALOG_URLS['gameland']

    def __init__(self) -> None:
        self.client = GamelandHtmlClient()

    def iter_listings(self):
        first_page = self.client.fetch_soup(self.listing_url)
        total_pages = 1
        for anchor in first_page.select('a[href]'):
            href = anchor.get('href', '')
            if '/catalog/filter/page=' in href:
                total_pages = max(total_pages, int(href.rstrip('/').split('page=')[-1]))
        for page in range(1, total_pages + 1):
            url = self.listing_url if page == 1 else f'{self.listing_url}filter/page={page}/'
            soup = first_page if page == 1 else self.client.fetch_soup(url)
            for card in soup.select('div.catalogCard'):
                anchor = card.select_one('a.catalogCard-image[href]') or card.select_one('a[href]')
                if not anchor:
                    continue
                href = anchor.get('href', '')
                title = anchor.get('title') or self.strip_html_text(card.select_one('.catalogCard-title'))
                if not title:
                    title = self.strip_html_text(card.select_one('.catalogCard-info'))
                name = self.normalize_space(title)
                if not name:
                    continue
                excluded, reason = self.classify_listing(name, href)
                yield ListingRecord(
                    site=self.site_name,
                    game_name=name,
                    game_url=self.client.absolute_url(self.listing_url, href),
                    listing_source=url,
                    exclusion_flag=excluded,
                    exclusion_reason=reason,
                )

    def fetch_detail(self, listing: ListingRecord) -> DetailRecord:
        soup = self.client.fetch_soup(listing.game_url)
        title = self.strip_html_text(soup.find('h1')) or listing.game_name
        description = self.strip_html_text(soup.select_one('.product-description'))
        raw_items: list[tuple[str, str]] = []
        for row in soup.select('tr.product-features__row'):
            header = self._header_text(row.find('th')).rstrip(':')
            value = self.strip_html_text(row.find('td'))
            if header and value:
                raw_items.append((header, value))
        breadcrumbs = []
        for anchor in soup.select('nav.breadcrumbs a[href] span[itemprop="name"], nav.breadcrumbs a[href]'):
            text = self.normalize_space(anchor.get_text(' ', strip=True))
            if text and text not in {'Інтернет-магазин настільних ігор', 'Жанри ігор', title}:
                breadcrumbs.append(text)
        for value in breadcrumbs:
            raw_items.append(('breadcrumb', value))
        labels = self.label_objects(raw_items)
        return DetailRecord(
            site=self.site_name,
            game_name=title,
            game_url=listing.game_url,
            description_raw=description,
            labels_raw=labels,
            labels_class_candidates=[],
            exclusion_flag=listing.exclusion_flag,
            exclusion_reason=listing.exclusion_reason,
            metadata={'breadcrumbs': breadcrumbs},
        )

    def _header_text(self, node: BeautifulSoup | None) -> str:
        if not node:
            return ''
        direct_parts = []
        for item in node.children:
            if isinstance(item, NavigableString):
                text = self.normalize_space(str(item))
                if text:
                    direct_parts.append(text)
        header = ' '.join(direct_parts)
        return self.normalize_space(header)
