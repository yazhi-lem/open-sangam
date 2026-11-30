"""Minimal OpenRouter chat adapter for the corpus extraction scripts.

Deliberately dependency-free (stdlib `urllib`): the extraction scripts run from
`agents/` with the ADK venv active, and `litellm`/`google-adk` are pinned hard
enough there that adding a client for one endpoint is not worth the churn.

This adapter is a *drafting* tool. It is never imported by `avai/api/app.py`,
so no request path in the shipped service goes through it.

Env:
  OPENROUTER_API_KEY   required (scripts only)
  OPENROUTER_API_BASE  default https://openrouter.ai/api/v1
  SANGAM_EXTRACT_MODEL default google/gemini-2.5-flash (same route the Avai
                       agents already use; override to switch models)
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DEFAULT_API_BASE = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "google/gemini-2.5-flash"
DEFAULT_SITE_URL = "https://github.com/yazhi-lem/open-sangam"
DEFAULT_TITLE = "Open Sangam corpus extraction"

# HTTP statuses worth retrying: rate limits, transient upstream failures.
RETRY_STATUSES = {408, 409, 425, 429, 500, 502, 503, 504}

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


class OpenRouterError(RuntimeError):
    """Any failure talking to OpenRouter, or parsing what it returned."""


def load_env(path: Path | None = None) -> None:
    """Load `agents/avai/.env` so a script works without importing `avai.agent`.

    `avai/config.py` does this for the service; scripts that only import the
    adapter would otherwise see no key at all. Existing env vars win.
    """
    env_path = path or (Path(__file__).resolve().parents[1] / ".env")
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: int


def parse_json_object(text: str) -> dict:
    """Return the first JSON object in `text`, tolerating fences and prose.

    Models wrap JSON in ```json fences or prepend a sentence often enough that
    refusing to parse would waste paid calls. Braces inside string values can
    still defeat this — the caller re-asks when it fails, rather than guessing.
    """
    if not text or not text.strip():
        raise OpenRouterError("empty response from model")

    cleaned = _FENCE_RE.sub("", text.strip()).strip()
    try:
        candidate = json.loads(cleaned)
        if isinstance(candidate, dict):
            return candidate
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(cleaned)):
            char = cleaned[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        candidate = json.loads(cleaned[start : index + 1])
                        if isinstance(candidate, dict):
                            return candidate
                    except json.JSONDecodeError:
                        break
        start = cleaned.find("{", start + 1)

    raise OpenRouterError(f"no JSON object in model response: {text[:200]!r}")


class OpenRouterAdapter:
    """`/chat/completions` client with bounded retries and no hidden fallbacks."""

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        api_base: str | None = None,
        timeout: float = 120.0,
        max_retries: int = 3,
        backoff: float = 2.0,
        sleeper=time.sleep,
    ) -> None:
        self.model = model or os.getenv("SANGAM_EXTRACT_MODEL") or DEFAULT_MODEL
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.api_base = (
            api_base or os.getenv("OPENROUTER_API_BASE") or DEFAULT_API_BASE
        ).rstrip("/")
        self.timeout = timeout
        self.max_retries = max(1, max_retries)
        self.backoff = backoff
        self._sleep = sleeper

    def require_key(self) -> None:
        if not self.api_key:
            raise OpenRouterError(
                "OPENROUTER_API_KEY is not set — put it in agents/avai/.env "
                "(see .env.example) or export it before running the extractor."
            )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", DEFAULT_SITE_URL),
            "X-Title": os.getenv("OPENROUTER_TITLE", DEFAULT_TITLE),
        }

    def _payload(
        self,
        system: str,
        user: str,
        temperature: float,
        max_tokens: int | None,
        json_mode: bool,
    ) -> bytes:
        body: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
        }
        if max_tokens:
            body["max_tokens"] = max_tokens
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        return json.dumps(body, ensure_ascii=False).encode("utf-8")

    def complete(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
        json_mode: bool = True,
    ) -> Completion:
        """One chat completion. Retries transient failures, then raises."""
        self.require_key()
        data = self._payload(system, user, temperature, max_tokens, json_mode)
        url = f"{self.api_base}/chat/completions"

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            started = time.monotonic()
            request = urllib.request.Request(
                url, data=data, headers=self._headers(), method="POST"
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body = json.loads(response.read().decode("utf-8"))
                latency_ms = int((time.monotonic() - started) * 1000)
                return self._to_completion(body, latency_ms)
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", "replace")[:400]
                last_error = OpenRouterError(f"HTTP {exc.code} from OpenRouter: {detail}")
                if exc.code not in RETRY_STATUSES or attempt == self.max_retries:
                    raise last_error from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = OpenRouterError(f"OpenRouter request failed: {exc}")
                if attempt == self.max_retries:
                    raise last_error from exc
            self._sleep(self.backoff ** attempt)

        raise last_error or OpenRouterError("OpenRouter request failed")

    def _to_completion(self, body: dict, latency_ms: int) -> Completion:
        choices = body.get("choices") or []
        if not choices:
            raise OpenRouterError(f"OpenRouter returned no choices: {body}")
        message = choices[0].get("message") or {}
        text = message.get("content")
        if not isinstance(text, str) or not text.strip():
            raise OpenRouterError(f"OpenRouter returned an empty message: {body}")
        usage = body.get("usage") or {}
        return Completion(
            text=text,
            model=body.get("model") or self.model,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            latency_ms=latency_ms,
        )

    def complete_json(
        self,
        system: str,
        user: str,
        *,
        required_keys: tuple[str, ...] = (),
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> tuple[dict, Completion]:
        """Completion parsed as a JSON object, checked for `required_keys`."""
        completion = self.complete(
            system, user, temperature=temperature, max_tokens=max_tokens
        )
        payload = parse_json_object(completion.text)
        missing = [key for key in required_keys if key not in payload]
        if missing and "abstain" not in payload:
            raise OpenRouterError(
                f"model reply is missing {missing}: {completion.text[:200]!r}"
            )
        return payload, completion
