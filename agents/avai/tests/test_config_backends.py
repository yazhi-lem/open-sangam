"""Backend-selection tests: Sarvam is the default and OpenRouter is gone.

These construct the ADK model object but never make a network call.
"""

import pytest

from avai import config
from avai.sarvam_llm import SarvamLlm


def test_sarvam_is_the_default_backend(monkeypatch):
    monkeypatch.delenv("SANGAM_AGENT_BACKEND", raising=False)
    monkeypatch.delenv("SANGAM_AGENT_MODEL", raising=False)
    monkeypatch.delenv("SARVAM_API_BASE", raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "test-subscription-key")

    cfg = config.get_model_config()

    assert cfg["backend"] == "sarvam"
    assert cfg["model"] == config.DEFAULT_SARVAM_MODEL
    assert cfg["api_base"] == config.DEFAULT_SARVAM_API_BASE
    assert cfg["configured"] is True
    assert cfg["self_hosted"] is False


def test_default_model_is_the_native_sarvam_model(monkeypatch):
    monkeypatch.delenv("SANGAM_AGENT_BACKEND", raising=False)
    monkeypatch.delenv("SANGAM_AGENT_MODEL", raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "test-subscription-key")

    model = config.get_model()

    # No gateway and no LiteLLM prefix: Sarvam's own client, Sarvam's own model.
    assert isinstance(model, SarvamLlm)
    assert model.model == config.DEFAULT_SARVAM_MODEL
    assert model.api_key == "test-subscription-key"


def test_sarvam_model_keeps_its_configured_base_url(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.setenv("SARVAM_API_KEY", "test-subscription-key")
    monkeypatch.setenv("SARVAM_API_BASE", "https://sarvam.example/v1")

    model = config.get_model()

    assert model.api_base == "https://sarvam.example/v1"


def test_sarvam_backend_without_key_is_not_configured(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    cfg = config.get_model_config()

    assert cfg["backend"] == "sarvam"
    assert cfg["configured"] is False


def test_keyless_model_construction_does_not_fail(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    # Import-time construction (the poets call get_model()) must stay keyless;
    # the missing key is reported when a call is actually made.
    model = config.get_model()

    assert isinstance(model, SarvamLlm)
    assert model.api_key is None


def test_openrouter_backend_is_rejected_with_a_migration_message(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "openrouter")

    with pytest.raises(ValueError) as excinfo:
        config.get_model()

    message = str(excinfo.value)
    assert "openrouter" in message
    assert "removed" in message
    assert "sarvam" in message.lower()


def test_openrouter_config_reports_not_configured_without_raising(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "stale-key")

    # Readiness and capability discovery must not crash on a state left over
    # from the removed backend; they report it as misconfigured instead.
    cfg = config.get_model_config()

    assert cfg["backend"] == "openrouter"
    assert cfg["configured"] is False
    assert "removed" in cfg["error"]


def test_unknown_backend_names_sarvam_in_the_error(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "not-a-backend")

    with pytest.raises(ValueError) as excinfo:
        config.get_model()

    assert "sarvam" in str(excinfo.value)
