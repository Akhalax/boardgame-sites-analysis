from __future__ import annotations

from boardgames_stage1.scrapers.planeta import PlanetaScraper
from boardgames_stage1.scrapers.desktopgames import DesktopGamesScraper
from boardgames_stage1.scrapers.gameland import GamelandScraper
from boardgames_stage1.models import ListingRecord
from tests.helpers import load_soup


def test_planeta_listing_and_detail_parsing():
    scraper = PlanetaScraper()
    scraper.client.fetch_soup = lambda url: load_soup('planeta', 'listing') if 'katalog' in url else load_soup('planeta', 'product')
    scraper.page_range = lambda soup: range(1, 2)
    listings = list(scraper.iter_listings())
    assert listings
    assert any('Діксіт' in item.game_name for item in listings)
    detail = scraper.fetch_detail(ListingRecord('planeta', 'Катан', 'https://planeta-igr.com/ua/katan-catan-ukr', 'fixture'))
    assert 'Колонізація' in detail.description_raw
    assert any(label.group == 'Тип гри' and label.value == 'Євро' for label in detail.labels_raw)


def test_desktopgames_listing_and_detail_parsing():
    scraper = DesktopGamesScraper()
    scraper.client.fetch_soup = lambda url: load_soup('desktopgames', 'listing') if 'catalog/boardgames' in url else load_soup('desktopgames', 'product')
    scraper.page_range = lambda soup: range(1, 2)
    listings = list(scraper.iter_listings())
    assert listings
    assert any('Зоряні Битви' in item.game_name for item in listings)
    detail = scraper.fetch_detail(ListingRecord('desktopgames', 'Прадавній Жах', 'https://desktopgames.com.ua/ua/eldritch-horror-ua.html', 'fixture'))
    assert 'Прадавній Жах' in detail.description_raw
    assert any(label.group == 'Тип' and label.value == 'амерітреш' for label in detail.labels_raw)
    assert any(label.group == 'За тематикою' and label.value == 'Жахи' for label in detail.labels_raw)


def test_gameland_listing_and_detail_parsing():
    scraper = GamelandScraper()
    scraper.client.fetch_soup = lambda url: load_soup('gameland', 'listing') if '/catalog' in url else load_soup('gameland', 'product')
    listings = list(scraper.iter_listings())
    assert listings
    assert any('Nanty Narking' in item.game_name for item in listings)
    detail = scraper.fetch_detail(ListingRecord('gameland', 'Бомбастери', 'https://gameland.com.ua/bomb-busters/', 'fixture'))
    assert 'знешкодження бомб' in detail.description_raw
    assert any(label.group == 'Розділ' and label.value == 'Тематичні' for label in detail.labels_raw)
    assert any(label.group == 'Механіка гри' and label.value == 'Дедукція' for label in detail.labels_raw)
