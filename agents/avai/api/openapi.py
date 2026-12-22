"""OpenAPI / Swagger enrichment and Postman Collection v2.1 exporter for Avai API.

Every REST endpoint is grouped by tag, annotated with auth schemes so Swagger UI's
"Authorize" button works, and exportable directly to Postman / Bruno / Hoppscotch
via ``/openapi.json``, ``/avai/openapi.json``, or ``/avai/postman-collection.json``.
"""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

OPENAPI_TAGS = [
    {
        "name": "Health & Discovery",
        "description": "Liveness, readiness, capability catalogue, and API schema downloads (public).",
    },
    {
        "name": "Conversation (Ask)",
        "description": (
            "Personal Agam & Puram wellness and discussion space in colloquial pure Tamil. "
            "Nakkirar is the default entry point and decides whether to reply directly or "
            "invite other pulavars."
        ),
    },
    {
        "name": "Council Discussion",
        "description": "Multi-pulavar roundtable discussion convened and summarised by Nakkirar.",
    },
    {
        "name": "Research Records",
        "description": "Session records, Markdown/BibTeX/JSON exports, and personal/research notes.",
    },
    {
        "name": "Observability",
        "description": "In-process telemetry metrics and enrichment dataset statistics (public).",
    },
]

SECURITY_SCHEMES = {
    "BearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "token",
        "description": "Optional API bearer token (`AVAI_API_TOKEN`). Leave empty when auth is disabled locally.",
    },
    "AdminTokenAuth": {
        "type": "apiKey",
        "in": "header",
        "name": "X-Avai-Admin-Token",
        "description": "Operator-only token (`AVAI_RECORDS_ADMIN_TOKEN`) required for `GET /avai/records`.",
    },
}

_BEARER_PROTECTED_PREFIXES = ("/avai/ask", "/avai/discuss", "/avai/records")
_ADMIN_PROTECTED_EXACT = {("get", "/avai/records")}


def configure_openapi(app: FastAPI) -> None:
    """Attach a custom OpenAPI generator with security schemes and per-route auth."""

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=OPENAPI_TAGS,
        )
        components = schema.setdefault("components", {})
        schemes = components.setdefault("securitySchemes", {})
        schemes.update(SECURITY_SCHEMES)

        for path, path_item in schema.get("paths", {}).items():
            for method, operation in path_item.items():
                if not isinstance(operation, dict):
                    continue
                if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                    continue
                if (method.lower(), path) in _ADMIN_PROTECTED_EXACT:
                    operation["security"] = [{"BearerAuth": [], "AdminTokenAuth": []}]
                elif path.startswith(_BEARER_PROTECTED_PREFIXES):
                    operation["security"] = [{"BearerAuth": []}]

        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi


def _sample_from_schema(schema: dict[str, Any], root: dict[str, Any], depth: int = 0) -> Any:
    """Build a minimal JSON example payload from an OpenAPI schema object."""
    if depth > 4:
        return {}
    if "example" in schema:
        return schema["example"]
    if schema.get("examples"):
        return schema["examples"][0]
    if "$ref" in schema:
        ref_name = schema["$ref"].rsplit("/", 1)[-1]
        target = root.get("components", {}).get("schemas", {}).get(ref_name, {})
        return _sample_from_schema(target, root, depth + 1)
    if "anyOf" in schema:
        for branch in schema["anyOf"]:
            if branch.get("type") != "null":
                return _sample_from_schema(branch, root, depth + 1)
        return None
    if "enum" in schema and schema["enum"]:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        props = schema.get("properties", {})
        required = set(schema.get("required", ()))
        out = {}
        for key, prop in props.items():
            if key in required or "default" in prop:
                out[key] = (
                    prop["default"]
                    if "default" in prop
                    else _sample_from_schema(prop, root, depth + 1)
                )
        return out
    if kind == "array":
        items = schema.get("items", {})
        return [_sample_from_schema(items, root, depth + 1)]
    if kind == "integer":
        return 1
    if kind == "number":
        return 0.0
    if kind == "boolean":
        return False
    return "string"


