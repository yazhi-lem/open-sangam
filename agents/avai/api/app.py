"""FastAPI app exposing POST /avai/ask — the REST entry point for the Avai
agent swarm, built for the chat.yazhi.dev integration.
"""

import hmac
import logging
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from google.adk.runners import Runner
from google.genai import types
from starlette.exceptions import HTTPException as StarletteHTTPException

from .. import auth, callbacks, care, config, health, persistence, rate_limit, safety, scope, telemetry
from ..citation_validator import PulavarCitationValidator
from ..discussion import DiscussionError, run_discussion
from ..instructions import LITERATURE_RULE_STATE_KEY, SESSION_FOCUS_STATE_KEY
from ..output_contract import finalize_text
from ..poets.avvaiyar import avvaiyar_agent
from ..poets.kapilar import kapilar_agent
from ..poets.nakkirar import nakkirar_agent
from ..poets.paranar import paranar_agent
from ..poets.tholkappiyar import tholkappiyar_agent
from ..routing import (
    PULAVAR_TO_DEFAULT_WORKFLOW as _PULAVAR_TO_DEFAULT_WORKFLOW,
    WORKFLOW_TO_PULAVAR as _WORKFLOW_TO_PULAVAR,
    classify_message,
)
from ..store import artifacts, interaction_graph, records
from ..swarm import root_agent
from ..schemas import AvaiDiscussion, DiscussionTurn, PulavarAnswer
from ..tools.corpus import get_verse
from ..utils.context import augment_with_context
from ..utils.http import allowed_origins
from . import openapi as openapi_docs
from . import sessions
from .schemas import (
    AnnotationRequest,
    AnnotationResponse,
    AskMetadata,
    AskRequest,
    AskResponse,
    Citation,
    DatasetStatsResponse,
    DiscussMetadata,
    DiscussRequest,
    DiscussResponse,
    ErrorResponse,
    HealthLiveResponse,
    HealthReadyResponse,
    HealthStatusResponse,
    PulavarAnswer,
    PulavarClaim,
    RecordListResponse,
    RecordSummaryResponse,
)

logger = logging.getLogger(__name__)

telemetry.configure_logging()
app = FastAPI(
    title="Avai Wellness & Sangam Discussion API",
    version="0.2.0",
    description=(
        "Personal **Agam** (inner life, feelings, wellness) and **Puram** (work, goals, "
        "society, daily decisions) discussion API in warm **colloquial pure Tamil "
        "(பேச்சுத் தனித்தமிழ்)**.\n\n"
        "- **Default entry:** Nakkirar receives every message on `POST /avai/ask` and "
        "decides whether to reply directly or invite Avvaiyar, Kapilar, Tholkappiyar, "
        "or Paranar.\n"
        "- **Lenient references:** Citations are optional helpful quotes/references; "
        "real verse IDs are verified and attached, fake IDs are dropped without blocking "
        "the conversation.\n"
        "- **Strict scholarly mode:** Pass `\"strict\": true` per request or set "
        "`AVAI_STRICT_MODE=1` to enforce full citation, scope, mupporul, and purity gates.\n"
        "- **Postman / Bruno / Insomnia:** Import `/openapi.json`, `/avai/openapi.json`, "
        "or `/avai/postman-collection.json` directly."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=openapi_docs.OPENAPI_TAGS,
)
openapi_docs.configure_openapi(app)
app.add_middleware(telemetry.TelemetryMiddleware)
_citation_validator = PulavarCitationValidator()


# The browser client never sends cookies or auth headers, so credentials stay
# off; that also keeps a "*" origin list valid per the CORS spec.
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "X-Request-Id",
        "traceparent",
        "Idempotency-Key",
    ],
)


# Per-client sliding-window limit on POST /avai/ask. Redis makes the limit
# shared across Cloud Run instances; without Redis it falls back to a local
# window. AVAI_RATE_LIMIT_PER_MINUTE=0 disables it for local dev/tests.
_rate_limiter = rate_limit.AsyncRateLimiter(
    os.getenv("AVAI_REDIS_URL") or os.getenv("REDIS_URL")
)


