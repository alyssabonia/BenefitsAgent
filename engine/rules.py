"""Load the rules config and check freshness."""
from __future__ import annotations

import datetime as dt
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_RULES = Path(__file__).parent / "rules" / "ma_2026.yaml"


@lru_cache(maxsize=8)
def _load(path: str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    _validate(data)
    return data


def load_rules(path: str | Path | None = None) -> dict[str, Any]:
    return _load(str(path or DEFAULT_RULES))


REQUIRED_PROGRAM_KEYS = {"valid_from", "valid_until", "verification", "sources"}
PROGRAM_IDS = (
    "snap", "wic", "masshealth", "childcare",
    "eitc_federal", "ma_eitc", "ma_cftc", "heating",
)


def _validate(data: dict[str, Any]) -> None:
    for key in ("meta", "fpl", "programs"):
        if key not in data:
            raise ValueError(f"rules missing '{key}'")
    for pid in PROGRAM_IDS:
        block = data["programs"].get(pid)
        if block is None:
            raise ValueError(f"rules missing program '{pid}'")
        missing = REQUIRED_PROGRAM_KEYS - block.keys()
        if missing:
            raise ValueError(f"program '{pid}' missing {sorted(missing)}")
        if not block["sources"]:
            raise ValueError(f"program '{pid}' needs at least one source link")
        if block["verification"] not in {"checked", "user_provided", "needs_verify"}:
            raise ValueError(f"program '{pid}' has unknown verification")


def _as_date(v: Any) -> dt.date:
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))


def is_out_of_date(block: dict[str, Any], today: dt.date) -> bool:
    return not (_as_date(block["valid_from"]) <= today <= _as_date(block["valid_until"]))
