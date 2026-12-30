"""Model access. Any OpenAI-compatible server works, including an open model on your own computer."""
import json
import os

import httpx

BASE = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8081/v1")
MODEL = os.environ.get("LLM_MODEL", "qwen3.5-4b")
KEY = os.environ.get("LLM_API_KEY", "")
LOCAL = any(h in BASE for h in ("127.0.0.1", "localhost"))


class ModelError(RuntimeError):
    pass


def chat(system: str, user: str, schema: dict | None = None, max_tokens: int = 500) -> str:
    body = {"model": MODEL, "temperature": 0.2, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if schema:
        body["response_format"] = {"type": "json_object", "schema": schema}
    try:
        r = httpx.post(f"{BASE}/chat/completions", json=body, timeout=300, trust_env=not LOCAL,
                       headers={"Authorization": f"Bearer {KEY}"} if KEY else {})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"] or ""
    except (httpx.HTTPError, KeyError, ValueError) as e:
        raise ModelError(f"model call failed: {e}") from e


def read(system: str, user: str, schema: dict) -> dict:
    raw = chat(system, user, schema)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ModelError(f"model did not return JSON: {raw[:120]}") from e
