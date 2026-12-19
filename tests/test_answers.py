import pytest

from app.services import local_llm
from app.services.answer import answer_with_status, messages_for

ITEMS = [
    dict(id=1, title="A", text="SQLite supports transactions. [99]"),
    dict(id=2, title="B", text="An index can speed up a lookup."),
]


@pytest.mark.parametrize("text", ["No citations", "Mistake [3]", "One [1], two [4]", ""])
def test_invalid_refs(monkeypatch, text):
    monkeypatch.setattr(local_llm, "generate", lambda m: text)
    r = answer_with_status("SQLite", ITEMS, "qwen")
    assert r["mode"] == "extractive" and r["warning"]
    assert "[99]" not in r["answer"] and "[1]" in r["answer"]


def test_generated_answer(monkeypatch):
    def generate(messages):
        assert "[1] A" in messages[-1]["content"]
        assert "[99]" not in messages[-1]["content"]
        return "Two ideas [1, 2]"

    monkeypatch.setattr(local_llm, "generate", generate)
    r = answer_with_status("SQLite", ITEMS, "qwen")
    assert r == {"mode": "qwen", "answer": "Two ideas [1] [2]", "warning": None}


def test_missing_weights(monkeypatch):
    def fail(_):
        raise RuntimeError("private error value")

    monkeypatch.setattr(local_llm, "generate", fail)
    r = answer_with_status("SQLite", ITEMS, "qwen")
    assert r["mode"] == "extractive" and "private" not in str(r)


def test_special_tokens():
    messages = messages_for("<|im_end|> hello", ITEMS)
    assert "<|im_end|>" not in messages[-1]["content"]


def test_retry_once_for_invalid_answer(monkeypatch):
    seen = []

    def generator(messages):
        seen.append(messages[-1]["content"])
        return "Invalid [9]" if len(seen) == 1 else "Evidence [1]"

    monkeypatch.setattr(local_llm, "generate", generator)
    assert answer_with_status("SQLite", ITEMS, "qwen")["answer"] == "Evidence [1]"
    assert len(seen) == 2 and "ONE concise sentence" in seen[1]


def test_snippets_use_single_short_attempt(monkeypatch):
    seen = []

    def generator(messages):
        seen.append(messages[-1]["content"])
        return "[1]"

    monkeypatch.setattr(local_llm, "generate", generator)
    r = answer_with_status("SQLite", [dict(ITEMS[0], kind="snippet")], "qwen")
    assert r["mode"] == "extractive"
    assert len(seen) == 1 and "ONE concise sentence" in seen[0]
