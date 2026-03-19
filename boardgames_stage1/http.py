from __future__ import annotations

import logging
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .config import MAX_RETRIES, REQUEST_DELAY_SECONDS, REQUEST_TIMEOUT, USER_AGENT

LOGGER = logging.getLogger(__name__)


class FetchError(RuntimeError):
    pass


class HtmlClient:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})

    def fetch(self, url: str) -> str:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    raise FetchError(f'Failed to fetch {url}: {exc}') from exc
                LOGGER.warning('Retrying %s after network error: %s', url, exc)
                time.sleep(REQUEST_DELAY_SECONDS * attempt)
                continue
            if response.ok:
                time.sleep(REQUEST_DELAY_SECONDS)
                return response.text
            if attempt == MAX_RETRIES:
                raise FetchError(f'Failed to fetch {url}: {response.status_code}')
            LOGGER.warning('Retrying %s after %s', url, response.status_code)
            time.sleep(REQUEST_DELAY_SECONDS * attempt)
        raise FetchError(f'Failed to fetch {url}')

    def fetch_soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self.fetch(url), 'lxml')

    @staticmethod
    def absolute_url(base_url: str, href: str) -> str:
        return urljoin(base_url, href)


class GamelandHtmlClient(HtmlClient):
    def fetch(self, url: str) -> str:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    raise FetchError(f'Failed to fetch {url}: {exc}') from exc
                LOGGER.warning('Retrying %s after network error: %s', url, exc)
                time.sleep(REQUEST_DELAY_SECONDS * attempt)
                continue
            if 'defaultHash' in response.text:
                match = re.search(r'defaultHash = "([^"]+)"', response.text)
                if match:
                    self.session.cookies.set('challenge_passed', match.group(1), domain='gameland.com.ua', path='/')
                    try:
                        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
                    except requests.RequestException as exc:
                        if attempt == MAX_RETRIES:
                            raise FetchError(f'Failed to fetch {url}: {exc}') from exc
                        LOGGER.warning('Retrying %s after challenge retry error: %s', url, exc)
                        time.sleep(REQUEST_DELAY_SECONDS * attempt)
                        continue
            if response.ok:
                time.sleep(REQUEST_DELAY_SECONDS)
                return response.text
            if attempt == MAX_RETRIES:
                raise FetchError(f'Failed to fetch {url}: {response.status_code}')
            time.sleep(REQUEST_DELAY_SECONDS * attempt)
        raise FetchError(f'Failed to fetch {url}')
