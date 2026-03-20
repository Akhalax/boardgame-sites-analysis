from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
DEFAULT_OUTPUT_ROOT = REPO_ROOT / 'data'
DEFAULT_CONFIG_ROOT = REPO_ROOT / 'config'
DEFAULT_RAW_ROOT = DEFAULT_OUTPUT_ROOT / 'raw'
DEFAULT_PROCESSED_ROOT = DEFAULT_OUTPUT_ROOT / 'processed'
DEFAULT_ANALYSIS_ROOT = DEFAULT_OUTPUT_ROOT / 'analysis'
DEFAULT_LISTINGS_PATH = DEFAULT_RAW_ROOT / 'listings.jsonl'
DEFAULT_DETAILS_PATH = DEFAULT_RAW_ROOT / 'details.jsonl'
DEFAULT_TAXONOMY_PATH = DEFAULT_PROCESSED_ROOT / 'taxonomy.csv'
DEFAULT_UNMAPPED_PATH = DEFAULT_PROCESSED_ROOT / 'taxonomy_unmapped.csv'
DEFAULT_CANONICAL_PATH = DEFAULT_PROCESSED_ROOT / 'canonical_games.jsonl'
DEFAULT_FREQUENCY_PATH = DEFAULT_ANALYSIS_ROOT / 'class_frequency.csv'
DEFAULT_COOCCURRENCE_PATH = DEFAULT_ANALYSIS_ROOT / 'class_cooccurrence.csv'
DEFAULT_NPMI_PATH = DEFAULT_ANALYSIS_ROOT / 'class_npmi.csv'
DEFAULT_FREQUENCY_PNG = DEFAULT_ANALYSIS_ROOT / 'class_frequency.png'
DEFAULT_NPMI_PNG = DEFAULT_ANALYSIS_ROOT / 'class_npmi.png'
DEFAULT_MAPPING_PATH = DEFAULT_CONFIG_ROOT / 'class_mapping.csv'
DEFAULT_ALIAS_PATH = DEFAULT_CONFIG_ROOT / 'canonical_aliases.csv'

USER_AGENT = 'BoardGameSitesParsing/0.1 (+https://example.invalid)'
REQUEST_TIMEOUT = 30
REQUEST_DELAY_SECONDS = 0.2
MAX_RETRIES = 3

SITE_ORDER = ('planeta', 'desktopgames', 'gameland')
SITE_CATALOG_URLS = {
    'planeta': 'https://planeta-igr.com/ua/katalog/nastolnie-igri/',
    'desktopgames': 'https://desktopgames.com.ua/ua/catalog/boardgames/',
    'gameland': 'https://gameland.com.ua/catalog/',
}

EXPANSION_KEYWORDS = (
    'доповнення',
    'дополнение',
    'розширення',
    'expansion',
    'promo',
    'промо',
    'аксесуар',
    'аксессуар',
    'органайзер',
    'insert',
    'протектор',
    'sleeve',
    'пазл',
    'головолом',
    'комікс',
    'комикс',
    'книга',
)

ALLOWED_CLASS_GROUPS = {
    'planeta': {'тип гри'},
    'desktopgames': {'тип', 'режим гри', 'стратегії', 'популярні світи', 'за тематикою'},
    'gameland': {'розділ', 'додаткові розділи'},
}

VALUE_BLACKLIST = {
    '',
    'новинки',
    'англійською',
    'английский',
    'українська',
    'украинский',
    'настільні ігри',
    'настольные игры',
    'жанри ігор',
    'bgg',
    'bgg top 100',
    'мало',
    'низька',
    'для дітей',
    'для родини',
    'для дівчат',
    'для хлопчиків',
    'ігри від одного гравця',
    'ігри для пар',
    'в дорогу',
}

VALUE_PREFIX_BLACKLIST = (
    'протектори для карт',
    'аксесуари',
    '1 дошка',
    '11 червоних дротів',
    '11 жовтих дротів',
    '12 жетонів',
    '5 карток',
    'hisashi hayashi',
    'ігри для ',
    'для ',
    'видавництво ',
    'день ',
    'знижка',
)

AUTO_TRANSLATIONS = {
    'амерітреш': 'Амерітреш',
    'кооперативна': 'Кооперативна',
    'кооперативні': 'Кооперативна',
    'кооперативний (команда проти гри)': 'Кооперативна',
    'горор': 'Горор',
    'євро': 'Євро',
    'євро-ігри': 'Євро',
    'єврогейм': 'Євро',
    'для новачків': 'Для новачків',
    'для компанії': 'Для компанії',
    'жахи': 'Жахи',
    'детективи': 'Детективи',
    'жахи лавкрафта': 'Жахи Лавкрафта',
    'на кубиках': 'На кубиках',
    'тематичні': 'Тематичні',
    'сімейні': 'Сімейні',
    'прості': 'Прості',
    'абстракт': 'Абстрактні',
    'абстрактна': 'Абстрактні',
    'абстрактна гра': 'Абстрактні',
    'абстрактні': 'Абстрактні',
    'варгейми': 'Варгейми',
    'wargame (військові з мініатюрами)': 'Варгейми',
}
