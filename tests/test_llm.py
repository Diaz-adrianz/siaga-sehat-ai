import pytest

from src.llm import CachedLLM, LLMOutputError, parse_json


class FakeClient:
    def __init__(self):
        self.calls = []

    def complete(self, prompt, *, model, max_tokens=512):
        self.calls.append((prompt, model))
        return '{"kelas": "Mandiri"}'


def test_cache_avoids_second_call(tmp_path):
    fake = FakeClient()
    llm = CachedLLM(fake, tmp_path / "c.jsonl")
    llm.complete("p", model="m")
    llm.complete("p", model="m")
    assert len(fake.calls) == 1
    assert len((tmp_path / "c.jsonl").read_text().strip().splitlines()) == 1


def test_cache_key_includes_model(tmp_path):
    fake = FakeClient()
    llm = CachedLLM(fake, tmp_path / "c.jsonl")
    llm.complete("p", model="a")
    llm.complete("p", model="b")
    assert len(fake.calls) == 2


def test_parse_json_accepts_fenced_json():
    assert parse_json('```json\n{"kelas": "Darurat"}\n```') == {"kelas": "Darurat"}


def test_parse_json_raises_on_garbage():
    with pytest.raises(LLMOutputError):
        parse_json("maaf, saya tidak bisa")
