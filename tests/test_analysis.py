from __future__ import annotations

from pathlib import Path

from boardgames_stage1.analysis import compute_statistics
from boardgames_stage1.io_utils import append_jsonl, create_backup, read_jsonl, reset_jsonl, sort_jsonl_in_place, write_csv, write_jsonl
from boardgames_stage1.pipeline import _dedupe_rows


def test_analysis_statistics_smoke():
    records = [
        {'normalized_classes': ['євро', 'для компанії']},
        {'normalized_classes': ['євро']},
        {'normalized_classes': ['кооперативна']},
    ]
    frequency_rows, co_rows, npmi_rows = compute_statistics(records)
    assert frequency_rows[0]['normalized_class_uk'] in {'для компанії', 'євро', 'кооперативна'}
    assert co_rows[0][0] == 'normalized_class_uk'
    assert npmi_rows[0][0] == 'normalized_class_uk'
    assert len(co_rows) == len(npmi_rows)


def test_jsonl_append_and_sort(tmp_path: Path):
    path = tmp_path / 'records.jsonl'
    reset_jsonl(path)
    append_jsonl(path, [{'site': 'gameland', 'game_name': 'B'}, {'site': 'desktopgames', 'game_name': 'C'}])
    append_jsonl(path, [{'site': 'desktopgames', 'game_name': 'A'}])
    rows = sort_jsonl_in_place(path, lambda row: (row['site'], row['game_name']))
    assert rows == [
        {'site': 'desktopgames', 'game_name': 'A'},
        {'site': 'desktopgames', 'game_name': 'C'},
        {'site': 'gameland', 'game_name': 'B'},
    ]
    assert read_jsonl(path) == rows


def test_dedupe_rows_uses_stable_key():
    rows = [
        {'site': 'gameland', 'game_url': 'https://example/a', 'game_name': 'A1'},
        {'site': 'gameland', 'game_url': 'https://example/a', 'game_name': 'A2'},
        {'site': 'gameland', 'game_url': 'https://example/b', 'game_name': 'B'},
    ]
    deduped = _dedupe_rows(rows, lambda row: (row['site'], row['game_url']))
    assert len(deduped) == 2
    assert {row['game_url'] for row in deduped} == {'https://example/a', 'https://example/b'}


def test_create_backup_for_existing_jsonl(tmp_path: Path):
    path = tmp_path / 'records.jsonl'
    path.write_text('{"a":1}\n', encoding='utf-8')
    backup = create_backup(path)
    assert backup is not None
    assert backup.exists()
    assert backup.parent.name == 'backups'
    assert backup.read_text(encoding='utf-8') == '{"a":1}\n'


def test_reset_jsonl_creates_backup(tmp_path: Path):
    path = tmp_path / 'records.jsonl'
    path.write_text('{"a":1}\n', encoding='utf-8')
    reset_jsonl(path)
    backups = list((tmp_path / 'backups').glob('records.jsonl.*.bak'))
    assert len(backups) == 1
    assert path.read_text(encoding='utf-8') == ''


def test_write_csv_creates_backup_on_change(tmp_path: Path):
    path = tmp_path / 'taxonomy.csv'
    path.write_text('old,data\n', encoding='utf-8')
    write_csv(path, [{'site': 'gameland', 'raw_label': 'X'}], ['site', 'raw_label'])
    backups = list((tmp_path / 'backups').glob('taxonomy.csv.*.bak'))
    assert len(backups) == 1


def test_write_csv_skips_backup_when_content_is_unchanged(tmp_path: Path):
    path = tmp_path / 'taxonomy.csv'
    write_csv(path, [{'site': 'gameland', 'raw_label': 'X'}], ['site', 'raw_label'])
    write_csv(path, [{'site': 'gameland', 'raw_label': 'X'}], ['site', 'raw_label'])
    backups = list((tmp_path / 'backups').glob('taxonomy.csv.*.bak'))
    assert backups == []


def test_write_jsonl_skips_backup_when_content_is_unchanged(tmp_path: Path):
    path = tmp_path / 'records.jsonl'
    rows = [{'site': 'gameland', 'game_name': 'Bomb Busters'}]
    write_jsonl(path, rows)
    write_jsonl(path, rows)
    backups = list((tmp_path / 'backups').glob('records.jsonl.*.bak'))
    assert backups == []
