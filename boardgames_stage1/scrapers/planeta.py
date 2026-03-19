from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..config import SITE_CATALOG_URLS
from ..http import HtmlClient
from ..models import DetailRecord, ListingRecord
from .base import SiteScraper


class PlanetaScraper(SiteScraper):
    site_name = 'planeta'
    listing_url = SITE_CATALOG_URLS['planeta']

    def __init__(self) -> None:
        self.client = HtmlClient()

    def iter_listings(self):
        first_page = self.client.fetch_soup(self.listing_url)
        for page in self.page_range(first_page):
            url = self.listing_url if page == 1 else f'{self.listing_url}?page={page}'
            soup = first_page if page == 1 else self.client.fetch_soup(url)
            for card in soup.select('div.cat-product'):
                anchor = card.select_one('div.name a[href]') or card.select_one('div.image a[href]')
                if not anchor:
                    continue
                href = anchor.get('href', '')
                name = self.normalize_space(anchor.get_text(' ', strip=True))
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
        description = self.strip_html_text(soup.select_one('#tab-description'))
        raw_items: list[tuple[str, str]] = []
        category_box = soup.select_one('div.category_box')
        if category_box:
            html = re.sub(r'<br\s*/?>', '\n', category_box.decode_contents())
            for line in html.splitlines():
                fragment = BeautifulSoup(line, 'lxml')
                text = self.normalize_space(fragment.get_text(' ', strip=True))
                if ':' not in text:
                    continue
                group, values = text.split(':', 1)
                group = group.strip(' />')
                values = values.strip(' />')
                if group and values:
                    raw_items.append((group, values))
        breadcrumb_items = []
        for anchor in soup.select('nav.breadcrumb a[href], .breadcrumb a[href]'):
            text = self.normalize_space(anchor.get_text(' ', strip=True))
            if text and text not in {'Головна', 'Настільні ігри', title}:
                breadcrumb_items.append(text)
        for value in breadcrumb_items:
            raw_items.append(('breadcrumb', value))
        labels = self.label_objects(raw_items)
        return DetailRecord(
            site=self.site_name,
            game_name=title,
            game_url=listing.game_url,
            description_raw=description,
            labels_raw=labels,
            exclusion_flag=listing.exclusion_flag,
            exclusion_reason=listing.exclusion_reason,
            metadata={'breadcrumbs': breadcrumb_items},
        )
