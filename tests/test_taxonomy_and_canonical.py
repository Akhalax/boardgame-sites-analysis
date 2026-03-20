from __future__ import annotations

from boardgames_stage1.canonical import build_canonical, normalize_title
from boardgames_stage1.models import DetailRecord, ListingRecord, RawLabel
from boardgames_stage1.scrapers.desktopgames import DesktopGamesScraper
from boardgames_stage1.scrapers.gameland import GamelandScraper
from boardgames_stage1.scrapers.planeta import PlanetaScraper
from boardgames_stage1.taxonomy import extract_candidates, is_candidate_label, merge_mapping, seed_mapping_rows
from tests.helpers import load_soup


def test_taxonomy_filters_non_class_labels():
    detail = DetailRecord(
        site='planeta',
        game_name='Катан',
        game_url='https://example.invalid/katan',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='Тип гри', value='Євро'),
            RawLabel(group='В подарунок', value='Новий рік + Різдво'),
            RawLabel(group='Кому', value='Другу'),
            RawLabel(group='Тип гри', value='Знижка тижня'),
        ],
    )
    candidates = extract_candidates(detail)
    assert candidates == ['Євро']
    assert is_candidate_label('planeta', RawLabel(group='Тип гри', value='Євро'))
    assert not is_candidate_label('planeta', RawLabel(group='Кому', value='Другу'))
    assert not is_candidate_label('planeta', RawLabel(group='Тип гри', value='Знижка тижня'))


def test_seed_mapping_rows():
    detail = DetailRecord(
        site='desktopgames',
        game_name='Прадавній Жах',
        game_url='https://example.invalid/eh',
        description_raw='desc',
        labels_class_candidates=['амерітреш', 'кооперативні'],
    )
    rows = seed_mapping_rows([detail])
    assert rows[0]['mapping_status'] == 'seeded_auto'
    assert {row['normalized_class_uk'] for row in rows} == {'Амерітреш', 'Кооперативна'}


def test_merge_mapping_prunes_stale_seeded_rows_but_keeps_manual():
    existing = [
        {'site': 'desktopgames', 'raw_label': 'Старий шум', 'normalized_class_uk': 'Старий шум', 'mapping_status': 'seeded_auto'},
        {'site': 'desktopgames', 'raw_label': 'Ручний клас', 'normalized_class_uk': 'Ручний клас', 'mapping_status': 'manual'},
    ]
    seeded = [
        {'site': 'desktopgames', 'raw_label': 'Амерітреш', 'normalized_class_uk': 'Амерітреш', 'mapping_status': 'seeded_auto'},
    ]
    merged = merge_mapping(existing, seeded)
    assert ('desktopgames', 'Старий шум') not in {(row['site'], row['raw_label']) for row in merged}
    assert ('desktopgames', 'Ручний клас') in {(row['site'], row['raw_label']) for row in merged}


def test_fixture_candidates_are_cleaned_per_site():
    planeta = PlanetaScraper()
    planeta.client.fetch_soup = lambda url: load_soup('planeta', 'product')
    planeta_detail = planeta.fetch_detail(ListingRecord('planeta', 'Катан', 'https://planeta-igr.com/ua/katan-catan-ukr', 'fixture'))
    assert extract_candidates(planeta_detail) == ['Євро']

    desktop = DesktopGamesScraper()
    desktop.client.fetch_soup = lambda url: load_soup('desktopgames', 'product')
    desktop_detail = desktop.fetch_detail(ListingRecord('desktopgames', 'Прадавній Жах', 'https://desktopgames.com.ua/ua/eldritch-horror-ua.html', 'fixture'))
    assert extract_candidates(desktop_detail) == ['Кооперативна', 'На кубиках', 'Жахи Лавкрафта', 'Жахи', 'Детективи', 'Амерітреш', 'Горор']

    gameland = GamelandScraper()
    gameland.client.fetch_soup = lambda url: load_soup('gameland', 'product')
    gameland_detail = gameland.fetch_detail(ListingRecord('gameland', 'Бомбастери', 'https://gameland.com.ua/bomb-busters/', 'fixture'))
    assert extract_candidates(gameland_detail) == ['Тематичні', 'Сімейні', 'Прості', 'Кооперативна']


def test_canonical_groups_same_game_across_sites():
    records = [
        {'site': 'planeta', 'game_name': 'Катан (укр.)', 'game_url': 'https://a', 'description_raw': 'a', 'normalized_classes': ['Євро']},
        {'site': 'desktopgames', 'game_name': 'Настільна гра Катан / Catan', 'game_url': 'https://b', 'description_raw': 'b', 'normalized_classes': ['Для новачків']},
    ]
    canonical = build_canonical(records, aliases={})
    assert len(canonical) == 1
    assert set(canonical[0].normalized_classes) == {'Євро', 'Для новачків'}
    assert normalize_title('Настільна гра Катан / Catan') == normalize_title('Катан (укр.)')
