import json

import httpx
from pydantic import BaseModel

from .config import settings

URLS = {"groq": "https://api.groq.com/openai/v1/chat/completions",
        "openai": "https://api.openai.com/v1/chat/completions",
        "anthropic": "https://api.anthropic.com/v1/messages"}


class Note(BaseModel):
    text: str
    source: str = "offline template"


def _call(name: str, system: str, user: str) -> str:
    key = getattr(settings, f"{name}_api_key").get_secret_value()
    model = getattr(settings, f"{name}_model")
    message = {"role": "user", "content": user}
    if name == "anthropic":
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        body = {"model": model, "max_tokens": 2000, "system": system, "messages": [message]}
    else:
        headers = {"Authorization": f"Bearer {key}"}
        body = {"model": model, "messages": [{"role": "system", "content": system}, message]}
    res = httpx.post(URLS[name], headers=headers, json=body, timeout=45)
    res.raise_for_status()
    data = res.json()
    if name == "anthropic":
        return "".join(b.get("text", "") for b in data["content"])
    return data["choices"][0]["message"]["content"]


def ask(task: str, context: dict, fallback: str) -> dict:
    """Try each provider in order; any HTTP or format failure moves to the next."""
    system = (f"{task} Use only the supplied context. Never invent references, numbers or "
              'findings, and do not claim causation. Reply with JSON only: {"text": "..."}')
    for name in settings.available_providers():
        try:
            raw = _call(name, system, json.dumps(context))
            note = Note.model_validate_json(raw[raw.index("{"):raw.rindex("}") + 1])
            return {"text": note.text, "source": name}
        except (httpx.HTTPError, KeyError, ValueError, IndexError):
            continue
    return Note(text=fallback).model_dump()
