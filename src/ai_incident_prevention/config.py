"""Shared configuration for the incident prevention system."""

from __future__ import annotations

FEATURE_COLUMNS = [
    "cpu_usage",
    "memory_usage",
    "error_rate",
    "latency_p95_ms",
    "deploys_last_24h",
    "change_failure_rate",
    "failed_logins",
    "ticket_volume",
    "hour_of_day",
    "is_weekend",
]

TARGET_COLUMN = "incident_next_hour"

RISK_THRESHOLDS = {
    "CRITICAL": 0.80,
    "HIGH": 0.60,
    "MEDIUM": 0.35,
}

PREVENTION_PLAYBOOK = {
    "CRITICAL": (
        "Auto-scale now, freeze risky deploys, page on-call SRE, and run rollback readiness checks."
    ),
    "HIGH": "Increase replica count, enforce deployment approval gates, and tighten alerting.",
    "MEDIUM": "Run synthetic checks, monitor aggressively, and throttle non-essential jobs.",
    "LOW": "Normal operations. Keep baseline monitoring active.",
}
