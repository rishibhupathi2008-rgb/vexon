from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app


def test_project_lifecycle_and_validation():
    with TestClient(app) as c:
        body = {"title": "Sleep", "question": "Does sleep relate to exam scores?"}
        created = c.post("/api/projects", json=body)
        assert created.status_code == 201
        assert c.get(f"/api/projects/{created.json()['id']}").json()["title"] == "Sleep"
        assert len(c.get("/api/projects").json()) == 1
        assert c.post("/api/projects", json={"title": " ", "question": "x"}).status_code == 422
        assert c.get("/api/projects/999").status_code == 404


def test_provider_needs_key_and_model():
    s = Settings(_env_file=None, llm_provider_order=["groq", "openai", "anthropic"], groq_api_key="k", groq_model="", openai_api_key="k",
                 openai_model="m", anthropic_api_key=None)
    assert s.available_providers() == ["openai"]
