"""Score live signals and output prioritized alert recommendations."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ai_incident_prevention.data import load_dataset
from ai_incident_prevention.model_io import load_metadata, load_model
from ai_incident_prevention.score import score_signals


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score incoming telemetry and produce incident prevention alerts."
    )
    parser.add_argument(
        "--input-data",
        type=str,
        default="data/live_signals_sample.csv",
        help="CSV with live signals to score.",
    )
    parser.add_argument(
        "--model-path", type=str, default="models/incident_model.joblib", help="Trained model path."
    )
    parser.add_argument(
        "--metadata-path", type=str, default="models/model_metrics.json", help="Model metadata path."
    )
    parser.add_argument(
        "--output-path",
        type=str,
        default="data/live_scored_output.csv",
        help="Where to write scored predictions.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=-1.0,
        help="Override alert threshold. Uses trained threshold when not provided.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    live_data = load_dataset(args.input_data, require_target=False)
    model = load_model(args.model_path)
    metadata = load_metadata(args.metadata_path)

    threshold = metadata.get("chosen_threshold", 0.5) if args.threshold < 0 else args.threshold
    scored = score_signals(model, live_data, alert_threshold=float(threshold))
    scored.to_csv(args.output_path, index=False)

    alert_count = int(scored["should_alert"].sum())
    total_count = int(len(scored))

    print(f"Scored rows: {total_count}")
    print(f"Alert threshold: {float(threshold):.3f}")
    print(f"Alerts raised: {alert_count}/{total_count}")
    print(f"Saved scored output: {args.output_path}")
    print("\nTop 5 highest-risk rows:")
    print(
        scored[
            [
                "incident_risk_prob",
                "risk_level",
                "should_alert",
                "recommended_action",
            ]
        ]
        .head(5)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
