"""Save/load model artifacts for training and inference."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from .train import TrainingArtifacts


def save_artifacts(
    artifacts: TrainingArtifacts,
    model_path: str | Path,
    metadata_path: str | Path,
    feature_importance_path: str | Path | None = None,
) -> None:
    """Persist model and metadata files."""
    model_path = Path(model_path)
    metadata_path = Path(metadata_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(artifacts.model, model_path)
    metadata_path.write_text(json.dumps(artifacts.metrics, indent=2), encoding="utf-8")

    if feature_importance_path is not None:
        feature_path = Path(feature_importance_path)
        feature_path.parent.mkdir(parents=True, exist_ok=True)
        artifacts.feature_importance.to_csv(feature_path, header=["importance"])


def load_model(model_path: str | Path):
    """Load saved sklearn model."""
    model_file = Path(model_path)
    if not model_file.exists():
        raise FileNotFoundError(f"Model file not found: {model_file}")
    return joblib.load(model_file)


def load_metadata(metadata_path: str | Path) -> dict:
    """Load saved metadata JSON."""
    metadata_file = Path(metadata_path)
    if not metadata_file.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_file}")
    return json.loads(metadata_file.read_text(encoding="utf-8"))


def load_feature_importance(path: str | Path) -> pd.DataFrame:
    """Load feature importance CSV for reporting."""
    fi_path = Path(path)
    if not fi_path.exists():
        raise FileNotFoundError(f"Feature importance file not found: {fi_path}")
    return pd.read_csv(fi_path, index_col=0)
