from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..config import SITE_CATALOG_URLS
from ..http import HtmlClient
from ..models import DetailRecord, ListingRecord
from .base import SiteScraper


class DesktopGamesScraper(SiteScraper):
    site_name = 'desktopgames'
    listing_url = SITE_CATALOG_URLS['desktopgames']

    def __init__(self) -> None:
        self.client = HtmlClient()

    def iter_listings(self):
        first_page = self.client.fetch_soup(self.listing_url)
        for page in self.page_range(first_page):
            url = self.listing_url if page == 1 else f'{self.listing_url}?page={page}'
            soup = first_page if page == 1 else self.client.fetch_soup(url)
            for card in soup.select('li.product'):
                anchor = card.select_one('span.title a[href]') or card.select_one('a[href]')
                if not anchor:
                    continue
                href = anchor.get('href', '')
                title = self.normalize_space(anchor.get_text(' ', strip=True))
                subtitle = self.strip_html_text(card.select_one('p.subtitle'))
                name = self.normalize_space(f'{title} / {subtitle}'.strip(' /'))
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
        description = self._extract_description(soup)
        raw_items: list[tuple[str, str]] = []
        for row in soup.select('table.filter_list_for_goods tr'):
            header = self.strip_html_text(row.find('th')).rstrip(':')
            value = self.strip_html_text(row.find('td'))
            if header and value:
                raw_items.append((header, value))
        inline_types = self._extract_inline_types(soup)
        if inline_types:
            raw_items.append(('Тип', ', '.join(inline_types)))
        for link in soup.select('a.tags__link[href]'):
            text = self.normalize_space(link.get_text(' ', strip=True))
            if text:
                raw_items.append(('tags', text))
        labels = self.label_objects(raw_items)
        return DetailRecord(
            site=self.site_name,
            game_name=title,
            game_url=listing.game_url,
            description_raw=description,
            labels_raw=labels,
            exclusion_flag=listing.exclusion_flag,
            exclusion_reason=listing.exclusion_reason,
            metadata={},
        )

    def _extract_description(self, soup: BeautifulSoup) -> str:
        for container in soup.select('div.cn, div.view-content, div.productPage'):
            text = self.strip_html_text(container)
            if 'Ознайомитися з правилами' in text or 'настільна гра' in text.lower():
                return text
        return ''

    def _extract_inline_types(self, soup: BeautifulSoup) -> list[str]:
        html = str(soup)
        match = re.search(r'<b>Тип:</b>(.*?)<br', html, flags=re.IGNORECASE | re.DOTALL)
        if not match:
            return []
        raw = BeautifulSoup(match.group(1), 'lxml').get_text(' ', strip=True)
        return [part.strip() for part in raw.split(',') if part.strip()]
