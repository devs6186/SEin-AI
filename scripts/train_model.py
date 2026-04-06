"""Train incident prevention model and save deployment artifacts."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ai_incident_prevention.data import generate_synthetic_training_data, load_dataset
from ai_incident_prevention.model_io import save_artifacts
from ai_incident_prevention.registry import current_version, register_version, set_current
from ai_incident_prevention.train import train_incident_model


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train AI Incident Prevention model from CSV or synthetic data."
    )
    parser.add_argument(
        "--train-data",
        type=str,
        default="",
        help="Path to training CSV. If omitted, synthetic data is generated.",
    )
    parser.add_argument("--rows", type=int, default=4000, help="Synthetic row count.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--model-path", type=str, default="models/incident_model.joblib", help="Model output path."
    )
    parser.add_argument(
        "--metadata-path",
        type=str,
        default="models/model_metrics.json",
        help="Metadata JSON output path.",
    )
    parser.add_argument(
        "--feature-importance-path",
        type=str,
        default="models/feature_importance.csv",
        help="Feature importance output path.",
    )
    parser.add_argument(
        "--model-version",
        type=str,
        default="",
        help="Model version label. Defaults to UTC timestamp.",
    )
    parser.add_argument(
        "--registry-dir",
        type=str,
        default="registry",
        help="Model registry base directory.",
    )
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Promote trained version as active current model.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model_version = args.model_version or datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )
    if args.train_data:
        dataset = load_dataset(args.train_data, require_target=True)
        print(f"Loaded training data: {args.train_data} ({len(dataset)} rows)")
    else:
        dataset = generate_synthetic_training_data(n_rows=args.rows, random_seed=args.seed)
        print(f"Generated synthetic training data ({len(dataset)} rows)")

    artifacts = train_incident_model(dataset, random_seed=args.seed)
    artifacts.metrics["model_version"] = model_version
    save_artifacts(
        artifacts,
        model_path=args.model_path,
        metadata_path=args.metadata_path,
        feature_importance_path=args.feature_importance_path,
    )

    registry_models = Path(args.registry_dir) / "models"
    registry_models.mkdir(parents=True, exist_ok=True)
    version_model_path = registry_models / f"{model_version}.joblib"
    version_metadata_path = registry_models / f"{model_version}.metrics.json"
    version_importance_path = registry_models / f"{model_version}.features.csv"
    shutil.copy2(args.model_path, version_model_path)
    shutil.copy2(args.metadata_path, version_metadata_path)
    shutil.copy2(args.feature_importance_path, version_importance_path)
    register_version(
        registry_dir=args.registry_dir,
        version=model_version,
        model_path=str(version_model_path),
        metadata_path=str(version_metadata_path),
        feature_importance_path=str(version_importance_path),
    )

    if args.promote:
        set_current(args.registry_dir, model_version)
    else:
        try:
            current_version(args.registry_dir)
        except FileNotFoundError:
            set_current(args.registry_dir, model_version)

    print("Training complete.")
    print(f"Model version: {model_version}")
    print(f"ROC AUC: {artifacts.metrics['roc_auc']:.3f}")
    print(f"Threshold: {artifacts.threshold:.3f}")
    print(f"Saved model: {args.model_path}")
    print(f"Saved metadata: {args.metadata_path}")
    print(f"Saved feature importance: {args.feature_importance_path}")
    print(f"Registered version under: {args.registry_dir}")


if __name__ == "__main__":
    main()