def _postman_url(path: str, parameters: list[dict[str, Any]]) -> dict[str, Any]:
    converted = re.sub(r"\{([^}]+)\}", r"{{\1}}", path)
    segments = [seg for seg in converted.strip("/").split("/") if seg]
    query = []
    for param in parameters:
        if param.get("in") != "query":
            continue
        example = param.get("example")
        if example is None:
            schema = param.get("schema", {})
            example = schema.get("default", "")
        query.append(
            {
                "key": param["name"],
                "value": str(example),
                "description": param.get("description", ""),
                "disabled": not param.get("required", False),
            }
        )
    raw_query = "&".join(f"{q['key']}={q['value']}" for q in query if not q["disabled"])
    raw = f"{{{{base_url}}}}{converted}" + (f"?{raw_query}" if raw_query else "")
    url_obj: dict[str, Any] = {
        "raw": raw,
        "host": ["{{base_url}}"],
        "path": segments,
    }
    if query:
        url_obj["query"] = query
    return url_obj


def build_postman_collection(openapi_schema: dict[str, Any]) -> dict[str, Any]:
    """Convert the FastAPI OpenAPI 3.1 schema into a Postman Collection v2.1 dict."""
    info = openapi_schema.get("info", {})
    folders: dict[str, list[dict[str, Any]]] = {}

    for path, path_item in openapi_schema.get("paths", {}).items():
        for method, operation in path_item.items():
            method_lower = method.lower()
            if method_lower not in {"get", "post", "put", "patch", "delete"}:
                continue
            tag = (operation.get("tags") or ["General"])[0]
            parameters = operation.get("parameters", [])
            headers = [{"key": "Accept", "value": "application/json"}]

            security = operation.get("security") or []
            if any("BearerAuth" in s for s in security):
                headers.append({"key": "Authorization", "value": "Bearer {{api_token}}"})
            if any("AdminTokenAuth" in s for s in security):
                headers.append({"key": "X-Avai-Admin-Token", "value": "{{admin_token}}"})

            request_obj: dict[str, Any] = {
                "method": method_lower.upper(),
                "header": headers,
                "url": _postman_url(path, parameters),
                "description": operation.get("description", ""),
            }

            body_spec = (
                operation.get("requestBody", {})
                .get("content", {})
                .get("application/json")
            )
            if body_spec:
                headers.append({"key": "Content-Type", "value": "application/json"})
                sample: Any = None
                if "example" in body_spec:
                    sample = body_spec["example"]
                elif body_spec.get("examples"):
                    first_example = next(iter(body_spec["examples"].values()))
                    sample = first_example.get("value")
                else:
                    sample = _sample_from_schema(body_spec.get("schema", {}), openapi_schema)
                request_obj["body"] = {
                    "mode": "raw",
                    "raw": json.dumps(sample, ensure_ascii=False, indent=2),
                    "options": {"raw": {"language": "json"}},
                }

            folders.setdefault(tag, []).append(
                {
                    "name": operation.get("summary") or f"{method_lower.upper()} {path}",
                    "request": request_obj,
                }
            )

    return {
        "info": {
            "name": info.get("title", "Avai API"),
            "description": info.get("description", ""),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "version": info.get("version", "0.2.0"),
        },
        "variable": [
            {"key": "base_url", "value": "http://localhost:8080"},
            {"key": "api_token", "value": ""},
            {"key": "admin_token", "value": ""},
            {"key": "session_id", "value": ""},
        ],
        "item": [{"name": tag, "item": items} for tag, items in folders.items()],
    }


__all__ = [
    "OPENAPI_TAGS",
    "SECURITY_SCHEMES",
    "build_postman_collection",
    "configure_openapi",
]
