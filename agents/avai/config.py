"""Model configuration for the Sangam Avai agent swarm.

Default backend is OpenRouter (via LiteLLM), so the swarm runs against any
OpenRouter-hosted model with an OPENROUTER_API_KEY and no Google-specific
credentials. A direct Gemini backend remains available as an alternative for
users already holding a GEMINI_API_KEY, and a Sarvam AI backend is available
for Tamil-first chat via SARVAM_API_KEY.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm
from google.genai import types

# load_dotenv() with no path searches upward from the current working
# directory, which misses agents/avai/.env whenever a command is run from
# agents/ (e.g. `python -m avai.evals.qa_smoke`, `pytest avai/tests`) rather
# than from inside agents/avai/ itself. Anchor to this file's directory so
# the key loads regardless of invocation cwd.
load_dotenv(Path(__file__).resolve().parent / ".env")

# google/gemma-3-27b-it does NOT do real tool calling through OpenRouter as of
# this writing — it emits the tool call as literal "```tool_code" text instead
# of an actual function call (verified against a live agent run). Default to
# a model confirmed to tool-call correctly over the same OpenRouter route;
# override with SANGAM_AGENT_MODEL if that changes.
DEFAULT_OPENROUTER_MODEL = "google/gemini-2.5-flash"
DEFAULT_OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_SELF_HOSTED_MODEL = "qwen2.5-7b-instruct"
DEFAULT_SELF_HOSTED_API_BASE = "http://127.0.0.1:8000/v1"
DEFAULT_OLLAMA_API_BASE = "http://127.0.0.1:11434"
DEFAULT_SARVAM_MODEL = "sarvam-105b"
DEFAULT_SARVAM_API_BASE = "https://api.sarvam.ai/v1"
SELF_HOSTED_BACKENDS = {"vllm", "openai_compatible", "self_hosted"}


def is_strict_mode() -> bool:
    """Return True when strict scholarly citation/scope/purity gating is enabled.

    Default is True (scholar), and personal Agam/Puram wellness mode is an
    explicit opt-in for a whole deployment: ``AVAI_STRICT_MODE=0``. Even then
    a literature question is gated strictly (``scope.is_literature_question``).

    Personal mode stays opt-in until the three things #288's review asked for
    exist. The distress path is built (`care.py`: a fixed helpline reply), but
    its wording is unsigned; the other two are still missing:
    - a visible "not a doctor or counsellor" disclaimer in personal-mode answers,
    - a distress path that names a human or a helpline instead of counselling,
    - native-speaker sign-off on the personal-mode copy.
    Only then can ``AVAI_STRICT_MODE`` default back to personal mode.

    Any value other than an explicit off-switch (``0``/``false``/``no``/``off``)
    keeps strict gating on, so a typo can never weaken the gates silently.
    """
    return (
        os.getenv("AVAI_STRICT_MODE", "1").strip().lower()
        not in {"0", "false", "no", "off"}
    )


def resolve_strict_mode(requested: bool | None) -> bool:
    """Combine a caller's ``strict`` flag with the operator's setting.

    ``AVAI_STRICT_MODE=1`` is a floor: a caller may ask for strict gating on a
    personal-mode deployment, but ``strict: false`` cannot switch off gates the
    operator turned on.
    """
    return is_strict_mode() or bool(requested)


def _flatten_text_only_user_contents(llm_request) -> None:
    """Collapse a multi-part text user turn into one text part, in place.

    Sarvam's OpenAI-compatible endpoint rejects a user message whose ``content``
    is a list of parts (``body.messages.2.user.content : Input should be a valid
    string``). ADK's SequentialAgent hands a specialist's answer to the next
    agent as one user turn with two text parts ("For context:" + the answer),
    and LiteLlm's ``openai/`` route forwards that as a list. Joining the parts
    keeps the same words in the same order in a shape the provider accepts.

    Only text-only user contents are touched: a turn carrying a function call,
    function response, inline/file data or a thought part is left alone, so a
    provider that does support multimodal content is not changed.
    """
    for content in getattr(llm_request, "contents", None) or ():
        parts = getattr(content, "parts", None) or []
        if getattr(content, "role", None) != "user" or len(parts) < 2:
            continue
        if not all(
            getattr(part, "text", None)
            and not getattr(part, "function_call", None)
            and not getattr(part, "function_response", None)
            and not getattr(part, "inline_data", None)
            and not getattr(part, "file_data", None)
            and not getattr(part, "thought", False)
            for part in parts
        ):
            continue
        content.parts = [types.Part(text="\n\n".join(part.text for part in parts))]


class _StringContentLiteLlm(LiteLlm):
    """LiteLlm for OpenAI-compatible providers that require string content."""

    async def generate_content_async(self, llm_request, stream: bool = False):
        _flatten_text_only_user_contents(llm_request)
        async for response in super().generate_content_async(
            llm_request, stream=stream
        ):
            yield response


def get_model_config() -> dict:
    """Describe the selected backend without constructing a model or a client.

    Used by /avai/health/ready and /avai/capabilities. Never returns the API
    key itself — only whether one is configured.
    """
    backend = os.getenv("SANGAM_AGENT_BACKEND", "openrouter")
    if backend == "gemini":
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_GEMINI_MODEL)
        api_base = None
        configured = bool(os.getenv("GEMINI_API_KEY"))
    elif backend == "ollama":
        model_name = os.getenv("SANGAM_AGENT_MODEL", "qwen2.5:3b")
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_OLLAMA_API_BASE)
        configured = bool(api_base)
    elif backend == "sarvam":
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
        api_base = os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE)
        configured = bool(os.getenv("SARVAM_API_KEY"))
    elif backend in SELF_HOSTED_BACKENDS:
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SELF_HOSTED_MODEL)
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_SELF_HOSTED_API_BASE)
        configured = bool(api_base)
    else:
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_OPENROUTER_MODEL)
        api_base = os.getenv("OPENROUTER_API_BASE", DEFAULT_OPENROUTER_API_BASE)
        configured = bool(os.getenv("OPENROUTER_API_KEY"))
    return {
        "backend": backend,
        "model": model_name,
        "api_base": api_base,
        "configured": configured,
        "self_hosted": backend in SELF_HOSTED_BACKENDS or backend == "ollama",
    }


def get_model(**kwargs):
    """Return the ADK-compatible model object selected by env vars.

    SANGAM_AGENT_BACKEND=openrouter (default) → LiteLlm against OpenRouter.
    SANGAM_AGENT_BACKEND=gemini              → direct Gemini API model.
    SANGAM_AGENT_BACKEND=sarvam              → Sarvam AI chat (OpenAI-compatible).
    SANGAM_AGENT_BACKEND=vllm                → self-hosted OpenAI-compatible
                                              endpoint (vLLM/TGI/llama.cpp).
    SANGAM_AGENT_BACKEND=ollama              → local Ollama via LiteLLM's
                                              native ollama provider.
    """
    backend = os.getenv("SANGAM_AGENT_BACKEND", "openrouter")

    if backend == "gemini":
        from google.adk.models import Gemini

        model_name = os.getenv("SANGAM_AGENT_MODEL", "gemini-2.5-flash")
        return Gemini(model=model_name, **kwargs)

    if backend == "ollama":
        model_name = os.getenv("SANGAM_AGENT_MODEL", "qwen2.5:3b")
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_OLLAMA_API_BASE)
        return LiteLlm(
            model=f"ollama/{model_name}",
            api_base=api_base,
            api_key="not-needed",
            **kwargs
        )

    if backend == "sarvam":
        # Sarvam's chat endpoint is OpenAI-compatible at /v1/chat/completions,
        # so LiteLLM's openai/ provider works. Sarvam authenticates with the
        # `api-subscription-key` header rather than a Bearer token; send both
        # so either gateway convention is accepted.
        api_key = os.getenv("SARVAM_API_KEY")
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
        api_base = os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE)
        return _StringContentLiteLlm(
            model=f"openai/{model_name}",
            api_base=api_base,
            api_key=api_key,
            extra_headers={"api-subscription-key": api_key or ""},
            **kwargs,
        )

    if backend in SELF_HOSTED_BACKENDS:
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SELF_HOSTED_MODEL)
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_SELF_HOSTED_API_BASE)
        # vLLM and most self-hosted servers expose an OpenAI-compatible API.
        # LiteLLM's openai/ prefix with an explicit api_base keeps this
        # provider-neutral; SANGAM_MODEL_API_KEY is optional.
        return LiteLlm(
            model=f"openai/{model_name}",
            api_base=api_base,
            api_key=os.getenv("SANGAM_MODEL_API_KEY", "not-needed"),
            **kwargs
        )

    if backend == "openrouter":
        # Read via getenv (not environ[...]) so importing this module — and
        # anything that imports the avai package, including tool-only tests —
        # doesn't hard-fail at import time when no key is configured yet.
        # LiteLlm only needs a real key once a call is actually made.
        api_key = os.getenv("OPENROUTER_API_KEY")
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_OPENROUTER_MODEL)
        api_base = os.getenv("OPENROUTER_API_BASE", DEFAULT_OPENROUTER_API_BASE)
        # LiteLLM's openrouter/ prefix routes through its OpenRouter provider
        # integration, which forwards api_base/api_key as OpenRouter expects.
        return LiteLlm(
            model=f"openrouter/{model_name}",
            api_base=api_base,
            api_key=api_key,
            **kwargs
        )

    raise ValueError(
        f"Unknown SANGAM_AGENT_BACKEND={backend!r}; expected one of "
        "'openrouter', 'gemini', 'sarvam', 'vllm', 'openai_compatible', "
        "'self_hosted', or 'ollama'"
    )
