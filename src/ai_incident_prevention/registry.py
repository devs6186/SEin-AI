"""Model registry helpers for promotion and rollback."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class ModelVersion:
    """A model version reference in the filesystem registry."""

    version: str
    model_path: str
    metadata_path: str
    feature_importance_path: str
    created_at: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def register_version(
    registry_dir: str | Path,
    version: str,
    model_path: str,
    metadata_path: str,
    feature_importance_path: str,
) -> Path:
    """Create or update registry entry for a model version."""
    base = Path(registry_dir)
    versions_dir = base / "versions"
    versions_dir.mkdir(parents=True, exist_ok=True)
    entry_path = versions_dir / f"{version}.json"
    payload = ModelVersion(
        version=version,
        model_path=model_path,
        metadata_path=metadata_path,
        feature_importance_path=feature_importance_path,
        created_at=_utc_now_iso(),
    )
    entry_path.write_text(json.dumps(payload.__dict__, indent=2), encoding="utf-8")
    return entry_path


def list_versions(registry_dir: str | Path) -> list[dict]:
    """List known versions sorted by filename descending."""
    versions_dir = Path(registry_dir) / "versions"
    if not versions_dir.exists():
        return []
    versions: list[dict] = []
    for item in sorted(versions_dir.glob("*.json"), reverse=True):
        versions.append(json.loads(item.read_text(encoding="utf-8")))
    return versions


def set_current(registry_dir: str | Path, version: str) -> Path:
    """Point current version to one of the registered versions."""
    base = Path(registry_dir)
    versions_dir = base / "versions"
    version_file = versions_dir / f"{version}.json"
    if not version_file.exists():
        raise FileNotFoundError(f"Version entry not found: {version_file}")

    current_file = base / "current.json"
    current_payload = json.loads(version_file.read_text(encoding="utf-8"))
    current_payload["promoted_at"] = _utc_now_iso()
    current_file.write_text(json.dumps(current_payload, indent=2), encoding="utf-8")
    return current_file


def current_version(registry_dir: str | Path) -> dict:
    """Return active model pointer."""
    current_file = Path(registry_dir) / "current.json"
    if not current_file.exists():
        raise FileNotFoundError(f"Current version file not found: {current_file}")
    return json.loads(current_file.read_text(encoding="utf-8"))


def rollback_to_previous(registry_dir: str | Path) -> dict:
    """Rollback current pointer to previous available version."""
    versions = list_versions(registry_dir)
    if len(versions) < 2:
        raise ValueError("Rollback requires at least two registered versions.")
    previous = versions[1]
    set_current(registry_dir, previous["version"])
    return current_version(registry_dir)
