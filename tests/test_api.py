"""Integration tests for scoring API."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api import app


def test_health_and_ready_endpoints():
    client = TestClient(app)

    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_score_endpoint_returns_gate_decision():
    client = TestClient(app)
    payload = {
        "deployment_id": "deploy-123",
        "service_name": "checkout-api",
        "environment": "staging",
        "signal": {
            "cpu_usage": 90,
            "memory_usage": 85,
            "error_rate": 15.0,
            "latency_p95_ms": 700,
            "deploys_last_24h": 6,
            "change_failure_rate": 0.35,
            "failed_logins": 4,
            "ticket_volume": 16,
            "hour_of_day": 18,
            "is_weekend": 0,
        },
    }

    response = client.post("/score", json=payload)
    assert response.status_code == 200
    body = response.json()

    assert 0 <= body["incident_risk_prob"] <= 1
    assert body["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    assert body["gate"]["decision"] in {"proceed", "manual_approval", "block"}
    assert "x-correlation-id" in response.headers
