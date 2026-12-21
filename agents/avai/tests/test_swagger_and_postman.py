"""Tests for Swagger UI, ReDoc, OpenAPI 3.1 schema, and Postman Collection v2.1."""

from fastapi.testclient import TestClient

from avai import health
from avai.api import app as app_module

client = TestClient(app_module.app)


def test_swagger_redoc_openapi_and_postman_cover_all_routes():
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200

    spec_resp = client.get("/openapi.json")
    assert spec_resp.status_code == 200
    spec = spec_resp.json()

    alias_resp = client.get("/avai/openapi.json")
    assert alias_resp.status_code == 200
    assert alias_resp.json()["paths"].keys() == spec["paths"].keys()

    expected_paths = {
        "/avai/health",
        "/avai/health/live",
        "/avai/health/ready",
        "/avai/capabilities",
        "/avai/openapi.json",
        "/avai/postman-collection.json",
        "/avai/metrics",
        "/avai/dataset/stats",
        "/avai/ask",
        "/avai/discuss",
        "/avai/records",
        "/avai/records/{session_id}",
        "/avai/records/{session_id}/export",
        "/avai/records/{session_id}/annotations",
    }
    assert expected_paths <= set(spec["paths"].keys())
    assert "BearerAuth" in spec["components"]["securitySchemes"]
    assert "AdminTokenAuth" in spec["components"]["securitySchemes"]
    assert spec["paths"]["/avai/ask"]["post"]["security"] == [{"BearerAuth": []}]
    assert spec["paths"]["/avai/records"]["get"]["security"] == [
        {"BearerAuth": [], "AdminTokenAuth": []}
    ]

    postman_resp = client.get("/avai/postman-collection.json")
    assert postman_resp.status_code == 200
    assert "avai-api.postman_collection.json" in postman_resp.headers["content-disposition"]
    collection = postman_resp.json()
    assert collection["info"]["schema"].endswith("/collection/v2.1.0/collection.json")
    var_keys = {v["key"] for v in collection["variable"]}
    assert {"base_url", "api_token", "admin_token", "session_id"} <= var_keys
    assert len(collection["item"]) >= 4


def test_capabilities_advertises_docs_links():
    caps = health.capabilities()
    assert caps["docs"]["swagger_ui"] == "/docs"
    assert caps["docs"]["postman_collection"] == "/avai/postman-collection.json"
    assert caps["features"]["swagger_openapi"] is True
    assert caps["features"]["postman_collection"] is True
