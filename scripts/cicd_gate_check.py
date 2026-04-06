"""CI/CD risk gate client for deployment pipeline enforcement."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Call risk gate API and enforce policy.")
    parser.add_argument("--api-url", required=True, help="Risk gate /score endpoint URL.")
    parser.add_argument(
        "--payload-file",
        required=True,
        help="JSON file containing payload for /score request.",
    )
    parser.add_argument(
        "--audit-output",
        default="logs/cicd_gate_decision.json",
        help="Path for audit decision output JSON.",
    )
    parser.add_argument(
        "--timeout-seconds", type=int, default=10, help="HTTP timeout in seconds."
    )
    parser.add_argument(
        "--fail-open",
        action="store_true",
        help="Proceed when risk-gate service is unavailable.",
    )
    return parser.parse_args()


def load_payload(path: str) -> dict:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Payload file not found: {file_path}")
    return json.loads(file_path.read_text(encoding="utf-8"))


def write_audit(path: str, payload: dict) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    request_payload = load_payload(args.payload_file)
    event_base = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "api_url": args.api_url,
        "payload_file": args.payload_file,
    }

    try:
        response = requests.post(
            args.api_url, json=request_payload, timeout=args.timeout_seconds
        )
        response.raise_for_status()
        body = response.json()
        decision = body["gate"]["decision"]
        audit = {
            **event_base,
            "status": "ok",
            "decision": decision,
            "risk_level": body.get("risk_level"),
            "incident_risk_prob": body.get("incident_risk_prob"),
            "reason": body["gate"]["reason"],
            "response": body,
        }
        write_audit(args.audit_output, audit)

        print(f"Gate decision: {decision}")
        print(f"Reason: {body['gate']['reason']}")
        print(f"Audit written: {args.audit_output}")

        if decision == "block":
            sys.exit(2)
        if decision == "manual_approval":
            sys.exit(3)
        sys.exit(0)
    except Exception as exc:
        status = "service_unavailable"
        audit = {
            **event_base,
            "status": status,
            "error": str(exc),
            "fallback_decision": "proceed" if args.fail_open else "block",
        }
        write_audit(args.audit_output, audit)
        print(f"Gate service failure: {exc}")
        print(f"Audit written: {args.audit_output}")
        if args.fail_open:
            print("Fail-open enabled: continuing deployment.")
            sys.exit(0)
        print("Fail-open disabled: blocking deployment.")
        sys.exit(2)


if __name__ == "__main__":
    main()
