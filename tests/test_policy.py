"""Unit tests for CI/CD gate policy."""

from app.policy import decide_gate_action


def test_critical_blocks_deployment():
    outcome = decide_gate_action("CRITICAL", 0.95)
    assert outcome.decision == "block"
    assert outcome.should_alert is True


def test_high_requires_manual_approval():
    outcome = decide_gate_action("HIGH", 0.72)
    assert outcome.decision == "manual_approval"
    assert outcome.should_alert is True


def test_medium_allows_proceed():
    outcome = decide_gate_action("MEDIUM", 0.42)
    assert outcome.decision == "proceed"
    assert outcome.should_alert is False
