from __future__ import annotations

import json
from pathlib import Path

from .models import TierList


def default_state_path() -> Path:
    return Path.cwd() / "tierlist.json"


def load_tierlist(path: Path | None = None) -> TierList:
    target = path or default_state_path()
    if not target.exists():
        return TierList.default()
    with target.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return TierList.from_dict(data)


def save_tierlist(tierlist: TierList, path: Path | None = None) -> None:
    target = path or default_state_path()
    with target.open("w", encoding="utf-8") as handle:
        json.dump(tierlist.to_dict(), handle, indent=2, ensure_ascii=False)
