"""Risk-gate decision policy for CI/CD deployment checks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyDecision:
    """Deployment policy outcome derived from risk level."""

    decision: str
    should_alert: bool
    reason: str


def decide_gate_action(risk_level: str, probability: float) -> PolicyDecision:
    """Map risk label to deployment gate action."""
    if risk_level == "CRITICAL":
        return PolicyDecision(
            decision="block",
            should_alert=True,
            reason=f"Critical risk detected ({probability:.3f}). Deployment must be blocked.",
        )
    if risk_level == "HIGH":
        return PolicyDecision(
            decision="manual_approval",
            should_alert=True,
            reason=f"High risk detected ({probability:.3f}). Manual approval required.",
        )
    return PolicyDecision(
        decision="proceed",
        should_alert=False,
        reason=f"Risk level {risk_level} ({probability:.3f}) is within auto-deploy policy.",
    )