async def _check_rate_limit(request: Request) -> None:
    limit = int(os.getenv("AVAI_RATE_LIMIT_PER_MINUTE", "0"))
    if limit <= 0:
        return
    try:
        await _rate_limiter.hit(rate_limit.client_key(request), limit)
    except rate_limit.RateLimitExceeded as exc:
        raise HTTPException(
            status_code=429,
            detail="Too many questions in a short time. Please wait a minute and ask again.",
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc


_session_service = persistence.build_session_service()

_PULAVAR_AGENTS = {
    "avvaiyar": avvaiyar_agent,
    "kapilar": kapilar_agent,
    "nakkirar": nakkirar_agent,
    "tholkappiyar": tholkappiyar_agent,
    "paranar": paranar_agent,
    "swarm": root_agent,
}

_RUNNERS = {
    name: Runner(app_name=sessions.APP_NAME, agent=agent, session_service=_session_service)
    for name, agent in _PULAVAR_AGENTS.items()
}

# Routing is owned by avai.routing; the names are imported above and re-exported
# here because the routing tests and the floating panel import them from this
# module.

_VERSE_ID_PATTERN = re.compile(r"\b[a-z]+_\d{2,4}\b")

_MODEL_LABEL = "{}:{}".format(
    os.getenv("SANGAM_AGENT_BACKEND", "openrouter"),
    os.getenv("SANGAM_AGENT_MODEL", "google/gemini-2.5-flash"),
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    first_error = exc.errors()[0]
    field = ".".join(str(loc) for loc in first_error["loc"] if loc != "body")
    return JSONResponse(
        status_code=400,
        content={"message": f"`{field}` invalid: {first_error['msg']}"},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": exc.detail},
        headers=getattr(exc, "headers", None),
    )


def _extract_citations(text: str) -> list[Citation]:
    citations = []
    seen = set()
    for match in _VERSE_ID_PATTERN.findall(text.lower()):
        if match in seen:
            continue
        seen.add(match)
        verse = get_verse(match)
        if "error" in verse:
            continue
        citations.append(
            Citation(
                verse_id=verse["id"],
                poem=verse.get("poem"),
                tinai=verse.get("tinai"),
                poet=verse.get("poet"),
                pulavar=verse.get("poet"),
            )
        )
    return citations


# DRAFT Tamil, model-facing: the personas' own rule calls citations optional, so
# a turn that will be gated on them has to say so.
_LITERATURE_HINT = (
    "[இலக்கிய வினா: பாடல், புலவர், நூல் பற்றிய ஒவ்வொரு செய்திக்கும் கருவி தந்த பாடல் அடையாளத்தைச் "
    "சுட்டுங்க. சான்று கிடைக்காத செய்தியைச் சொல்ல வேண்டாம்.]\n"
)

_SESSION_FOCUS_HINTS = {
    "agam": (
        "[உரையாடல் வெளி: அகம் — பயனரின் உள்ளம், உணர்வுகள், மன அமைதி, அன்பு, குடும்பம், "
        "நட்பு, தனிமை அல்லது மன அழுத்தம் குறித்து இதமான தூய பேச்சுத் தமிழில் பேசுங்க.]\n"
    ),
    "puram": (
        "[உரையாடல் வெளி: புறம் — பயனரின் வேலை, படிப்பு, வாழ்க்கை முடிவுகள், சமூகம், அறம் "
        "அல்லது அன்றாடச் சவால்கள் குறித்துத் தெளிவான, நடைமுறை தூய பேச்சுத் தமிழில் பேசுங்க.]\n"
    ),
}

_ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Invalid request payload or blocked unsafe input"},
    401: {"model": ErrorResponse, "description": "Missing or invalid Bearer API token"},
    429: {"model": ErrorResponse, "description": "Rate limit exceeded (includes Retry-After header)"},
    502: {"model": ErrorResponse, "description": "Upstream model execution failed"},
}


@app.get(
    "/avai/health",
    response_model=HealthStatusResponse,
    tags=["Health & Discovery"],
    summary="Legacy liveness check",
    description="Returns `{\"status\": \"ok\"}` when the process is alive.",
)
async def health_check() -> dict:
    # Kept byte-for-byte compatible with the original contract; richer probes
    # live at the explicit /live, /ready, and /capabilities routes below.
    return {"status": "ok"}


@app.get(
    "/avai/health/live",
    response_model=HealthLiveResponse,
    tags=["Health & Discovery"],
    summary="Process liveness probe",
    description="Cheap process-level probe (service name, version, uptime). No dependency I/O.",
)
async def health_live() -> dict:
    return health.liveness()


@app.get(
    "/avai/health/ready",
    response_model=HealthReadyResponse,
    responses={503: {"model": HealthReadyResponse, "description": "Critical dependency not ready"}},
    tags=["Health & Discovery"],
    summary="Readiness probe",
    description="Checks corpus, knowledge graph, tiṇai context, and model configuration.",
)
async def health_ready() -> JSONResponse:
    payload, status_code = health.readiness()
    return JSONResponse(
        status_code=status_code,
        content=payload,
        headers={"Cache-Control": "no-store"},
    )


@app.get(
    "/avai/capabilities",
    tags=["Health & Discovery"],
    summary="Discover poets, mode, tools, corpus, and docs links",
    description="Returns live capability metadata including active mode (`personal` vs `scholar`), pulavars, handoffs, corpus counts, and OpenAPI/Postman URLs. Never exposes secrets.",
)
async def avai_capabilities() -> JSONResponse:
    return JSONResponse(
        content=health.capabilities(limiter=_rate_limiter),
        headers={"Cache-Control": "public, max-age=300"},
    )


@app.get(
    "/avai/openapi.json",
    tags=["Health & Discovery"],
    summary="OpenAPI 3.1 schema (JSON)",
    description="Same schema as `/openapi.json`, exposed under `/avai/` for reverse proxies and direct import into Postman, Bruno, Hoppscotch, or Insomnia.",
)
async def avai_openapi_schema() -> JSONResponse:
    return JSONResponse(content=app.openapi())


@app.get(
    "/avai/postman-collection.json",
    tags=["Health & Discovery"],
    summary="Download Postman Collection v2.1",
    description="Auto-generated Postman Collection v2.1 covering every Avai endpoint with `{{base_url}}`, `{{api_token}}`, `{{admin_token}}`, and `{{session_id}}` variables.",
)
async def avai_postman_collection() -> JSONResponse:
    collection = openapi_docs.build_postman_collection(app.openapi())
    return JSONResponse(
        content=collection,
        headers={
            "Content-Disposition": 'attachment; filename="avai-api.postman_collection.json"',
            "Cache-Control": "no-store",
        },
    )


@app.get(
    "/avai/metrics",
    tags=["Observability"],
    summary="In-process telemetry snapshot",
    description="Counters and histograms only — no prompts, responses, or secrets.",
)
async def avai_metrics() -> JSONResponse:
    """Aggregate in-process telemetry for dashboards and smoke checks.

    Contains counters/histograms only — no prompts, responses, or secrets.
    """
    return JSONResponse(
        content=telemetry.snapshot(),
        headers={"Cache-Control": "no-store"},
    )


@app.get(
    "/avai/dataset/stats",
    response_model=DatasetStatsResponse,
    tags=["Observability"],
    summary="Artifact dataset & interaction graph stats",
    description="Observability for the continuous enrichment loop (`store/artifacts.py`, `store/interaction_graph.py`).",
)
async def dataset_stats() -> dict:
    """Observability for the continuous enrichment loop: how big the agent
    artifact dataset has grown, and how big the usage-driven interaction
    graph layer is (see store/artifacts.py, store/interaction_graph.py)."""
    growth = interaction_graph.snapshot()
    return {
        "artifact_count": artifacts.count_artifacts(),
        "interaction_graph": {
            "nodes": len(growth["nodes"]),
            "edges": len(growth["edges"]),
        },
    }


def _capture_artifact(
    *,
    session_id: str,
    user_id: str,
    workflow: str,
    pulavar: str,
    message: str,
    response_text: str,
    citations: list[Citation],
    elapsed_ms: int,
    is_abstained: bool = False,
    evidence_status: str = "verified",
    mode: str = "scholar",
    session_focus: str = "auto",
) -> None:
    """Runs after the response is sent (see BackgroundTasks below) so dataset
    persistence and graph growth never add latency to /avai/ask.

    ``mode``, ``session_focus`` and ``evidence_status`` are stored with the
    artifact so a personal-mode reply that cited nothing can never be mistaken
    for a corpus-verified scholarly answer later (#288 review, item 2).
    """
    citation_dicts = [c.model_dump() for c in citations]
    with telemetry.timer("avai_artifact_persist_duration_ms", pulavar=pulavar):
        artifacts.record_artifact(
            session_id=session_id,
            user_id=user_id,
            workflow=workflow,
            pulavar=pulavar,
            message=message,
            response_text=response_text,
            citations=citation_dicts,
            model=_MODEL_LABEL,
            elapsed_ms=elapsed_ms,
            mode=mode,
            session_focus=session_focus,
            evidence_status=evidence_status,
        )
        interaction_graph.record_interaction(pulavar, citation_dicts)
    telemetry.inc("avai_artifacts_total", pulavar=pulavar, workflow=workflow)
    with telemetry.timer("avai_record_persist_duration_ms", pulavar=pulavar):
        records.record_turn(
            session_id=session_id,
            user_id=user_id,
            question=message,
            pulavar=pulavar,
            workflow=workflow,
            answer=response_text,
            citations=citation_dicts,
            is_abstained=is_abstained,
            evidence_status=evidence_status,
            model=_MODEL_LABEL,
        )


def _care_answer() -> PulavarAnswer:
    return PulavarAnswer(
        answer_text=care.CARE_MESSAGE_TA,
        answer_text_ta=care.CARE_MESSAGE_TA,
        evidence_status="unsupported",
        confidence_score=0.0,
    )


def _event_answer_text(event: Any) -> str:
    """Extract non-thought answer text from a final (non-partial) event."""
    if getattr(event, "partial", False):
        return ""
    return callbacks.content_text(getattr(event, "content", None))


async def _rewrite_persisted_answer(
    *,
    user_id: str,
    session_id: str,
    event: Any,
    text: str,
) -> None:
    """Align the stored in-memory ADK event when fallback finalization ran."""
    if event is not None:
        callbacks.rewrite_event(event, text)
    try:
        session = await _session_service.get_session(
            app_name=sessions.APP_NAME,
            user_id=user_id,
            session_id=session_id,
        )
    except Exception:
        logger.debug("session lookup for transcript rewrite failed", exc_info=True)
        return
    if session is None:
        return
    events = list(getattr(session, "events", None) or [])
    target_id = getattr(event, "id", None)
    stored = next(
        (
            item
            for item in reversed(events)
            if target_id and getattr(item, "id", None) == target_id
        ),
        None,
    )
    if stored is None:
        for item in reversed(events):
            if getattr(item, "author", "") == "user":
                break
            if callbacks.content_text(getattr(item, "content", None)).strip():
                stored = item
                break
    if stored is not None and stored is not event:
        callbacks.rewrite_event(stored, text)


def _care_response(request: AskRequest) -> AskResponse:
    """The fixed helpline reply: no model call, no record, no message in the logs."""
    telemetry.inc("avai_care_notices_total", door="ask")
    return AskResponse(
        session_id=request.session_id or str(uuid.uuid4()),
        workflow="general",
        pulavar="nakkirar",
        poet="nakkirar",
        routing_reason="care_notice",
        response_text=care.CARE_MESSAGE_TA,
        citations=[],
        evidence_status="unsupported",
        pulavar_answer=_care_answer(),
        care_notice=True,
        metadata=AskMetadata(
            model="none",
            elapsed_ms=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            workflow="general",
            routed_pulavar="nakkirar",
            routing_reason="care_notice",
            session_focus=request.session_focus or "auto",
        ),
    )


def _care_discussion(request: DiscussRequest) -> DiscussResponse:
    """The same reply in the discussion shape: no turns, only the message."""
    telemetry.inc("avai_care_notices_total", door="discuss")
    return DiscussResponse(
        discussion=AvaiDiscussion(
            topic=request.topic,
            participants=[],
            rounds=request.rounds,
            summary=DiscussionTurn(
                round=request.rounds + 1,
                stage="summary",
                pulavar="nakkirar",
                answer=_care_answer(),
                accepted=True,
            ),
        ),
        metadata=DiscussMetadata(
            model="none",
            elapsed_ms=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
        ),
        care_notice=True,
    )


@app.post(
    "/avai/ask",
    response_model=AskResponse,
    responses=_ERROR_RESPONSES,
    tags=["Conversation (Ask)"],
    summary="Talk with Avai (Nakkirar entry by default)",
    description=(
        "Starts or continues a personal **Agam** / **Puram** wellness or Sangam discussion session "
        "in warm colloquial pure Tamil.\n\n"
        "- Omit `pulavar` and `workflow` so **Nakkirar** receives the message first and decides "
        "whether to answer himself or call `avvaiyar`, `kapilar`, `tholkappiyar`, or `paranar`.\n"
        "- A message that speaks of self-harm gets a fixed helpline reply (`care_notice: true`); no model "
        "is called and nothing is recorded.\n"
        "- Strict scholarly gating is the default. Personal mode is an operator opt-in "
        "(`AVAI_STRICT_MODE=0`) because its copy is not native-reviewed and it has no "
        "non-professional disclaimer yet.\n"
        "- In a personal-mode deployment the question decides: one about a work, poet, verse, tiṇai or "
        "literary term is still strict, and is declined when its citations cannot be verified.\n"
        "- Anything else is personal conversation, where citations are optional references: real verse "
        "IDs are verified and returned in `citations`, fake IDs are stripped from the reply without "
        "blocking it, and a reply that cited nothing reports `evidence_status: \"conversational\"`.\n"
        "- `strict: false` never weakens a gate: an operator's `AVAI_STRICT_MODE=1` is a floor."
    ),
)
async def ask(
    request: AskRequest, background_tasks: BackgroundTasks, http_request: Request
) -> AskResponse:
    auth.require_api_token(http_request)
    # Before the rate limiter: this reply costs no model call, and a person in
    # danger must not meet a 429.
    if care.needs_care(request.message):
        return _care_response(request)
    await _check_rate_limit(http_request)

    input_safety = safety.inspect_input(request.message)
    if not input_safety.allowed:
        telemetry.inc(
            "avai_safety_blocks_total",
            stage="input",
            category=input_safety.category,
        )
        raise HTTPException(status_code=400, detail=input_safety.reason)

    for expired_user_id, expired_session_id in sessions.pop_expired():
        try:
            await _session_service.delete_session(
                app_name=sessions.APP_NAME,
                user_id=expired_user_id,
                session_id=expired_session_id,
            )
        except Exception:
            logger.debug("expired session eviction failed", exc_info=True)

    # Literature questions always need a verse, even on a personal-mode
    # deployment; everything else follows the operator and the caller.
    literature = (
        scope.is_literature_question(request.message)
        or bool(request.context.poem or request.context.tinai)
        or (
            scope.continues_literature(request.message)
            and sessions.is_literature(request.session_id, request.user_id or "anonymous")
        )
    )
    strict_requested = config.resolve_strict_mode(request.strict)
    effective_strict = literature or strict_requested
    effective_mode = "scholar" if effective_strict else "personal"
    session_focus = request.session_focus or "auto"

    target_pulavar = request.pulavar or request.poet
    if target_pulavar:
        effective_workflow = request.workflow or _PULAVAR_TO_DEFAULT_WORKFLOW.get(
            target_pulavar, "general"
        )
        routing_reason = "explicit_pulavar_selected"
    elif request.workflow:
        effective_workflow = request.workflow
        target_pulavar = _WORKFLOW_TO_PULAVAR.get(request.workflow, "nakkirar")
        routing_reason = "explicit_workflow_selected"
    elif strict_requested:
        effective_workflow, routing_reason = classify_message(request.message)
        target_pulavar = _WORKFLOW_TO_PULAVAR.get(effective_workflow, "nakkirar")
    else:
        # Nakkirar is the single entry point, for literature questions too, and
        # decides whether to reply directly or invite specialist pulavars.
        effective_workflow = "general"
        target_pulavar = "nakkirar"
        routing_reason = "nakkirar_entry_default"

    runner = _RUNNERS.get(target_pulavar, _RUNNERS["nakkirar"])
    telemetry.set_request_identity(
        workflow=effective_workflow, pulavar=target_pulavar
    )
    telemetry.inc(
        "avai_route_total",
        workflow=effective_workflow,
        pulavar=target_pulavar,
        reason=routing_reason,
    )

    session_id = request.session_id or str(uuid.uuid4())
    user_id = request.user_id or "anonymous"
    telemetry.set_request_identity(session_id=session_id, user_id=user_id)

    if not sessions.exists(session_id, user_id):
        # The in-process registry resets on deploy, but a SQL-backed ADK
        # session service may still hold the conversation. Check there before
        # creating, otherwise a restart would try to insert a duplicate id.
        existing = None
        try:
            existing = await _session_service.get_session(
                app_name=sessions.APP_NAME,
                user_id=user_id,
                session_id=session_id,
            )
        except Exception:
            logger.debug("session lookup failed", exc_info=True)
        if existing is None:
            await _session_service.create_session(
                app_name=sessions.APP_NAME, user_id=user_id, session_id=session_id
            )
    sessions.touch(session_id, user_id)
    sessions.set_literature(session_id, user_id, literature)
    # A follow-up names nothing of its own, so scope needs the conversation: an
    # explicit corpus hint, or a turn earlier in this session that asked about
    # the corpus. Without it a continuation was refused as out of scope (#250).
    conversation_in_scope = bool(request.context.poem or request.context.tinai) or (
        sessions.conversation_in_scope(session_id, user_id)
    )
    if not scope.question_is_outside(request.message):
        sessions.mark_in_scope(session_id, user_id)

    outgoing_message = augment_with_context(request.message, request.context)
    # Session focus and the literature rule are application guidance, not
    # something the user said, so they travel in the agent's instruction (see
    # `poets/*.py` + `instructions.py`) rather than being glued onto the user
    # turn (#288 review, item 5). Both are written on every request so a stale
    # one cannot leak into the next turn.
    focus_hint = _SESSION_FOCUS_HINTS.get(session_focus, "")
    literature_hint = _LITERATURE_HINT if literature else ""
    content = types.Content(role="user", parts=[types.Part(text=outgoing_message)])

    provider, model_name = _MODEL_LABEL.split(":", 1)
    start = time.monotonic()
    final_text = ""
    last_answer_event: Any = None
    token_in_total = 0
    token_out_total = 0
    try:
        with callbacks.capture_final_answer(
            user_query=request.message,
            conversation_in_scope=conversation_in_scope,
            strict=effective_strict,
            validator=_citation_validator,
        ) as captured:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=content,
                state_delta={
                    SESSION_FOCUS_STATE_KEY: focus_hint,
                    LITERATURE_RULE_STATE_KEY: literature_hint,
                },
            ):
                token_in, token_out = telemetry.extract_usage(event)
                token_in_total += token_in
                token_out_total += token_out
                chunk = _event_answer_text(event)
                if chunk:
                    final_text += chunk
                    last_answer_event = event
    except Exception as exc:
        # Provider errors can carry request ids, quota details or key hints;
        # log them server-side and give the public a generic message.
        logger.exception("Agent execution failed for pulavar=%s", target_pulavar)
        telemetry.record_model_call(
            provider=provider,
            model=model_name,
            latency_ms=(time.monotonic() - start) * 1000,
            status="error",
        )
        telemetry.inc(
            "avai_agent_errors_total",
            pulavar=target_pulavar,
            error_type=type(exc).__name__,
        )
        detail = "Agent execution failed. Please try again."
        if os.getenv("AVAI_DEBUG_ERRORS") == "1":
            detail = f"Agent execution failed: {exc}"
        raise HTTPException(status_code=502, detail=detail) from exc

    elapsed_ms = int((time.monotonic() - start) * 1000)
    cost_usd = telemetry.record_model_call(
        provider=provider,
        model=model_name,
        latency_ms=elapsed_ms,
        token_in=token_in_total,
        token_out=token_out_total,
        status="ok",
    )
    # The model proposes; Python decides. Callbacks already ran finalize_text()
    # once with these authoritative inputs before ADK persisted the event; fall
    # back to finalizing here only when a path bypassed the callbacks.
    if captured.result is not None:
        final = captured.result
    else:
        final = finalize_text(
            final_text,
            user_query=request.message,
            validator=_citation_validator,
            conversation_in_scope=conversation_in_scope,
            strict=effective_strict,
        )
        if (
            final.blocked
            or final.sanitized
            or final_text.strip() != final.enforcement_text.strip()
        ):
            await _rewrite_persisted_answer(
                user_id=user_id,
                session_id=session_id,
                event=last_answer_event,
                text=final.enforcement_text,
            )
    if not final.output_safety.allowed:
        telemetry.inc(
            "avai_safety_blocks_total",
            stage="output",
            category=final.output_safety.category,
        )
        logger.warning(
            "Sanitized unsafe model output",
            extra={
                "pulavar": target_pulavar,
                "error_code": final.output_safety.category,
            },
        )
        telemetry.inc(
            "avai_safety_redactions_total", category=final.output_safety.category
        )

    # A harness rejection is never returned as a successful answer: the public
    # payload gets the safe abstention, not the rejected text or its citations.
    pulavar_answer = final.public_answer
    if final.blocked:
        telemetry.inc("avai_harness_blocks_total", pulavar=target_pulavar)
        logger.warning(
            "Track D harness rejected model output",
            extra={
                "pulavar": target_pulavar,
                "failed_gates": [gate.value for gate in final.harness.failed_gates],
            },
        )

    for citation in pulavar_answer.citations:
        telemetry.inc("avai_citation_validations_total", valid=str(citation.is_valid))

    if pulavar_answer.is_abstained:
        response_text = pulavar_answer.answer_text
        citations: list[Citation] = []
        effective_claims = pulavar_answer.claims
        is_abstained = True
        abstention_reason = pulavar_answer.abstention_reason
        evidence_status = "abstained"
        telemetry.inc("avai_abstentions_total", reason=abstention_reason)
    else:
        response_text = pulavar_answer.answer_text
        effective_claims = pulavar_answer.claims
        is_abstained = False
        abstention_reason = "none"
        evidence_status = pulavar_answer.evidence_status
        citations = [
            Citation(
                verse_id=c.source_id,
                poem=c.source.poem if c.source else None,
                tinai=c.source.tinai if c.source else None,
                poet=c.source.poet if c.source else None,
                pulavar=c.source.poet if c.source else None,
                citation_id=c.citation_id,
                quote=c.quote,
                verified=c.is_valid,
                is_valid=c.is_valid,
            )
            for c in pulavar_answer.citations
            if c.is_valid
        ]

    background_tasks.add_task(
        _capture_artifact,
        session_id=session_id,
        user_id=user_id,
        workflow=effective_workflow,
        pulavar=target_pulavar,
        message=request.message,
        response_text=response_text,
        citations=citations,
        elapsed_ms=elapsed_ms,
        is_abstained=is_abstained,
        evidence_status=evidence_status,
        mode=effective_mode,
        session_focus=session_focus,
    )

    return AskResponse(
        session_id=session_id,
        workflow=effective_workflow,
        pulavar=target_pulavar,
        poet=target_pulavar,
        routing_reason=routing_reason,
        response_text=response_text,
        citations=citations,
        claims=effective_claims,
        is_abstained=is_abstained,
        abstention_reason=abstention_reason,
        evidence_status=evidence_status,
        pulavar_answer=pulavar_answer,
        muppal=final.harness.to_dict(),
        metadata=AskMetadata(
            model=_MODEL_LABEL,
            elapsed_ms=elapsed_ms,
            timestamp=datetime.now(timezone.utc).isoformat(),
            workflow=effective_workflow,
            routed_pulavar=target_pulavar,
            routing_reason=routing_reason,
            mode=effective_mode,
            session_focus=session_focus,
            token_in=token_in_total,
            token_out=token_out_total,
            cost_usd=cost_usd,
            cost_inr=telemetry.usd_to_inr(cost_usd),
        ),
    )


