"""Model configuration for the Sangam Avai agent swarm.

Default backend is Sarvam AI, reached natively through :mod:`avai.sarvam_llm`
(``SARVAM_API_KEY``, ``sarvam-105b``). Sarvam is an Indian provider, so the
default deployment keeps citizen questions inside India. A direct Gemini
backend and local/self-hosted OpenAI-compatible backends (Ollama, vLLM, TGI,
llama.cpp) remain selectable for evaluation and offline work.

OpenRouter was removed: its gateway is a foreign API and its key was not
provisioned in production, so a deployment that still selects it now fails
loudly with a migration message instead of calling out.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

from .sarvam_llm import (
    DEFAULT_SARVAM_API_BASE,
    DEFAULT_SARVAM_MODEL,
    SarvamLlm,
)

# load_dotenv() with no path searches upward from the current working
# directory, which misses agents/avai/.env whenever a command is run from
# agents/ (e.g. `python -m avai.evals.qa_smoke`, `pytest avai/tests`) rather
# than from inside agents/avai/ itself. Anchor to this file's directory so
# the key loads regardless of invocation cwd.
load_dotenv(Path(__file__).resolve().parent / ".env")

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_SELF_HOSTED_MODEL = "qwen2.5-7b-instruct"
DEFAULT_SELF_HOSTED_API_BASE = "http://127.0.0.1:8000/v1"
DEFAULT_OLLAMA_API_BASE = "http://127.0.0.1:11434"
DEFAULT_BACKEND = "sarvam"
SELF_HOSTED_BACKENDS = {"vllm", "openai_compatible", "self_hosted"}


def _selected_backend() -> str:
    return os.getenv("SANGAM_AGENT_BACKEND", DEFAULT_BACKEND).strip().lower()


def unknown_backend_message(backend: str) -> str:
    removed = ""
    if backend == "openrouter":
        removed = (
            " The OpenRouter backend was removed; Sarvam AI is the default "
            "backend (set SANGAM_AGENT_BACKEND=sarvam and SARVAM_API_KEY)."
        )
    return (
        f"Unknown SANGAM_AGENT_BACKEND={backend!r}; expected one of "
        "'sarvam', 'gemini', 'vllm', 'openai_compatible', 'self_hosted', "
        f"or 'ollama'.{removed}"
    )


def is_strict_mode() -> bool:
    """Return True when strict scholarly citation/scope/purity gating is enabled.

    Default is True (scholar), and personal Agam/Puram wellness mode is an
    explicit opt-in: ``strict: false`` on a request, or ``AVAI_STRICT_MODE=0``
    for a whole deployment.

    Personal mode stays opt-in until the three things #288's review asked for
    exist, because it currently invites distress/wellness topics with no
    non-professional disclaimer, no distress/crisis routing, and no signed-off
    Tamil copy:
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


def get_model_config() -> dict:
    """Describe the selected backend without constructing a model or a client.

    Used by /avai/health/ready and /avai/capabilities. Never returns the API
    key itself — only whether one is configured.
    """
    backend = _selected_backend()
    if backend == "sarvam":
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
        api_base = os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE)
        configured = bool(os.getenv("SARVAM_API_KEY"))
    elif backend == "gemini":
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_GEMINI_MODEL)
        api_base = None
        configured = bool(os.getenv("GEMINI_API_KEY"))
    elif backend == "ollama":
        model_name = os.getenv("SANGAM_AGENT_MODEL", "qwen2.5:3b")
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_OLLAMA_API_BASE)
        configured = bool(api_base)
    elif backend in SELF_HOSTED_BACKENDS:
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SELF_HOSTED_MODEL)
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_SELF_HOSTED_API_BASE)
        configured = bool(api_base)
    else:
        # Readiness and capability discovery must not crash on a typo: report
        # the unknown backend as not configured and name the mistake.
        return {
            "backend": backend,
            "model": os.getenv("SANGAM_AGENT_MODEL"),
            "api_base": None,
            "configured": False,
            "self_hosted": False,
            "error": unknown_backend_message(backend),
        }
    return {
        "backend": backend,
        "model": model_name,
        "api_base": api_base,
        "configured": configured,
        "self_hosted": backend in SELF_HOSTED_BACKENDS or backend == "ollama",
    }


def get_model(**kwargs):
    """Return the ADK-compatible model object selected by env vars.

    SANGAM_AGENT_BACKEND=sarvam (default) → native Sarvam AI chat (SarvamLlm).
    SANGAM_AGENT_BACKEND=gemini           → direct Gemini API model.
    SANGAM_AGENT_BACKEND=vllm             → self-hosted OpenAI-compatible
                                            endpoint (vLLM/TGI/llama.cpp).
    SANGAM_AGENT_BACKEND=ollama           → local Ollama via LiteLLM's
                                            native ollama provider.
    """
    backend = _selected_backend()

    if backend == "sarvam":
        # Read the key lazily: importing this module (and the poet agents that
        # call get_model() at import time) must not fail when no key is set —
        # the no-key test suite and keyless tool runs still import cleanly.
        # SarvamLlm resolves SARVAM_API_KEY again at call time.
        return SarvamLlm(
            model=os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL),
            api_key=os.getenv("SARVAM_API_KEY"),
            api_base=os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE),
            **kwargs,
        )

    if backend == "gemini":
        from google.adk.models import Gemini

        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_GEMINI_MODEL)
        return Gemini(model=model_name, **kwargs)

    if backend == "ollama":
        from google.adk.models.lite_llm import LiteLlm

        model_name = os.getenv("SANGAM_AGENT_MODEL", "qwen2.5:3b")
        api_base = os.getenv("SANGAM_MODEL_API_BASE", DEFAULT_OLLAMA_API_BASE)
        return LiteLlm(
            model=f"ollama/{model_name}",
            api_base=api_base,
            api_key="not-needed",
            **kwargs
        )

    if backend in SELF_HOSTED_BACKENDS:
        from google.adk.models.lite_llm import LiteLlm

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

    raise ValueError(unknown_backend_message(backend))
