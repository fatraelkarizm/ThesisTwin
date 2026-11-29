"""Temuan merujuk halaman panduan prodi (config/guidelines/<prodi>.pdf), tanpa LLM."""

import pytest

from app.domain.guideline import find_refs
from app.services import guidelines
from tests.test_e2e_review import _upload
from tests.test_pdf import _pdf
from tests.test_projects_api import client  # noqa: F401  (fixture)
from tests.test_topics import RQ1, _doc, _rq_obj

GUIDE = [
    "DAFTAR ISI Tujuan Penelitian 4",
    "BAB I PENDAHULUAN memuat latar belakang dan rumusan masalah.",
    "Bagian tujuan penelitian wajib menjawab setiap rumusan masalah secara berurutan.",
]


def test_find_refs_skips_table_of_contents_and_returns_snippet():
    pages = {n: t for n, t in enumerate(GUIDE, start=1)}
    (ref,) = find_refs(pages, ["tujuan penelitian"])
    assert ref.page == 3 and "wajib menjawab" in ref.snippet


@pytest.fixture
def guideline_dir(tmp_path, monkeypatch):
    (tmp_path / "matematika.pdf").write_bytes(_pdf(GUIDE))
    monkeypatch.setattr(guidelines, "GUIDE_DIR", tmp_path)
    guidelines.pages_for.cache_clear()
    yield tmp_path
    guidelines.pages_for.cache_clear()


def test_findings_cite_the_program_guideline_page(client, guideline_dir):  # noqa: F811
    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")
    (finding,) = _rq_obj(client, _upload(client, pid, _doc(RQ1)))
    # Istilah pertama aturan ("tujuan penelitian") dulu, lalu "rumusan masalah" di halaman lain.
    assert [r["page"] for r in finding["guideline_refs"]] == [3, 2]
    assert "wajib menjawab" in finding["guideline_refs"][0]["snippet"]


def test_without_guideline_file_there_are_no_refs(client, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(guidelines, "GUIDE_DIR", tmp_path)
    guidelines.pages_for.cache_clear()
    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")
    (finding,) = _rq_obj(client, _upload(client, pid, _doc(RQ1)))
    assert finding["guideline_refs"] == []
    guidelines.pages_for.cache_clear()
