"""FastAPI service for deployment risk scoring and gate decisions."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from ai_incident_prevention.config import FEATURE_COLUMNS
from ai_incident_prevention.model_io import load_metadata, load_model
from ai_incident_prevention.score import score_signals
from app.policy import decide_gate_action
from app.schemas import (
    BatchScoreRequest,
    BatchScoreResponse,
    GateDecision,
    ScoreRequest,
    ScoreResponse,
)
from app.settings import Settings

settings = Settings()
logger = logging.getLogger(settings.service_name)
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(message)s",
)

app = FastAPI(title="AI Incident Risk Gate", version="1.0.0")
AUDIT_LOG_PATH = Path("logs/gate_audit.jsonl")
AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
REQUEST_LATENCY_SECONDS = Histogram(
    "risk_gate_request_latency_seconds",
    "Latency for risk gate API requests",
    ["path", "method", "status_code"],
)
GATE_DECISIONS_TOTAL = Counter(
    "risk_gate_decisions_total",
    "Count of gate decisions by type",
    ["decision"],
)
PREDICTED_RISK_LEVEL_TOTAL = Counter(
    "risk_gate_predicted_risk_level_total",
    "Count of predicted risk levels",
    ["risk_level"],
)


def _load_runtime_assets() -> tuple[object, dict]:
    model_path = settings.model_path
    metadata_path = settings.metadata_path
    current_pointer = Path(settings.registry_current_path)
    if settings.use_registry_pointer and current_pointer.exists():
        pointer = json.loads(current_pointer.read_text(encoding="utf-8"))
        model_path = pointer.get("model_path", model_path)
        metadata_path = pointer.get("metadata_path", metadata_path)

    model = load_model(model_path)
    metadata = load_metadata(metadata_path)
    metadata.setdefault("chosen_threshold", 0.5)
    metadata.setdefault("model_version", "unversioned")
    return model, metadata


def _request_to_dataframe(payload: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(payload, columns=FEATURE_COLUMNS)


def _audit_log(event: dict) -> None:
    event["ts_utc"] = datetime.now(timezone.utc).isoformat()
    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(event) + "\n")
    logger.info(json.dumps(event))


@app.middleware("http")
async def set_request_context(request: Request, call_next):
    correlation_id = request.headers.get("x-correlation-id", str(uuid.uuid4()))
    request.state.correlation_id = correlation_id
    start_time = perf_counter()

    body = await request.body()
    if len(body) > settings.max_request_size_bytes:
        return JSONResponse(
            status_code=413,
            content={"detail": "Request body too large"},
            headers={"x-correlation-id": correlation_id},
        )

    response = await call_next(request)
    response.headers["x-correlation-id"] = correlation_id
    REQUEST_LATENCY_SECONDS.labels(
        path=request.url.path,
        method=request.method,
        status_code=str(response.status_code),
    ).observe(perf_counter() - start_time)
    return response


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    try:
        _load_runtime_assets()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Not ready: {exc}") from exc
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/score", response_model=ScoreResponse)
def score(request: ScoreRequest, raw_request: Request):
    correlation_id = raw_request.state.correlation_id
    try:
        model, metadata = _load_runtime_assets()
        threshold = float(metadata.get("chosen_threshold", 0.5))

        signal = request.signal.model_dump()
        scored = score_signals(
            model=model,
            signals=_request_to_dataframe([signal]),
            alert_threshold=threshold,
        ).iloc[0]

        policy = decide_gate_action(
            risk_level=str(scored["risk_level"]),
            probability=float(scored["incident_risk_prob"]),
        )

        response = ScoreResponse(
            incident_risk_prob=float(scored["incident_risk_prob"]),
            risk_level=str(scored["risk_level"]),
            recommended_action=str(scored["recommended_action"]),
            should_alert=bool(scored["should_alert"]),
            gate=GateDecision(
                decision=policy.decision,
                reason=policy.reason,
                should_alert=policy.should_alert,
            ),
            threshold=threshold,
            model_version=str(metadata.get("model_version", "unversioned")),
            deployment_id=request.deployment_id,
            service_name=request.service_name,
            environment=request.environment or settings.environment,
        )

        _audit_log(
            {
                "event": "gate_decision",
                "correlation_id": correlation_id,
                "deployment_id": request.deployment_id,
                "service_name": request.service_name,
                "environment": request.environment or settings.environment,
                "decision": response.gate.decision,
                "reason": response.gate.reason,
                "risk_level": response.risk_level,
                "incident_risk_prob": response.incident_risk_prob,
                "threshold": response.threshold,
                "model_version": response.model_version,
            }
        )
        GATE_DECISIONS_TOTAL.labels(decision=response.gate.decision).inc()
        PREDICTED_RISK_LEVEL_TOTAL.labels(risk_level=response.risk_level).inc()
        return response
    except Exception as exc:
        policy_decision = "proceed" if settings.fail_mode == "fail_open" else "block"
        _audit_log(
            {
                "event": "gate_error",
                "correlation_id": correlation_id,
                "decision": policy_decision,
                "error": str(exc),
                "fail_mode": settings.fail_mode,
            }
        )
        if settings.fail_mode == "fail_open":
            return ScoreResponse(
                incident_risk_prob=0.0,
                risk_level="LOW",
                recommended_action="Risk service degraded. Continue with caution.",
                should_alert=True,
                gate=GateDecision(
                    decision="proceed",
                    reason="Risk service unavailable; fail-open policy allowed deployment.",
                    should_alert=True,
                ),
                threshold=0.0,
                model_version="unavailable",
                deployment_id=request.deployment_id,
                service_name=request.service_name,
                environment=request.environment or settings.environment,
            )
        raise HTTPException(status_code=503, detail=f"Scoring unavailable: {exc}") from exc


@app.post("/score/batch", response_model=BatchScoreResponse)
def score_batch(request: BatchScoreRequest, raw_request: Request):
    correlation_id = raw_request.state.correlation_id
    model, metadata = _load_runtime_assets()
    threshold = float(metadata.get("chosen_threshold", 0.5))
    model_version = str(metadata.get("model_version", "unversioned"))

    payload = [signal.model_dump() for signal in request.signals]
    scored = score_signals(
        model=model,
        signals=_request_to_dataframe(payload),
        alert_threshold=threshold,
    )
    results: list[ScoreResponse] = []
    for _, row in scored.iterrows():
        policy = decide_gate_action(
            risk_level=str(row["risk_level"]),
            probability=float(row["incident_risk_prob"]),
        )
        results.append(
            ScoreResponse(
                incident_risk_prob=float(row["incident_risk_prob"]),
                risk_level=str(row["risk_level"]),
                recommended_action=str(row["recommended_action"]),
                should_alert=bool(row["should_alert"]),
                gate=GateDecision(
                    decision=policy.decision,
                    reason=policy.reason,
                    should_alert=policy.should_alert,
                ),
                threshold=threshold,
                model_version=model_version,
                environment=request.environment or settings.environment,
            )
        )

    _audit_log(
        {
            "event": "batch_gate_decision",
            "correlation_id": correlation_id,
            "environment": request.environment or settings.environment,
            "count": len(results),
            "blocks": sum(1 for item in results if item.gate.decision == "block"),
            "manual_approvals": sum(
                1 for item in results if item.gate.decision == "manual_approval"
            ),
        }
    )
    for result in results:
        GATE_DECISIONS_TOTAL.labels(decision=result.gate.decision).inc()
        PREDICTED_RISK_LEVEL_TOTAL.labels(risk_level=result.risk_level).inc()
    return BatchScoreResponse(results=results, count=len(results))
