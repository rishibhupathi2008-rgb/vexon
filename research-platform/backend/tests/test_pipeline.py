import json

from fastapi.testclient import TestClient

from app import literature
from app.main import app


def test_full_offline_run(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(literature, "search", lambda q: [])
    with TestClient(app) as c:
        pid = c.post("/api/projects", json={"title": "S", "question": "Do study hours relate to scores?"}).json()["id"]
        assert c.post(f"/api/projects/{pid}/sample").status_code == 200
        text = c.get(f"/api/projects/{pid}/run?x=study_hours&y=exam_score").text
        events = [json.loads(line[6:]) for line in text.splitlines() if line]
        assert events[-1]["event"] == "done"
        agents = {e["agent"] for e in events}
        assert {"lead", "literature", "data", "hypothesis", "experiment", "critic", "report"} <= agents
        assert sum(e["agent"] == "critic" for e in events) <= 3
        report = c.get(f"/api/runs/{events[-1]['run_id']}/report").text
        assert "synthetic" in report and "None retrieved." in report
        bad = c.get(f"/api/projects/{pid}/run?x=nope&y=exam_score").text
        assert '"event": "error"' in bad
