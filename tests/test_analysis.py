from __future__ import annotations

from pathlib import Path

from boardgames_stage1.analysis import compute_statistics
from boardgames_stage1.io_utils import append_jsonl, read_jsonl, reset_jsonl, sort_jsonl_in_place


def test_analysis_statistics_smoke():
    records = [
        {'normalized_classes': ['Євро', 'Для новачків']},
        {'normalized_classes': ['Євро']},
        {'normalized_classes': ['Кооперативна']},
    ]
    frequency_rows, co_rows, npmi_rows = compute_statistics(records)
    assert frequency_rows[0]['normalized_class_uk'] in {'Для новачків', 'Євро', 'Кооперативна'}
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