_DISCUSSION_USER_ID = "avai-discussion"


@app.post(
    "/avai/discuss",
    response_model=DiscussResponse,
    responses=_ERROR_RESPONSES,
    tags=["Council Discussion"],
    summary="Convene a multi-pulavar discussion",
    description=(
        "Nakkirar convenes the council (`avvaiyar`, `kapilar`, `paranar`, `tholkappiyar` by default) "
        "to discuss any Agam, Puram, wellness, life, or Sangam literature topic in warm colloquial "
        "pure Tamil.\n\n"
        "- Strict own-poem citation rules apply by default. Personal discussion mode (`strict: false` "
        "or `AVAI_STRICT_MODE=0`) lets pulavars participate even when retrieval finds no matching "
        "corpus lines, with citations as optional helpful references.\n"
        "- A caller may tighten to `strict: true`; `AVAI_STRICT_MODE=1` is a floor, so nothing lowers it."
    ),
)
async def discuss(request: DiscussRequest, http_request: Request) -> DiscussResponse:
    """அவை discussion mode: several pulavars discuss a topic together."""
    auth.require_api_token(http_request)
    if care.needs_care(request.topic):
        return _care_discussion(request)
    await _check_rate_limit(http_request)

    input_safety = safety.inspect_input(request.topic)
    if not input_safety.allowed:
        telemetry.inc(
            "avai_safety_blocks_total", stage="input", category=input_safety.category
        )
        raise HTTPException(status_code=400, detail=input_safety.reason)

    effective_strict = scope.is_literature_question(
        request.topic
    ) or config.resolve_strict_mode(request.strict)
    effective_mode = "scholar" if effective_strict else "personal"

    provider, model_name = _MODEL_LABEL.split(":", 1)
    usage = {"calls": 0, "token_in": 0, "token_out": 0, "cost_usd": 0.0}

    async def speak(pulavar: str, prompt: str) -> str:
        # Each turn is a fresh one-message session: the prompt carries all the
        # discussion context, so no turn can leak another's hidden state.
        runner = _RUNNERS[pulavar]
        session_id = f"discuss-{uuid.uuid4()}"
        await _session_service.create_session(
            app_name=sessions.APP_NAME, user_id=_DISCUSSION_USER_ID, session_id=session_id
        )
        content = types.Content(role="user", parts=[types.Part(text=prompt)])
        text = ""
        token_in = token_out = 0
        start = time.monotonic()
        status = "ok"
        try:
            with callbacks.defer_callback_enforcement():
                async for event in runner.run_async(
                    user_id=_DISCUSSION_USER_ID, session_id=session_id, new_message=content
                ):
                    event_in, event_out = telemetry.extract_usage(event)
                    token_in += event_in
                    token_out += event_out
                    text += _event_answer_text(event)
        except Exception as exc:
            status = "error"
            telemetry.inc(
                "avai_agent_errors_total", pulavar=pulavar, error_type=type(exc).__name__
            )
            raise
        finally:
            usage["calls"] += 1
            usage["token_in"] += token_in
            usage["token_out"] += token_out
            usage["cost_usd"] += telemetry.record_model_call(
                provider=provider,
                model=model_name,
                latency_ms=(time.monotonic() - start) * 1000,
                token_in=token_in,
                token_out=token_out,
                status=status,
            )
            try:
                await _session_service.delete_session(
                    app_name=sessions.APP_NAME,
                    user_id=_DISCUSSION_USER_ID,
                    session_id=session_id,
                )
            except Exception:
                logger.debug("discussion session cleanup failed", exc_info=True)
        return text

    start = time.monotonic()
    try:
        discussion = await run_discussion(
            request.topic,
            speak,
            participants=request.participants,
            rounds=request.rounds,
            validator=_citation_validator,
            strict=effective_strict,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DiscussionError as exc:
        logger.error("Avai discussion failed: every model call errored")
        detail = "Agent execution failed. Please try again."
        if os.getenv("AVAI_DEBUG_ERRORS") == "1":
            detail = f"Agent execution failed: {exc}"
        raise HTTPException(status_code=502, detail=detail) from exc

    for turn in [*discussion.turns, discussion.summary]:
        telemetry.inc(
            "avai_discussion_turns_total",
            pulavar=turn.pulavar,
            stage=turn.stage,
            rejection=turn.rejection,
        )

    return DiscussResponse(
        discussion=discussion,
        metadata=DiscussMetadata(
            model=_MODEL_LABEL,
            elapsed_ms=int((time.monotonic() - start) * 1000),
            timestamp=datetime.now(timezone.utc).isoformat(),
            mode=effective_mode,
            model_calls=usage["calls"],
            token_in=usage["token_in"],
            token_out=usage["token_out"],
            cost_usd=usage["cost_usd"],
            cost_inr=telemetry.usd_to_inr(usage["cost_usd"]),
        ),
    )


# --- research records -------------------------------------------------------
# One citable record per session (store/records.py). Reads and writes go through
# the same optional bearer token as /avai/ask: records hold user questions.
# The session id is an unguessable uuid4 and acts as the record capability.
# Listing by user_id is operator-only: user_id is caller-supplied, so a public
# list route would let anyone read another user's questions by naming their id.
# It needs AVAI_RECORDS_ADMIN_TOKEN in the X-Avai-Admin-Token header (its own
# header, because Authorization already carries AVAI_API_TOKEN) and is a 404
# when that variable is unset. "anonymous" is never listable: every caller who
# omits user_id shares it.

_EXPORT_MEDIA = {
    "json": "application/json",
    "markdown": "text/markdown; charset=utf-8",
    "bibtex": "application/x-bibtex; charset=utf-8",
}
_EXPORT_SUFFIX = {"json": "json", "markdown": "md", "bibtex": "bib"}


def _require_records(http_request: Request) -> None:
    auth.require_api_token(http_request)
    if not records.enabled():
        raise HTTPException(status_code=404, detail="Research records are disabled.")


def _require_records_admin(http_request: Request) -> None:
    expected = os.getenv("AVAI_RECORDS_ADMIN_TOKEN")
    if not expected:
        # Unconfigured means the route does not exist for this deploy.
        raise HTTPException(status_code=404, detail="Not Found")
    provided = http_request.headers.get("x-avai-admin-token", "")
    if not hmac.compare_digest(provided, expected):
        telemetry.inc(
            "avai_auth_failures_total", route=telemetry.route_label(http_request)
        )
        raise HTTPException(status_code=403, detail="Listing records needs the operator token.")


def _load_record(session_id: str) -> dict:
    try:
        return records.get_record(session_id)
    except records.RecordNotFound as exc:
        raise HTTPException(status_code=404, detail="No research record for this session.") from exc


@app.get(
    "/avai/records",
    response_model=RecordListResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Missing user_id or user_id=anonymous"},
        401: {"model": ErrorResponse, "description": "Missing or invalid Bearer API token"},
        403: {"model": ErrorResponse, "description": "Missing or invalid X-Avai-Admin-Token"},
        404: {"model": ErrorResponse, "description": "Records disabled or admin token unconfigured"},
    },
    tags=["Research Records"],
    summary="List session records for a user (operator only)",
    description="Requires `AVAI_RECORDS_ADMIN_TOKEN` in the `X-Avai-Admin-Token` header. Returns 404 when unconfigured.",
)
async def list_research_records(
    http_request: Request, user_id: str, limit: int = 50
) -> dict:
    _require_records(http_request)
    _require_records_admin(http_request)
    if not user_id.strip() or user_id == "anonymous":
        raise HTTPException(
            status_code=400,
            detail="`user_id` is required to list records; anonymous records are reachable by session id only.",
        )
    limit = max(1, min(limit, 200))
    return {"records": records.list_records(user_id, limit=limit)}


