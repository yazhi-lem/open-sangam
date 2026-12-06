"""Suite-wide isolation for runtime stores.

`/avai/ask` writes a research record after every answer (store/records.py).
Point that at a per-test SQLite file so the suite never touches the real
data/generated/avai_records.sqlite3 and tests cannot see each other's records.
"""

import pytest

from avai.store import records


@pytest.fixture(autouse=True)
def _isolated_research_records(tmp_path, monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS_DATABASE_URL", f"sqlite:///{tmp_path / 'records.sqlite3'}")
    monkeypatch.delenv("AVAI_RECORDS", raising=False)
    records.reset_engine()
    yield
    records.reset_engine()
