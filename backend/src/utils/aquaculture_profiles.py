import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


_CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"
_PROFILE_FILES_GLOB = "*_thresholds.json"


def _normalize(value: str | None) -> str:
    if not value:
        return ""
    normalized = re.sub(r"[^a-z0-9]+", "_", value.strip().lower())
    return normalized.strip("_")


@lru_cache(maxsize=1)
def load_profiles() -> dict[str, Any]:
    if not _CONFIG_DIR.exists():
        return {}

    normalized_profiles: dict[str, Any] = {}
    profile_files = sorted(_CONFIG_DIR.glob(_PROFILE_FILES_GLOB))
    for profile_path in profile_files:
        with profile_path.open("r", encoding="utf-8") as file:
            raw = json.load(file)

        for aquaculture_type, species_map in raw.items():
            normalized_type = _normalize(aquaculture_type)
            if normalized_type not in normalized_profiles:
                normalized_profiles[normalized_type] = {}
            for species, thresholds in (species_map or {}).items():
                normalized_profiles[normalized_type][_normalize(species)] = thresholds

    return normalized_profiles


def get_all_profiles() -> dict[str, Any]:
    return load_profiles()


def get_profile(aquaculture_type: str | None, species: str | None) -> dict[str, Any] | None:
    profiles = load_profiles()
    normalized_type = _normalize(aquaculture_type)
    type_profiles = profiles.get(normalized_type)
    if not type_profiles:
        if normalized_type.endswith("s"):
            type_profiles = profiles.get(normalized_type[:-1])
        else:
            type_profiles = profiles.get(f"{normalized_type}s")
    if not type_profiles:
        return None

    if species:
        return type_profiles.get(_normalize(species))

    if len(type_profiles) == 1:
        return next(iter(type_profiles.values()))

    return None
