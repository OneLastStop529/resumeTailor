from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from resume_tailor.providers import generate


@pytest.mark.parametrize("agent,variable", [
    ("openai", "OPENAI_API_KEY"), ("openrouter", "OPENROUTER_API_KEY")])
def test_openai_compatible_adapter(monkeypatch, agent, variable):
    import openai
    monkeypatch.setenv(variable, "synthetic-test-key")
    create = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(
        message=SimpleNamespace(content='{"version":1}'))]))
    constructor = Mock(return_value=SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=create))))
    monkeypatch.setattr(openai, "OpenAI", constructor)
    messages = [{"role": "system", "content": "system"}, {"role": "user", "content": "data"}]
    assert generate(agent, "test-model", messages) == '{"version":1}'
    kwargs = create.call_args.kwargs
    assert kwargs["messages"] == messages
    assert kwargs["response_format"] == {"type": "json_object"}
    assert "tools" not in kwargs
    assert constructor.call_args.kwargs["api_key"] == "synthetic-test-key"
    if agent == "openrouter":
        assert constructor.call_args.kwargs["base_url"] == "https://openrouter.ai/api/v1"


def test_anthropic_adapter(monkeypatch):
    import anthropic
    monkeypatch.setenv("ANTHROPIC_API_KEY", "synthetic-test-key")
    create = Mock(return_value=SimpleNamespace(content=[SimpleNamespace(type="text", text="{}")]))
    monkeypatch.setattr(anthropic, "Anthropic", Mock(return_value=SimpleNamespace(
        messages=SimpleNamespace(create=create))))
    messages = [{"role": "system", "content": "rules"}, {"role": "user", "content": "data"}]
    assert generate("claude", "test-model", messages) == "{}"
    assert create.call_args.kwargs["system"] == "rules"
    assert create.call_args.kwargs["messages"] == messages[1:]
    assert "tools" not in create.call_args.kwargs


def test_provider_failure_redacted(monkeypatch):
    import openai
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    monkeypatch.setattr(openai, "OpenAI", Mock(side_effect=RuntimeError("sensitive-request")))
    with pytest.raises(RuntimeError) as caught:
        generate("openai", "test", [])
    assert "sensitive" not in str(caught.value)


def test_missing_key_and_wibey_rejected(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        generate("openai", "test", [])
    with pytest.raises(ValueError, match="manual"):
        generate("wibey", "test", [])
