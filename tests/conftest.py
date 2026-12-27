import pytest


@pytest.fixture
def home(tmp_path, monkeypatch):
    """An empty data folder and warehouse for one test."""
    monkeypatch.setenv("GRIDMISS_DATA", str(tmp_path))
    monkeypatch.setenv("DUCKDB_PATH", str(tmp_path / "t.duckdb"))
    monkeypatch.setenv("SITE_DATA_DIR", str(tmp_path / "site"))
    return tmp_path
