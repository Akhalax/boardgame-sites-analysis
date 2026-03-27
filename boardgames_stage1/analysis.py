from __future__ import annotations

import csv
import math
from collections import Counter
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .io_utils import ensure_parent


def _matrix(classes: list[str], records: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    index = {name: idx for idx, name in enumerate(classes)}
    freq = np.zeros(len(classes), dtype=float)
    co = np.zeros((len(classes), len(classes)), dtype=float)
    for record in records:
        present = sorted({index[label] for label in record.get('normalized_classes', []) if label in index})
        for idx in present:
            freq[idx] += 1
        for left in present:
            for right in present:
                co[left, right] += 1
    return freq, co


def compute_statistics(records: list[dict]) -> tuple[list[dict], list[list[str]], list[list[str]]]:
    counter = Counter()
    for record in records:
        counter.update(record.get('normalized_classes', []))
    classes = sorted(counter)
    frequency_rows = [{'normalized_class_uk': name, 'count': int(counter[name])} for name in classes]
    freq, co = _matrix(classes, records)
    total = max(len(records), 1)
    npmi = np.zeros_like(co)
    probs = freq / total
    for i in range(len(classes)):
        for j in range(len(classes)):
            pxy = co[i, j] / total
            if pxy <= 0 or probs[i] <= 0 or probs[j] <= 0:
                npmi[i, j] = 0.0
            else:
                pmi = math.log(pxy / (probs[i] * probs[j]))
                npmi[i, j] = pmi / (-math.log(pxy))
    co_rows = [['normalized_class_uk', *classes]]
    npmi_rows = [['normalized_class_uk', *classes]]
    for idx, name in enumerate(classes):
        co_rows.append([name, *[str(int(value)) for value in co[idx]]])
        npmi_rows.append([name, *[f'{value:.6f}' for value in npmi[idx]]])
    return frequency_rows, co_rows, npmi_rows


def write_matrix_csv(path: Path, rows: list[list[str]]) -> None:
    ensure_parent(path)
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)


def plot_frequency(path: Path, rows: list[dict]) -> None:
    ensure_parent(path)
    top = rows[:20]
    labels = [row['normalized_class_uk'] for row in top]
    values = [row['count'] for row in top]
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.barh(labels[::-1], values[::-1], color='#4b8bbe')
    ax.set_title('Частота класів')
    ax.set_xlabel('Кількість ігор')
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_npmi(path: Path, rows: list[list[str]]) -> None:
    ensure_parent(path)
    labels = rows[0][1:]
    data = np.array([[float(value) for value in row[1:]] for row in rows[1:]], dtype=float)
    fig, ax = plt.subplots(figsize=(12, 10))
    image = ax.imshow(data, cmap='viridis')
    ax.set_xticks(range(len(labels)), labels=labels, rotation=90)
    ax.set_yticks(range(len(labels)), labels=labels)
    ax.set_title('NPMI класів')
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
