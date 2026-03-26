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
    assert candidates == ['євро']
    assert is_candidate_label('planeta', RawLabel(group='Тип гри', value='Євро'))
    assert not is_candidate_label('planeta', RawLabel(group='Кому', value='Другу'))
    assert not is_candidate_label('planeta', RawLabel(group='Тип гри', value='Знижка тижня'))


def test_seed_mapping_rows():
    detail = DetailRecord(
        site='desktopgames',
        game_name='Прадавній Жах',
        game_url='https://example.invalid/eh',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='Стратегії', value='Амерітреш'),
            RawLabel(group='Режим гри', value='Кооперативний (команда проти гри)'),
        ],
    )
    rows = seed_mapping_rows([detail])
    assert all(row['mapping_status'] == 'seeded_auto' for row in rows)
    assert {row['canonical_label'] for row in rows} == {'амерітреш', 'кооперативні'}


def test_semantic_normalization_merges_synonyms_and_variants():
    detail = DetailRecord(
        site='desktopgames',
        game_name='franchise case',
        game_url='https://example.invalid/franchise',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='За тематикою', value='Зоряні Війни'),
            RawLabel(group='За тематикою', value='Star Wars'),
            RawLabel(group='За тематикою', value='D&D'),
            RawLabel(group='За тематикою', value='Dungeons & Dragons (DnD)'),
        ],
    )
    assert extract_candidates(detail) == ['star wars', 'dungeons & dragons']


def test_new_whitelist_classes_cover_speed_and_memory_tags():
    detail = DetailRecord(
        site='planeta',
        game_name='memory and reaction case',
        game_url='https://example.invalid/memory-reaction',
        description_raw='desc',
        labels_raw=[
            RawLabel(group='Тип гри', value='На швидкість та реакцію'),
            RawLabel(group='Тип гри', value="Тренуємо пам'ять"),
        ],
    )
    assert extract_candidates(detail) == ['на швидкість та реакцію', "тренуємо пам'ять"]
    rows = seed_mapping_rows([detail])
    assert {row['canonical_label'] for row in rows} == {'швидкість і реакція', "ігри на пам'ять"}


def test_merge_mapping_whitelists_legacy_canonical_labels_and_keeps_manual_rows():
    existing = [
        {'site': 'desktopgames', 'raw_group': 'тип', 'raw_label': 'Star Wars', 'is_game_class_candidate': 'true', 'canonical_label': 'Star Wars', 'canonical_type': 'class', 'mapping_status': 'seeded_auto', 'mapping_note': '', 'mapped_by': 'legacy_import', 'confidence': '', 'context_rule': ''},
        {'site': 'desktopgames', 'raw_group': 'тип', 'raw_label': 'ручний клас', 'is_game_class_candidate': 'true', 'canonical_label': 'Ручний Клас', 'canonical_type': 'class', 'mapping_status': 'manual', 'mapping_note': '', 'mapped_by': 'manual', 'confidence': '', 'context_rule': ''},
    ]
    seeded = [
        {'site': 'desktopgames', 'raw_group': 'стратегії', 'raw_label': 'амерітреш', 'is_game_class_candidate': 'true', 'canonical_label': 'амерітреш', 'canonical_type': 'class', 'mapping_status': 'seeded_auto', 'mapping_note': '', 'mapped_by': 'auto', 'confidence': '0.70', 'context_rule': ''},
    ]
    merged = merge_mapping(existing, seeded)
    assert ('desktopgames', 'стратегії', 'амерітреш') in {(row['site'], row['raw_group'], row['raw_label']) for row in merged}
    star_wars_rows = [row for row in merged if (row['site'], row['raw_group'], row['raw_label']) == ('desktopgames', 'тип', 'star wars')]
    assert {row['canonical_label'] for row in star_wars_rows} == {'космос', 'фантастика'}
    manual_row = next(row for row in merged if (row['site'], row['raw_group'], row['raw_label']) == ('desktopgames', 'тип', 'ручний клас'))
    assert manual_row['mapping_status'] == 'needs_review'
    assert manual_row['canonical_label'] == ''


def test_merge_mapping_can_recover_previous_filtered_noise_when_whitelist_rules_exist():
    existing = [
        {'site': 'desktopgames', 'raw_group': 'тип', 'raw_label': 'на асоціації', 'is_game_class_candidate': 'false', 'canonical_label': '', 'canonical_type': '', 'mapping_status': 'filtered_noise', 'mapping_note': 'auto mapping dropped because canonical label is outside whitelist', 'mapped_by': 'auto', 'confidence': '1.00', 'context_rule': ''},
    ]
    merged = merge_mapping(existing, [])
    assert len(merged) == 1
    assert merged[0]['is_game_class_candidate'] == 'true'
    assert merged[0]['canonical_label'] == 'асоціативні'
    assert merged[0]['mapping_status'] == 'seeded_auto'


def test_fixture_candidates_are_cleaned_per_site():
    planeta = PlanetaScraper()
    planeta.client.fetch_soup = lambda url: load_soup('planeta', 'product')
    planeta_detail = planeta.fetch_detail(ListingRecord('planeta', 'Катан', 'https://planeta-igr.com/ua/katan-catan-ukr', 'fixture'))
    assert extract_candidates(planeta_detail) == ['євро']

    desktop = DesktopGamesScraper()
    desktop.client.fetch_soup = lambda url: load_soup('desktopgames', 'product')
    desktop_detail = desktop.fetch_detail(ListingRecord('desktopgames', 'Прадавній Жах', 'https://desktopgames.com.ua/ua/eldritch-horror-ua.html', 'fixture'))
    desktop_candidates = set(extract_candidates(desktop_detail))
    assert {'амерітреш', 'кооперативна гра', 'жахи', 'детективи'}.issubset(desktop_candidates)
    assert 'на кубиках' not in desktop_candidates

    gameland = GamelandScraper()
    gameland.client.fetch_soup = lambda url: load_soup('gameland', 'product')
    gameland_detail = gameland.fetch_detail(ListingRecord('gameland', 'Бомбастери', 'https://gameland.com.ua/bomb-busters/', 'fixture'))
    gameland_candidates = set(extract_candidates(gameland_detail))
    assert {'сімейні', 'кооперативна гра'}.issubset(gameland_candidates)
    assert 'тематичні' not in gameland_candidates
    assert 'прості' not in gameland_candidates


def test_canonical_groups_same_game_across_sites():
    records = [
        {'site': 'planeta', 'game_name': 'Катан (укр.)', 'game_url': 'https://a', 'description_raw': 'a', 'normalized_classes': ['євро']},
        {'site': 'desktopgames', 'game_name': 'Настільна гра Катан / Catan', 'game_url': 'https://b', 'description_raw': 'b', 'normalized_classes': ['сімейні'], 'normalized_mechanics': ['драфт']},
    ]
    canonical = build_canonical(records, aliases={})
    assert len(canonical) == 1
    assert set(canonical[0].normalized_classes) == {'євро', 'сімейні'}
    assert canonical[0].normalized_mechanics == ['драфт']
    assert normalize_title('Настільна гра Катан / Catan') == normalize_title('Катан (укр.)')
