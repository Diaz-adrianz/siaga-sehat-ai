import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Protocol

from dotenv import load_dotenv

load_dotenv()


class LLMOutputError(Exception):
    pass


class LLMClient(Protocol):
    def complete(self, prompt: str, *, model: str, max_tokens: int = 512) -> str: ...


def parse_json(text: str) -> dict:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    try:
        out = json.loads(s)
    except Exception as exc:
        raise LLMOutputError(str(exc)) from exc
    if not isinstance(out, dict):
        raise LLMOutputError("expected JSON object")
    return out


class CachedLLM:
    def __init__(self, client: LLMClient, cache_path: Path = Path("cache/llm.jsonl")):
        self.client = client
        self.cache_path = Path(cache_path)
        self._cache: dict[str, str] = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self._cache[row["key"]] = row["response"]

    @staticmethod
    def _key(prompt: str, model: str, max_tokens: int) -> str:
        return hashlib.sha256(f"{model}|{max_tokens}|{prompt}".encode()).hexdigest()

    def complete(self, prompt: str, *, model: str, max_tokens: int = 512) -> str:
        key = self._key(prompt, model, max_tokens)
        if key in self._cache:
            return self._cache[key]
        response = self.client.complete(prompt, model=model, max_tokens=max_tokens)
        if not response.strip():
            return response
        self._cache[key] = response
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with self.cache_path.open("a", encoding="utf-8") as f:
            f.write(
                json.dumps({"key": key, "model": model, "prompt": prompt, "response": response})
                + "\n"
            )
        return response


class OpenAICompatClient:
    """Stdlib-only client for an OpenAI-compatible /chat/completions endpoint."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: int = 90,
        reasoning: dict | None = None,
    ):
        base = (base_url or os.environ["LLM_BASE_URL"]).rstrip("/")
        self.endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
        self.api_key = api_key or os.environ["LLM_API_KEY"]
        self.timeout = timeout
        self.reasoning = reasoning

    def complete(self, prompt: str, *, model: str, max_tokens: int = 512) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0,
        }
        if self.reasoning is not None:
            payload["reasoning"] = self.reasoning
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "triage-agent/0.1",
                "Authorization": f"Bearer {self.api_key}",
                "x-opencode-session": os.environ.get("LLM_SESSION_ID")
                or os.environ.get("OPENCODE_SESSION_ID", "triage-agent"),
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"].get("content") or ""


def cheap_model() -> str:
    return os.environ["LLM_MODEL_CHEAP"]


def strong_model() -> str:
    return os.environ["LLM_MODEL_STRONG"]
