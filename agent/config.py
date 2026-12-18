"""Loads profile.yaml and companies.yaml from the project folder."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"


def _load_yaml(name: str) -> dict:
    path = ROOT / name
    if not path.exists():
        raise SystemExit(
            f"Missing {name}. "
            + ("Copy profile.example.yaml to profile.yaml and fill it in." if name == "profile.yaml" else "")
        )
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_profile() -> dict:
    profile = _load_yaml("profile.yaml")
    # `or` also covers a key that's present but left empty in the YAML.
    profile["keywords"] = profile.get("keywords") or {}
    profile["exclude"] = profile.get("exclude") or []
    profile["locations"] = profile.get("locations") or []
    profile["min_score"] = profile.get("min_score") or 0
    return profile


def load_companies() -> dict:
    companies = _load_yaml("companies.yaml")
    return {
        "greenhouse": companies.get("greenhouse") or [],
        "lever": companies.get("lever") or [],
    }
