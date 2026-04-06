"""Tests for model registry helpers."""

from __future__ import annotations

import json
from pathlib import Path

from ai_incident_prevention.registry import (
    current_version,
    register_version,
    rollback_to_previous,
    set_current,
)


def test_registry_promote_and_rollback(tmp_path):
    registry_dir = tmp_path / "registry"
    models_dir = tmp_path / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    v1_model = models_dir / "v1.joblib"
    v1_meta = models_dir / "v1.metrics.json"
    v1_feat = models_dir / "v1.features.csv"
    v2_model = models_dir / "v2.joblib"
    v2_meta = models_dir / "v2.metrics.json"
    v2_feat = models_dir / "v2.features.csv"

    for file_path in [v1_model, v1_meta, v1_feat, v2_model, v2_meta, v2_feat]:
        file_path.write_text("x", encoding="utf-8")

    register_version(registry_dir, "v1", str(v1_model), str(v1_meta), str(v1_feat))
    register_version(registry_dir, "v2", str(v2_model), str(v2_meta), str(v2_feat))
    set_current(registry_dir, "v2")
    assert current_version(registry_dir)["version"] == "v2"

    rolled = rollback_to_previous(registry_dir)
    assert rolled["version"] == "v1"

    current = json.loads((Path(registry_dir) / "current.json").read_text(encoding="utf-8"))
    assert current["version"] == "v1"
