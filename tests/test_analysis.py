from __future__ import annotations

from boardgames_stage1.analysis import compute_statistics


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
