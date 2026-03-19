from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup

FIXTURES = Path(__file__).parent / 'fixtures'


def load_soup(site: str, name: str) -> BeautifulSoup:
    html = (FIXTURES / site / f'{name}.html').read_text(encoding='utf-8')
    return BeautifulSoup(html, 'lxml')
