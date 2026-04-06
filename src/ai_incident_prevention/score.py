"""Inference and prevention recommendation logic."""

from __future__ import annotations

import pandas as pd

from .config import FEATURE_COLUMNS, PREVENTION_PLAYBOOK, RISK_THRESHOLDS


def risk_level(probability: float) -> str:
    """Map probability into an operational risk label."""
    if probability >= RISK_THRESHOLDS["CRITICAL"]:
        return "CRITICAL"
    if probability >= RISK_THRESHOLDS["HIGH"]:
        return "HIGH"
    if probability >= RISK_THRESHOLDS["MEDIUM"]:
        return "MEDIUM"
    return "LOW"


def prevention_action(level: str) -> str:
    """Return playbook action for a risk level."""
    return PREVENTION_PLAYBOOK[level]


def score_signals(
    model,
    signals: pd.DataFrame,
    alert_threshold: float,
) -> pd.DataFrame:
    """Score incoming signals and attach alert/recommendation columns."""
    missing = set(FEATURE_COLUMNS).difference(signals.columns)
    if missing:
        raise ValueError(f"Input signals are missing feature columns: {sorted(missing)}")

    output = signals.copy()
    output["incident_risk_prob"] = model.predict_proba(output[FEATURE_COLUMNS])[:, 1]
    output["risk_level"] = output["incident_risk_prob"].apply(risk_level)
    output["recommended_action"] = output["risk_level"].apply(prevention_action)
    output["should_alert"] = output["incident_risk_prob"] >= alert_threshold
    return output.sort_values("incident_risk_prob", ascending=False)
