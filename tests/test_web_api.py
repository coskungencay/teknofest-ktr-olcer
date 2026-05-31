"""Web API testleri (FastAPI TestClient)."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from ktr_olcer.web.app import create_app  # noqa: E402
from ktr_olcer.web.result_normalizer import normalize  # noqa: E402
from ktr_olcer.web.storage import Storage, safe_filename  # noqa: E402


@pytest.fixture()
def client_and_storage(tmp_path):
    storage = Storage(tmp_path / "reports", tmp_path / "uploads")
    app = create_app(storage)
    return TestClient(app), storage


def test_health(client_and_storage):
    client, _ = client_and_storage
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and body["app"] == "KTR Ölçer"


def test_invalid_extension(client_and_storage):
    client, _ = client_and_storage
    r = client.post(
        "/api/analyze",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 422


def test_analyze_and_full_flow(client_and_storage, good_docx):
    client, _ = client_and_storage
    data = good_docx.read_bytes()
    r = client.post(
        "/api/analyze",
        files={"file": (good_docx.name, data, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"enable_llm": "false", "strict_mode": "true"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    aid = body["analysis_id"]
    result = body["result"]

    # Normalized shape anahtarları.
    for key in ("meta", "score", "sections", "requirements", "risks", "actions", "downloads"):
        assert key in result
    assert result["score"]["max"] == 551
    assert result["score"]["earned"] > 0
    assert len(result["sections"]) == 13
    assert len(result["requirements"]) == 95
    # VII.vi kritik risk olmalı (12 m/s).
    vii6 = next(r for r in result["requirements"] if r["id"] == "VII.vi")
    assert vii6["risk_level"] == "critical"
    assert any(rk["requirement_id"] == "VII.vi" for rk in result["risks"])
    assert result["actions"] and result["actions"][0]["priority"] == 1

    # Geçmiş listesi.
    lst = client.get("/api/analyses").json()
    assert any(item["analysis_id"] == aid for item in lst)

    # Tekil sonuç.
    got = client.get(f"/api/analyses/{aid}")
    assert got.status_code == 200 and got.json()["meta"]["analysis_id"] == aid

    # İndirmeler.
    for fmt, ctype in [("json", "application/json"), ("md", "text/markdown"), ("html", "text/html")]:
        d = client.get(f"/api/analyses/{aid}/download/{fmt}")
        assert d.status_code == 200
        assert ctype.split("/")[1] in d.headers.get("content-type", "")

    # Silme.
    dele = client.delete(f"/api/analyses/{aid}")
    assert dele.status_code == 200 and dele.json()["deleted"] is True
    assert client.get(f"/api/analyses/{aid}").status_code == 404


def test_download_invalid_format(client_and_storage, good_docx):
    client, _ = client_and_storage
    r = client.post("/api/analyze", files={"file": (good_docx.name, good_docx.read_bytes())})
    aid = r.json()["analysis_id"]
    assert client.get(f"/api/analyses/{aid}/download/pdf").status_code == 400


def test_get_missing_analysis(client_and_storage):
    client, _ = client_and_storage
    assert client.get("/api/analyses/yok_boyle_bir_id").status_code == 404


def test_normalizer_shape_unit():
    report = {
        "metadata": {"rubric_version": "a1_ktr_2026", "tool_version": "0.1.0", "llm_used": False},
        "summary": {
            "estimated_points": 30.0, "max_points": 56.0, "percentage": 53.6,
            "confidence": 0.8, "critical_risk_count": 1, "missing_answer_count": 1,
            "placeholder_count": 0, "category_detected": "A1",
        },
        "sections": [{
            "section_id": "VII", "title": "Aerodinamik", "estimated_points": 30.0, "max_points": 56.0,
            "requirements": [{
                "requirement_id": "VII.vi", "section_id": "VII", "label": "Rampadan çıkış hızı",
                "max_points": 10.0, "estimated_points": 0.0, "confidence": 0.91, "status": "critical_risk",
                "reasons": ["12 m/s tespit edildi."], "missing_items": [], "improvement_suggestions": ["≥15 m/s yapın."],
                "critical_risks": ["Rampadan çıkış hızı 12 m/s."], "evidence_snippets": ["... 12 m/s ..."],
                "is_unscored": False, "scored_by": "heuristic",
            }],
        }],
        "critical_risks": [{"requirement_id": "VII.vi", "severity": "critical",
                            "message": "Rampadan çıkış hızı 12 m/s.", "action": "≥15 m/s yapın."}],
        "quick_wins": [], "filename_checks": {"ktr_filename_valid": True, "detected_filename": "x_KTR.pdf", "issues": []},
        "attachments_checks": {"checklist_found": True, "mass_budget_found": True, "openrocket_output_found": True, "issues": []},
        "executive_summary": "özet",
    }
    n = normalize(report, analysis_id="t1", filename="x.docx", created_at="2026-05-31T00:00:00")
    assert n["score"]["confidence"] == 80
    assert n["sections"][0]["status"] == "critical"
    req = n["requirements"][0]
    assert req["risk_level"] == "critical" and req["percent"] == 0.0
    assert n["actions"][0]["priority"] == 1
    assert n["downloads"]["json"].endswith("/download/json")


def test_malformed_id_returns_404_not_500(client_and_storage):
    # '...' -> _safe_id boş -> ValueError; handler 404'e çevirmeli (500 değil).
    client, _ = client_and_storage
    assert client.get("/api/analyses/...").status_code == 404
    assert client.get("/api/analyses/.../download/json").status_code == 404
    assert client.delete("/api/analyses/...").status_code == 404


def test_tckn_masked_in_api_result(client_and_storage, good_docx):
    # good_docx III.iii cevabı '12345678901' içerir; API sonucunda maskelenmeli.
    client, _ = client_and_storage
    import json as _json
    r = client.post("/api/analyze", files={"file": (good_docx.name, good_docx.read_bytes())})
    result = r.json()["result"]
    blob = _json.dumps(result, ensure_ascii=False)
    assert "12345678901" not in blob
    assert "123******01" in blob  # maskelenmiş hali


def test_list_resilient_to_unparseable_dir(client_and_storage):
    client, storage = client_and_storage
    (storage.reports_dir / "...").mkdir(parents=True, exist_ok=True)  # ayrıştırılamayan ad
    r = client.get("/api/analyses")
    assert r.status_code == 200 and isinstance(r.json(), list)


def test_actions_sorted_by_gain_within_priority():
    # İki P2 (eksik) madde: büyük kayıplı önce gelmeli (alfabetik değil).
    report = {
        "metadata": {}, "summary": {"estimated_points": 0, "max_points": 25, "percentage": 0,
                                     "confidence": 0.5, "critical_risk_count": 0,
                                     "missing_answer_count": 2, "placeholder_count": 0, "category_detected": "A1"},
        "sections": [{"section_id": "Z", "title": "Z", "estimated_points": 0, "max_points": 25, "requirements": [
            {"requirement_id": "Z.a", "section_id": "Z", "label": "Az kazanç", "max_points": 5,
             "estimated_points": 0, "confidence": 0.5, "status": "missing", "reasons": [], "missing_items": [],
             "improvement_suggestions": ["x"], "critical_risks": [], "evidence_snippets": [], "is_unscored": False, "scored_by": "h"},
            {"requirement_id": "Z.b", "section_id": "Z", "label": "Çok kazanç", "max_points": 20,
             "estimated_points": 0, "confidence": 0.5, "status": "missing", "reasons": [], "missing_items": [],
             "improvement_suggestions": ["y"], "critical_risks": [], "evidence_snippets": [], "is_unscored": False, "scored_by": "h"},
        ]}],
        "critical_risks": [], "quick_wins": [],
        "filename_checks": {"ktr_filename_valid": True, "detected_filename": "f", "issues": []},
        "attachments_checks": {"checklist_found": True, "mass_budget_found": True, "openrocket_output_found": True, "issues": []},
        "executive_summary": "",
    }
    n = normalize(report, analysis_id="t", filename="f.docx", created_at="2026-01-01T00:00:00")
    p2 = [a for a in n["actions"] if a["priority"] == 2]
    assert p2[0]["requirement_id"] == "Z.b"  # 20 puanlık, 5 puanlıktan önce


def test_safe_filename():
    assert safe_filename("../../etc/passwd") == "passwd"
    assert safe_filename("a b/c?.docx") == "c_.docx" or safe_filename("a b/c?.docx").endswith(".docx")
