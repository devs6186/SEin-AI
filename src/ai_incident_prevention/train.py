"""Model training and evaluation pipeline."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from .config import FEATURE_COLUMNS, TARGET_COLUMN


@dataclass
class TrainingArtifacts:
    """In-memory training outputs needed for deployment."""

    model: RandomForestClassifier
    threshold: float
    metrics: dict
    feature_importance: pd.Series


def _choose_threshold(y_true: pd.Series, probabilities: np.ndarray) -> float:
    """Pick threshold by maximum F1 on precision-recall curve."""
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    f1_scores = (2 * precision * recall) / (precision + recall + 1e-9)
    best_idx = int(np.argmax(f1_scores))
    if best_idx == 0:
        return float(thresholds[0])
    return float(thresholds[best_idx - 1])


def train_incident_model(
    dataset: pd.DataFrame,
    test_size: float = 0.25,
    random_seed: int = 42,
) -> TrainingArtifacts:
    """Train and evaluate incident prediction model."""
    X = dataset[FEATURE_COLUMNS]
    y = dataset[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_seed, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=250,
        max_depth=10,
        min_samples_leaf=3,
        random_state=random_seed,
        class_weight="balanced",
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    probs = model.predict_proba(X_test)[:, 1]
    threshold = _choose_threshold(y_test, probs)
    preds = (probs >= threshold).astype(int)

    metrics = {
        "roc_auc": float(roc_auc_score(y_test, probs)),
        "chosen_threshold": float(threshold),
        "classification_report": classification_report(
            y_test, preds, output_dict=True, digits=3
        ),
        "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "incident_rate": float(y.mean()),
    }

    feature_importance = pd.Series(
        model.feature_importances_, index=FEATURE_COLUMNS
    ).sort_values(ascending=False)

    return TrainingArtifacts(
        model=model,
        threshold=threshold,
        metrics=metrics,
        feature_importance=feature_importance,
    )
