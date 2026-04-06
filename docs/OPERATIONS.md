# Operations Guide

## Service Endpoints

- `GET /healthz`: process health.
- `GET /readyz`: model + metadata readiness.
- `GET /metrics`: Prometheus metrics.
- `POST /score`: single deployment gate decision.
- `POST /score/batch`: batch gate decisions.

## Core Metrics

- `risk_gate_request_latency_seconds{path,method,status_code}`
- `risk_gate_decisions_total{decision}`
- `risk_gate_predicted_risk_level_total{risk_level}`

## Audit Logging

- API writes immutable JSONL gate logs to `logs/gate_audit.jsonl`.
- CI/CD gate client writes decision logs to `logs/cicd_gate_decision.json`.
- Every gate decision must include:
  - correlation ID
  - model version
  - threshold
  - risk probability
  - decision and reason

## Alerting Rules (Recommended)

- Page on-call when:
  - `/readyz` fails for 3 consecutive checks.
  - `risk_gate_decisions_total{decision="block"}` spikes above baseline.
  - request latency SLO breached (`p95 > 300ms` sustained for 10m).
- Slack alert when:
  - any `CRITICAL` prediction occurs in production.

## Security Controls Implemented

- Strict request schema validation (Pydantic `extra="forbid"`).
- Request body size limit (`MAX_REQUEST_SIZE_BYTES`).
- Non-root container runtime and dropped Linux capabilities.
- Kubernetes RBAC scoped to readonly config/secret access.
- NetworkPolicy restricting ingress to CI/CD namespace.
- Secret separation via Kubernetes Secret (never in ConfigMap).
- CI security scans (`bandit`, `pip-audit`).

## Incident Runbook

1. If gate service down:
   - Evaluate `GATE_FAIL_MODE` for current environment.
   - For production, prefer `fail_closed` unless approved exception exists.
2. If false positives spike:
   - Compare live feature distribution against training baseline.
   - Roll back model pointer using `scripts/rollback_model.py`.
3. If model artifacts missing/corrupt:
   - Promote last known good version.
   - Redeploy API pod set.
