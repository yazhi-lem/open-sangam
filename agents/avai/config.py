"""Model configuration for the Sangam Avai agent swarm.

The default backend is Sarvam AI, called directly over HTTPS with a
SARVAM_API_KEY (see sarvam_client.py). Gemini and self-hosted models are
available as alternatives.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm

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
DEFAULT_SARVAM_MODEL = "sarvam-105b"
DEFAULT_SARVAM_API_BASE = "https://api.sarvam.ai/v2"
SELF_HOSTED_BACKENDS = {"vllm", "openai_compatible", "self_hosted"}


def is_strict_mode() -> bool:
    """Return True when strict scholarly citation/scope/purity gating is enabled.

    Default is False (personal Agam/Puram wellness & discussion mode):
    - Nakkirar is the single entry point and decides how to involve other pulavars.
    - Citations are helpful references, not forced on every sentence.
    - Normal life, wellness, Agam, and Puram discussions are never blocked as
      out of scope or rejected for missing mupporul / loan words.

    Set ``AVAI_STRICT_MODE=1`` to restore strict scholarly verification gates.
    """
    return os.getenv("AVAI_STRICT_MODE", "0").strip().lower() in {"1", "true", "yes", "on"}


def get_model_config() -> dict:
    """Describe the selected backend without constructing a model or a client.

    Used by /avai/health/ready and /avai/capabilities. Never returns the API
    key itself — only whether one is configured.
    """
    backend = os.getenv("SANGAM_AGENT_BACKEND", "sarvam")
    if backend == "gemini":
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
    elif backend == "sarvam":
        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
        api_base = os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE)
        configured = bool(os.getenv("SARVAM_API_KEY"))
    else:
        # get_model() rejects this backend; report it as not configured.
        model_name = os.getenv("SANGAM_AGENT_MODEL", "")
        api_base = None
        configured = False
    return {
        "backend": backend,
        "model": model_name,
        "api_base": api_base,
        "configured": configured,
        "self_hosted": backend in SELF_HOSTED_BACKENDS or backend == "ollama",
    }


def get_model(**kwargs):
    """Return the ADK-compatible model object selected by env vars.

    SANGAM_AGENT_BACKEND=gemini              → direct Gemini API model.
    SANGAM_AGENT_BACKEND=sarvam (default)    → Sarvam AI, called directly.
    SANGAM_AGENT_BACKEND=vllm                → self-hosted OpenAI-compatible
                                              endpoint (vLLM/TGI/llama.cpp).
    SANGAM_AGENT_BACKEND=ollama              → local Ollama via LiteLLM's
                                              native ollama provider.
    """
    backend = os.getenv("SANGAM_AGENT_BACKEND", "sarvam")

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
        from .sarvam_client import SarvamClient

        model_name = os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
        api_base = os.getenv("SARVAM_API_BASE", DEFAULT_SARVAM_API_BASE)
        return LiteLlm(
            model=model_name,
            llm_client=SarvamClient(os.getenv("SARVAM_API_KEY"), api_base),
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

    raise ValueError(
        f"Unknown SANGAM_AGENT_BACKEND={backend!r}; expected one of "
        "'sarvam', 'gemini', 'vllm', 'openai_compatible', "
        "'self_hosted', or 'ollama'"
    )
