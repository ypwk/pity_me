from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class BannerType(str, Enum):
    CHARACTER = "character"
    WEAPON = "weapon"


@dataclass
class Tier:
    name: str
    display_label: Optional[str] = None
    caption: Optional[str] = None
    items: List[str] = field(default_factory=list)

    def label(self) -> str:
        return self.display_label or self.name


@dataclass
class TierList:
    title: str = "pity me"
    banner_type: BannerType = BannerType.CHARACTER
    theme_name: str = "wrapped-neon"
    tiers: List[Tier] = field(default_factory=list)

    @staticmethod
    def default() -> "TierList":
        return TierList(
            tiers=[
                Tier("S"),
                Tier("A"),
                Tier("B"),
                Tier("C"),
                Tier("F"),
            ]
        )

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "banner_type": self.banner_type.value,
            "theme_name": self.theme_name,
            "tiers": [
                {
                    "name": tier.name,
                    "display_label": tier.display_label,
                    "caption": tier.caption,
                    "items": list(tier.items),
                }
                for tier in self.tiers
            ],
        }

    @staticmethod
    def from_dict(data: dict) -> "TierList":
        tiers = [
            Tier(
                name=entry.get("name", ""),
                display_label=entry.get("display_label"),
                caption=entry.get("caption"),
                items=list(entry.get("items", [])),
            )
            for entry in data.get("tiers", [])
        ]
        banner_value = data.get("banner_type", BannerType.CHARACTER.value)
        return TierList(
            title=data.get("title", "pity me"),
            banner_type=BannerType(banner_value),
            theme_name=data.get("theme_name", "wrapped-neon"),
            tiers=tiers or TierList.default().tiers,
        )
