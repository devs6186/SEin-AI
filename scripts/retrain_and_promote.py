"""Retrain model and promote only when quality gates pass."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ai_incident_prevention.model_io import load_metadata
from ai_incident_prevention.registry import current_version, set_current


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Retrain and promote model with quality gates.")
    parser.add_argument("--train-data", default="", help="Optional training CSV path.")
    parser.add_argument("--registry-dir", default="registry", help="Registry directory.")
    parser.add_argument(
        "--min-auc-improvement",
        type=float,
        default=0.0,
        help="Minimum AUC improvement over current model required for promotion.",
    )
    parser.add_argument(
        "--min-auc-absolute",
        type=float,
        default=0.60,
        help="Absolute minimum AUC required for promotion.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Training random seed.")
    return parser.parse_args()


def run_training(args: argparse.Namespace, version: str) -> None:
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "train_model.py"),
        "--model-version",
        version,
        "--registry-dir",
        args.registry_dir,
        "--seed",
        str(args.seed),
    ]
    if args.train_data:
        cmd.extend(["--train-data", args.train_data])
    subprocess.check_call(cmd)


def main() -> None:
    args = parse_args()
    candidate_version = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "from datetime import datetime,timezone;"
            "print(datetime.now(timezone.utc).strftime('candidate-%Y%m%dT%H%M%SZ'))",
        ],
        text=True,
    ).strip()
    run_training(args, candidate_version)

    candidate_meta = load_metadata("models/model_metrics.json")
    candidate_auc = float(candidate_meta["roc_auc"])

    try:
        active = current_version(args.registry_dir)
        active_meta = load_metadata(active["metadata_path"])
        active_auc = float(active_meta["roc_auc"])
        auc_delta = candidate_auc - active_auc
    except FileNotFoundError:
        active = None
        active_auc = -1.0
        auc_delta = candidate_auc

    promote = candidate_auc >= args.min_auc_absolute and auc_delta >= args.min_auc_improvement

    result = {
        "candidate_version": candidate_version,
        "candidate_auc": candidate_auc,
        "active_version": None if active is None else active["version"],
        "active_auc": active_auc,
        "auc_delta": auc_delta,
        "promoted": promote,
    }
    Path("registry").mkdir(parents=True, exist_ok=True)
    Path("registry/promotion_report.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )

    if promote:
        set_current(args.registry_dir, candidate_version)
        print(f"PROMOTED {candidate_version}")
    else:
        print(f"NOT_PROMOTED {candidate_version}")
        print(
            f"Quality gates unmet. candidate_auc={candidate_auc:.3f}, active_auc={active_auc:.3f}, delta={auc_delta:.3f}"
        )


if __name__ == "__main__":
    main()
