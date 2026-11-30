"""OpenRouter adapter tests — parsing and failure modes only, no network."""

import pytest

from avai.scripts.openrouter_adapter import (
    OpenRouterAdapter,
    OpenRouterError,
    parse_json_object,
)


def test_parses_plain_json():
    assert parse_json_object('{"urai": "உரை"}') == {"urai": "உரை"}


def test_parses_fenced_json():
    assert parse_json_object('```json\n{"urai": "உரை"}\n```') == {"urai": "உரை"}


def test_parses_json_with_leading_prose():
    text = 'இதோ விடை:\n{"poetics": "வெண்பா"}\nநன்றி'
    assert parse_json_object(text) == {"poetics": "வெண்பா"}


def test_braces_inside_strings_do_not_confuse_the_parser():
    text = '{"note": "சொல் {அ} என்று வரும்"}'
    assert parse_json_object(text) == {"note": "சொல் {அ} என்று வரும்"}


@pytest.mark.parametrize("text", ["", "   ", "no json here", "[1, 2]"])
def test_rejects_responses_without_an_object(text):
    with pytest.raises(OpenRouterError):
        parse_json_object(text)


def test_missing_key_raises_before_any_request(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    adapter = OpenRouterAdapter()
    with pytest.raises(OpenRouterError) as excinfo:
        adapter.require_key()
    assert "OPENROUTER_API_KEY is not set" in str(excinfo.value)


def test_present_key_passes_the_guard():
    OpenRouterAdapter(api_key="test-key").require_key()


def test_defaults_come_from_env(monkeypatch):
    monkeypatch.setenv("SANGAM_EXTRACT_MODEL", "vendor/model-x")
    monkeypatch.setenv("OPENROUTER_API_BASE", "https://example.test/v1/")
    adapter = OpenRouterAdapter(api_key="test-key")
    assert adapter.model == "vendor/model-x"
    assert adapter.api_base == "https://example.test/v1"
