from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from PIL import ImageFont


@dataclass
class Theme:
    name: str
    background: dict
    card: dict
    text: dict
    accents: List[str]
    fonts: dict


class ThemeManager:
    def __init__(self, theme_dir: Path):
        self.theme_dir = theme_dir
        self.theme_dir.mkdir(parents=True, exist_ok=True)

    def list_themes(self) -> List[str]:
        return sorted(p.stem for p in self.theme_dir.glob("*.json"))

    def load(self, name: str) -> Theme:
        path = self.theme_dir / f"{name}.json"
        if not path.exists():
            available = self.list_themes()
            if available:
                path = self.theme_dir / f"{available[0]}.json"
            else:
                raise FileNotFoundError("No themes available.")
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return Theme(
            name=data.get("name", path.stem),
            background=data.get("background", {}),
            card=data.get("card", {}),
            text=data.get("text", {}),
            accents=data.get("accents", []),
            fonts=data.get("fonts", {}),
        )


class FontManager:
    def __init__(self, font_paths: Dict[str, str] | None = None):
        self.font_paths = font_paths or {}

    def resolve(self, name: str | None, size: int) -> ImageFont.FreeTypeFont:
        if name is None:
            return ImageFont.load_default()
        if name in self.font_paths:
            return ImageFont.truetype(self.font_paths[name], size=size)
        for candidate in self._default_font_candidates(name):
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
        return ImageFont.load_default()

    def _default_font_candidates(self, name: str) -> List[str]:
        windows_fonts = Path("C:/Windows/Fonts")
        name_lower = name.lower()
        mapping = {
            "impact": ["impact.ttf"],
            "arial": ["arial.ttf"],
            "arial black": ["ariblk.ttf"],
            "arial italic": ["ariali.ttf"],
            "arial bold": ["arialbd.ttf"],
            "times": ["times.ttf", "timesbd.ttf"],
        }
        candidates = mapping.get(name_lower, [f"{name}.ttf"])
        return [str(windows_fonts / candidate) for candidate in candidates]
