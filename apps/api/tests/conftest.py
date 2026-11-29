import pytest


@pytest.fixture(autouse=True)
def _no_real_llm(monkeypatch):
    """Tidak ada test yang memanggil LLM sungguhan (docs/worktree.md §10), walau .env berisi kunci.
    Test yang butuh LLM memasang klien palsu sendiri."""
    monkeypatch.setattr("app.llm.provider.configured_client", lambda: None)
