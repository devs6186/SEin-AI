"""Pydantic schemas for request/response contract."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SignalFeatures(BaseModel):
    """Feature payload accepted by scoring endpoint."""

    model_config = ConfigDict(extra="forbid")

    cpu_usage: float = Field(ge=0, le=100)
    memory_usage: float = Field(ge=0, le=100)
    error_rate: float = Field(ge=0, le=1000)
    latency_p95_ms: float = Field(ge=0, le=10000)
    deploys_last_24h: int = Field(ge=0, le=200)
    change_failure_rate: float = Field(ge=0, le=1)
    failed_logins: int = Field(ge=0, le=5000)
    ticket_volume: int = Field(ge=0, le=5000)
    hour_of_day: int = Field(ge=0, le=23)
    is_weekend: int = Field(ge=0, le=1)


class ScoreRequest(BaseModel):
    """Single score request."""

    signal: SignalFeatures
    deployment_id: str | None = Field(default=None, max_length=128)
    service_name: str | None = Field(default=None, max_length=128)
    environment: str | None = Field(default=None, max_length=32)


class BatchScoreRequest(BaseModel):
    """Batch score request for CI/CD prechecks."""

    signals: list[SignalFeatures] = Field(min_length=1, max_length=500)
    environment: str | None = Field(default=None, max_length=32)


class GateDecision(BaseModel):
    """Result returned to CI/CD gate."""

    decision: Literal["proceed", "manual_approval", "block"]
    reason: str
    should_alert: bool


class ScoreResponse(BaseModel):
    """Single score response."""

    incident_risk_prob: float
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    recommended_action: str
    should_alert: bool
    gate: GateDecision
    threshold: float
    model_version: str
    deployment_id: str | None = None
    service_name: str | None = None
    environment: str | None = None


class BatchScoreResponse(BaseModel):
    """Batch score response."""

    results: list[ScoreResponse]
    count: int
