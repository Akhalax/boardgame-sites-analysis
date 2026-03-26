from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class RawLabel:
    group: str
    value: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class ListingRecord:
    site: str
    game_name: str
    game_url: str
    listing_source: str
    exclusion_flag: bool = False
    exclusion_reason: str = ''

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DetailRecord:
    site: str
    game_name: str
    game_url: str
    description_raw: str
    labels_raw: list[RawLabel] = field(default_factory=list)
    labels_class_candidates: list[str] = field(default_factory=list)
    normalized_classes: list[str] = field(default_factory=list)
    normalized_mechanics: list[str] = field(default_factory=list)
    exclusion_flag: bool = False
    exclusion_reason: str = ''
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload['labels_raw'] = [label.to_dict() for label in self.labels_raw]
        return payload


@dataclass(slots=True)
class CanonicalRecord:
    canonical_game_id: str
    canonical_name: str
    normalized_classes: list[str]
    description_raw: str
    source_records: list[dict[str, str]]
    normalized_mechanics: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
