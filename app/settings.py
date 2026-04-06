"""Runtime settings for deployment service."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application settings from environment variables."""

    model_path: str = os.getenv("MODEL_PATH", "models/incident_model.joblib")
    metadata_path: str = os.getenv("MODEL_METADATA_PATH", "models/model_metrics.json")
    registry_current_path: str = os.getenv("REGISTRY_CURRENT_PATH", "registry/current.json")
    use_registry_pointer: bool = os.getenv("USE_REGISTRY_POINTER", "true").lower() == "true"
    max_request_size_bytes: int = int(os.getenv("MAX_REQUEST_SIZE_BYTES", "262144"))
    service_name: str = os.getenv("SERVICE_NAME", "ai-incident-risk-gate")
    environment: str = os.getenv("APP_ENV", "dev")
    fail_mode: str = os.getenv("GATE_FAIL_MODE", "fail_open")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
