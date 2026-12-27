"""Paths and settings, all read from the environment."""

import os
from pathlib import Path

ROOT = Path(os.environ.get("GRIDMISS_HOME", Path(__file__).resolve().parent.parent))


def data_dir() -> Path:
    return Path(os.environ.get("GRIDMISS_DATA", ROOT / "data"))


def duckdb_path() -> Path:
    return Path(os.environ.get("DUCKDB_PATH", data_dir() / "gridmiss.duckdb"))


def site_data_dir() -> Path:
    return Path(os.environ.get("SITE_DATA_DIR", ROOT / "site" / "data"))


def warehouse() -> str:
    return os.environ.get("WAREHOUSE", "duckdb")


def eia_api_key() -> str | None:
    return os.environ.get("EIA_API_KEY") or None


def eia_source() -> str:
    """`api` needs a key. `bulk` is EIA's daily public dump of the same series."""
    choice = os.environ.get("EIA_SOURCE", "auto")
    if choice == "auto":
        return "api" if eia_api_key() else "bulk"
    if choice not in ("api", "bulk"):
        raise ValueError(f"EIA_SOURCE must be auto, api or bulk, not {choice!r}")
    return choice