@app.get(
    "/avai/records/{session_id}",
    response_model=RecordSummaryResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid Bearer API token"},
        404: {"model": ErrorResponse, "description": "No record for this session_id or records disabled"},
    },
    tags=["Research Records"],
    summary="Get a session record",
    description="Returns the full conversation record, verified citations, and notes for a `session_id`.",
)
async def get_research_record(session_id: str, http_request: Request) -> JSONResponse:
    _require_records(http_request)
    return JSONResponse(content=_load_record(session_id), headers={"Cache-Control": "no-store"})


@app.get(
    "/avai/records/{session_id}/export",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid export format (use json, markdown, or bibtex)"},
        401: {"model": ErrorResponse, "description": "Missing or invalid Bearer API token"},
        404: {"model": ErrorResponse, "description": "No record for this session_id or records disabled"},
    },
    tags=["Research Records"],
    summary="Export a session record (JSON, Markdown, or BibTeX)",
    description="Downloads the session record as JSON, Obsidian-ready Markdown, or BibTeX.",
)
async def export_research_record(
    session_id: str, http_request: Request, format: str = "markdown"
):
    _require_records(http_request)
    if format not in _EXPORT_MEDIA:
        raise HTTPException(
            status_code=400, detail="`format` invalid: use json, markdown or bibtex"
        )
    record = _load_record(session_id)
    filename = f"{record['record_id']}.{_EXPORT_SUFFIX[format]}"
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Cache-Control": "no-store",
    }
    if format == "json":
        return JSONResponse(content=record, headers=headers)
    body = records.to_markdown(record) if format == "markdown" else records.to_bibtex(record)
    return PlainTextResponse(content=body, media_type=_EXPORT_MEDIA[format], headers=headers)


@app.post(
    "/avai/records/{session_id}/annotations",
    response_model=AnnotationResponse,
    status_code=201,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid annotation (turn or verse_id not in record)"},
        401: {"model": ErrorResponse, "description": "Missing or invalid Bearer API token"},
        404: {"model": ErrorResponse, "description": "No record for this session_id or records disabled"},
    },
    tags=["Research Records"],
    summary="Add a note to a session record",
    description="Attaches a personal reflection or researcher annotation to a session, turn, or cited verse.",
)
async def annotate_research_record(
    session_id: str, request: AnnotationRequest, http_request: Request
) -> dict:
    _require_records(http_request)
    try:
        annotation = records.add_annotation(
            session_id,
            note=request.note,
            author=request.author or "anonymous",
            turn=request.turn,
            verse_id=request.verse_id,
        )
    except records.RecordNotFound as exc:
        raise HTTPException(status_code=404, detail="No research record for this session.") from exc
    except records.InvalidAnnotation as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    telemetry.inc("avai_record_annotations_total")
    return annotation
