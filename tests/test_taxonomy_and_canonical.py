from __future__ import annotations

from boardgames_stage1.canonical import build_canonical, normalize_title
from boardgames_stage1.models import DetailRecord, ListingRecord, RawLabel
from boardgames_stage1.scrapers.desktopgames import DesktopGamesScraper
from boardgames_stage1.scrapers.gameland import GamelandScraper
from boardgames_stage1.scrapers.planeta import PlanetaScraper
from boardgames_stage1.taxonomy import extract_candidates, is_candidate_label, merge_mapping, seed_mapping_rows
from tests.helpers import load_soup


def test_taxonomy_disables_planeta_candidates():
    detail = DetailRecord(
        site='planeta',
        game_name='Катан',
        game_url='https://example.invalid/katan',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='тип гри', value='євро'),
            RawLabel(group='видавець', value='Hobby World'),
        ],
    )
    candidates = extract_candidates(detail)
    assert candidates == []
    assert not is_candidate_label('planeta', RawLabel(group='тип гри', value='євро'))
    assert not is_candidate_label('planeta', RawLabel(group='видавець', value='Hobby World'))


def test_seed_mapping_rows_for_enabled_sites():
    detail = DetailRecord(
        site='desktopgames',
        game_name='Тестова гра',
        game_url='https://example.invalid/test',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='тип', value='абстрактні'),
            RawLabel(group='тип', value='карткові'),
        ],
    )
    rows = seed_mapping_rows([detail])
    assert all(row['mapping_status'] == 'seeded_auto' for row in rows)
    assert {row['canonical_label'] for row in rows} == {'абстрактні', 'карткові'}


def test_semantic_normalization_merges_synonyms_and_variants():
    detail = DetailRecord(
        site='desktopgames',
        game_name='franchise case',
        game_url='https://example.invalid/franchise',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='за тематикою', value='Зоряні війни'),
            RawLabel(group='за тематикою', value='Star Wars'),
            RawLabel(group='за тематикою', value='D&D'),
            RawLabel(group='за тематикою', value='Dungeons & Dragons (DnD)'),
        ],
    )
    assert extract_candidates(detail) == ['star wars', 'dungeons & dragons']


def test_new_whitelist_classes_cover_speed_and_memory_tags():
    detail = DetailRecord(
        site='desktopgames',
        game_name='memory and reaction case',
        game_url='https://example.invalid/memory-reaction',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='тип', value='на швидкість та реакцію'),
            RawLabel(group='тип', value="ігри на пам'ять"),
        ],
    )
    assert extract_candidates(detail) == ['на швидкість та реакцію', "ігри на пам'ять"]
    rows = seed_mapping_rows([detail])
    assert {row['canonical_label'] for row in rows} == {'швидкість і реакція', "ігри на пам'ять"}


def test_merge_mapping_manual_overrides_replace_generated_rows_for_same_raw_key():
    existing = [
        {
            'site': 'desktopgames',
            'raw_group': 'карткові ігри',
            'raw_label': 'пасьянс',
            'is_game_class_candidate': 'true',
            'canonical_label': 'карткові',
            'canonical_type': 'class',
            'mapping_status': 'mapped_manual',
            'mapping_note': 'manual override',
            'mapped_by': 'manual',
            'confidence': '0.85',
            'context_rule': '',
        },
        {
            'site': 'desktopgames',
            'raw_group': 'карткові ігри',
            'raw_label': 'пасьянс',
            'is_game_class_candidate': 'true',
            'canonical_label': 'логічні',
            'canonical_type': 'class',
            'mapping_status': 'mapped_manual',
            'mapping_note': 'manual override',
            'mapped_by': 'manual',
            'confidence': '0.70',
            'context_rule': '',
        },
    ]
    seeded = [
        {
            'site': 'desktopgames',
            'raw_group': 'карткові ігри',
            'raw_label': 'пасьянс',
            'is_game_class_candidate': 'false',
            'canonical_label': '',
            'canonical_type': '',
            'mapping_status': 'filtered_noise',
            'mapping_note': '',
            'mapped_by': 'auto',
            'confidence': '1.00',
            'context_rule': '',
        },
        {
            'site': 'desktopgames',
            'raw_group': 'тип',
            'raw_label': 'кооперативні',
            'is_game_class_candidate': 'true',
            'canonical_label': 'кооперативні',
            'canonical_type': 'class',
            'mapping_status': 'seeded_auto',
            'mapping_note': '',
            'mapped_by': 'auto',
            'confidence': '0.70',
            'context_rule': '',
        },
    ]
    merged = merge_mapping(existing, seeded)
    solitaire_rows = [
        row for row in merged if (row['site'], row['raw_group'], row['raw_label']) == ('desktopgames', 'карткові ігри', 'пасьянс')
    ]
    assert {row['canonical_label'] for row in solitaire_rows} == {'карткові', 'логічні'}
    assert {row['mapping_status'] for row in solitaire_rows} == {'mapped_manual'}
    assert ('desktopgames', 'тип', 'кооперативні') in {(row['site'], row['raw_group'], row['raw_label']) for row in merged}


def test_fixture_candidates_are_cleaned_per_site():
    planeta = PlanetaScraper()
    planeta.client.fetch_soup = lambda url: load_soup('planeta', 'product')
    planeta_detail = planeta.fetch_detail(ListingRecord('planeta', 'Катан', 'https://planeta-igr.com/ua/katan-catan-ukr', 'fixture'))
    assert extract_candidates(planeta_detail) == []

    desktop = DesktopGamesScraper()
    desktop.client.fetch_soup = lambda url: load_soup('desktopgames', 'product')
    desktop_detail = desktop.fetch_detail(ListingRecord('desktopgames', 'Жах Аркгема', 'https://desktopgames.com.ua/ua/eldritch-horror-ua.html', 'fixture'))
    assert extract_candidates(desktop_detail)

    gameland = GamelandScraper()
    gameland.client.fetch_soup = lambda url: load_soup('gameland', 'product')
    gameland_detail = gameland.fetch_detail(ListingRecord('gameland', 'Bomb Busters', 'https://gameland.com.ua/bomb-busters/', 'fixture'))
    assert extract_candidates(gameland_detail)


def test_canonical_groups_same_game_across_sites_without_planeta_classes():
    records = [
        {'site': 'planeta', 'game_name': 'Катан (укр.)', 'game_url': 'https://a', 'description_raw': 'a', 'normalized_classes': []},
        {
            'site': 'desktopgames',
            'game_name': 'Катан / Catan',
            'game_url': 'https://b',
            'description_raw': 'b',
            'normalized_classes': ['стратегічні'],
            'normalized_mechanics': ['торгівля'],
        },
    ]
    canonical = build_canonical(records, aliases={})
    assert len(canonical) == 1
    assert canonical[0].normalized_classes == ['стратегічні']
    assert canonical[0].normalized_mechanics == ['торгівля']
    assert normalize_title('Катан / Catan') == normalize_title('Катан (укр.)')
