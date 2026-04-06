"""Rollback current model registry pointer to previous version."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ai_incident_prevention.registry import rollback_to_previous


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rollback to previous registered model.")
    parser.add_argument("--registry-dir", default="registry", help="Registry directory path.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    current = rollback_to_previous(args.registry_dir)
    report_path = Path(args.registry_dir) / "rollback_report.json"
    report_path.write_text(json.dumps(current, indent=2), encoding="utf-8")
    print(f"Rollback complete. Active version: {current['version']}")
    print(f"Report written: {report_path}")


if __name__ == "__main__":
    main()
