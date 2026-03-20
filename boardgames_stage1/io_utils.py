from __future__ import annotations

import csv
import io
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterable


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def create_backup(path: Path) -> Path | None:
    if not path.exists() or path.stat().st_size == 0:
        return None
    backup_dir = path.parent / 'backups'
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime('%Y%m%dT%H%M%S%fZ')
    backup_path = backup_dir / f'{path.name}.{timestamp}.bak'
    shutil.copy2(path, backup_path)
    return backup_path


def reset_jsonl(path: Path) -> None:
    ensure_parent(path)
    create_backup(path)
    path.write_text('', encoding='utf-8')


def append_jsonl(path: Path, rows: Iterable[dict]) -> None:
    ensure_parent(path)
    with path.open('a', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')


def _jsonl_text(rows: Iterable[dict]) -> str:
    return ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)


def _csv_text(rows: Iterable[dict], fieldnames: list[str]) -> str:
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def _write_text_if_changed(path: Path, content: str) -> bool:
    ensure_parent(path)
    if path.exists():
        with path.open('r', encoding='utf-8', newline='') as handle:
            current = handle.read()
        if current == content:
            return False
        create_backup(path)
    path.write_text(content, encoding='utf-8', newline='')
    return True


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    _write_text_if_changed(path, _jsonl_text(rows))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open('r', encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def sort_jsonl_in_place(path: Path, sort_key) -> list[dict]:
    rows = read_jsonl(path)
    rows.sort(key=sort_key)
    write_jsonl(path, rows)
    return rows


def write_csv(path: Path, rows: Iterable[dict], fieldnames: list[str]) -> None:
    _write_text_if_changed(path, _csv_text(rows, fieldnames))


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open('r', encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))
