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
    'аксесуари',
    'аксессуар',
    'insert',
    'органайзер',
    'sleeve',
    'книга',
    'протектори',
    'пазл',
    'пазли',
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
    'хіти продажів',
    'передзамовлення',
    'очікуються',
    'розпродаж',
    'знижка тижня',
    'знижка місяця',
    'хіт продажів',
    'bgg',
    'bgg top 100',
    'для двох',
    'для дітей',
    'для родини',
    'для компанії',
    'і для сімʼї',
    'в подарунок',
    'настільні ігри',
    'англійською',
    'українською',
    'для новачків',
}

VALUE_PREFIX_BLACKLIST = (
    'доповнення до гри',
    'знижка',
    '1 гравець',
    '11 найкращих ігор',
    '11 кращих ігор',
    '12 стільців',
    '5 хвилин',
    'hisashi hayashi',
    'від 0 ',
    'до ',
    'видавець ',
    'від ',
    'аксесуар',
)

AUTO_TRANSLATIONS = {
    'кооперативна': 'кооперативна',
    'кооперативні': 'кооперативна',
    'кооперативний': 'кооперативна',
    'кооперативний (команда проти гри)': 'кооперативна',
    'євро': 'євро',
    'євро-ігри': 'євро',
    'євро-гра': 'євро',
    'єврогейм': 'євро',
    'для компанії': 'для компанії',
    'для компаніїї': 'для компанії',
    'горор': 'горор',
    'амерітреш': 'амерітреш',
    'на кубиках': 'на кубиках',
    'детективи': 'детективи',
    'жахи': 'жахи',
    'лавкрафтівські': 'лавкрафтівські',
    'тематичні': 'тематичні',
    'сімейні': 'сімейні',
    'прості': 'прості',
    'абстракт': 'абстрактні',
    'абстрактні': 'абстрактні',
    'абстрактні ігри': 'абстрактні',
    'варгейм': 'варгейми',
    'wargame (військові і історичні)': 'варгейми',
}

NORMALIZED_VALUE_ALIASES = {
    'd&d': 'dungeons & dragons',
    'dungeons & dragons': 'dungeons & dragons',
    'dungeons & dragons (dnd)': 'dungeons & dragons',
    'star wars': 'star wars',
    'зоряні війни': 'star wars',
    'roll-and-write': 'roll-and-write',
    'roll and write': 'roll-and-write',
}

NORMALIZED_VALUE_SUBSTRING_RULES = (
    (('єврогейм', 'євромеханік'), 'євро'),
    (('абстракт',), 'абстрактні'),
    (('варгейм', 'wargame'), 'варгейми'),
)
