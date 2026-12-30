"""Backend-selection tests, including the Sarvam AI chat backend.

These construct the ADK model object but never make a network call.
"""

import pytest
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from avai import config


def test_sarvam_backend_is_configured_from_subscription_key(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.setenv("SARVAM_API_KEY", "test-subscription-key")
    monkeypatch.delenv("SANGAM_AGENT_MODEL", raising=False)
    monkeypatch.delenv("SARVAM_API_BASE", raising=False)

    cfg = config.get_model_config()

    assert cfg["backend"] == "sarvam"
    assert cfg["model"] == config.DEFAULT_SARVAM_MODEL
    assert cfg["api_base"] == config.DEFAULT_SARVAM_API_BASE
    assert cfg["configured"] is True
    assert cfg["self_hosted"] is False


def test_sarvam_backend_without_key_is_not_configured(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    cfg = config.get_model_config()

    assert cfg["backend"] == "sarvam"
    assert cfg["configured"] is False


def test_sarvam_model_uses_openai_compatible_route(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "sarvam")
    monkeypatch.setenv("SARVAM_API_KEY", "test-subscription-key")
    monkeypatch.setenv("SANGAM_AGENT_MODEL", "sarvam-105b")

    model = config.get_model()

    # LiteLLM's openai/ prefix + Sarvam's OpenAI-compatible /v1 endpoint.
    assert model.model == "openai/sarvam-105b"
    # Sarvam rejects a user message whose content is a list of parts, so the
    # sarvam route flattens multi-part text turns before the call.
    assert isinstance(model, config._StringContentLiteLlm)


def _request_with_user_parts(*parts):
    request = LlmRequest()
    request.contents.append(types.Content(role="user", parts=list(parts)))
    return request


def test_multi_part_text_user_turn_is_flattened_to_one_string():
    """The SequentialAgent context turn ("For context:" + answer) reached
    Sarvam as a two-part content list and the provider answered HTTP 400."""
    request = _request_with_user_parts(
        types.Part(text="For context:"),
        types.Part(text="[_tholkappiyar_researcher] said: answer"),
    )

    config._flatten_text_only_user_contents(request)

    assert len(request.contents[0].parts) == 1
    assert (
        request.contents[0].parts[0].text
        == "For context:\n\n[_tholkappiyar_researcher] said: answer"
    )


def test_single_part_and_non_text_user_turns_are_left_alone():
    single = _request_with_user_parts(types.Part(text="வணக்கம்"))
    config._flatten_text_only_user_contents(single)
    assert [part.text for part in single.contents[0].parts] == ["வணக்கம்"]

    tool_turn = _request_with_user_parts(
        types.Part(text="For context:"),
        types.Part(
            function_response=types.FunctionResponse(
                id="call-1", name="get_verse", response={"ok": True}
            )
        ),
    )
    config._flatten_text_only_user_contents(tool_turn)
    assert len(tool_turn.contents[0].parts) == 2
    assert tool_turn.contents[0].parts[1].function_response is not None


def test_unknown_backend_names_sarvam_in_the_error(monkeypatch):
    monkeypatch.setenv("SANGAM_AGENT_BACKEND", "not-a-backend")

    with pytest.raises(ValueError) as excinfo:
        config.get_model()

    assert "sarvam" in str(excinfo.value)
