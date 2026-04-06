"""Data utilities for loading and generating DevOps telemetry datasets."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import FEATURE_COLUMNS, TARGET_COLUMN


def load_dataset(path: str | Path, require_target: bool = True) -> pd.DataFrame:
    """Load CSV dataset and validate required columns."""
    dataset_path = Path(path)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    df = pd.read_csv(dataset_path)
    required_cols = set(FEATURE_COLUMNS)
    if require_target:
        required_cols.add(TARGET_COLUMN)

    missing = required_cols.difference(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    return df


def generate_synthetic_training_data(
    n_rows: int = 4000, random_seed: int = 42
) -> pd.DataFrame:
    """Generate synthetic DevOps telemetry with incident labels."""
    rng = np.random.default_rng(random_seed)
    df = pd.DataFrame(
        {
            "cpu_usage": np.clip(rng.normal(65, 20, n_rows), 0, 100),
            "memory_usage": np.clip(rng.normal(68, 18, n_rows), 0, 100),
            "error_rate": np.clip(rng.gamma(2.0, 2.5, n_rows), 0, 50),
            "latency_p95_ms": np.clip(rng.normal(220, 120, n_rows), 50, 1500),
            "deploys_last_24h": rng.poisson(3, n_rows),
            "change_failure_rate": np.clip(rng.beta(2.0, 8.0, n_rows), 0, 1),
            "failed_logins": rng.poisson(2, n_rows),
            "ticket_volume": rng.poisson(8, n_rows),
            "hour_of_day": rng.integers(0, 24, n_rows),
            "is_weekend": rng.choice([0, 1], size=n_rows, p=[0.72, 0.28]),
        }
    )

    risk_linear = (
        0.045 * df["cpu_usage"]
        + 0.05 * df["memory_usage"]
        + 0.18 * df["error_rate"]
        + 0.0025 * df["latency_p95_ms"]
        + 0.22 * df["deploys_last_24h"]
        + 3.0 * df["change_failure_rate"]
        + 0.12 * df["failed_logins"]
        + 0.09 * df["ticket_volume"]
        + 0.15 * df["is_weekend"]
        + rng.normal(0, 1.2, n_rows)
    )
    incident_prob = 1 / (1 + np.exp(-(risk_linear - 11.5) / 2.2))
    df[TARGET_COLUMN] = rng.binomial(1, incident_prob, n_rows)
    return df
