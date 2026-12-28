"""Serverless FastAPI entrypoint for the public GEOFLUX synthetic demo.

The public deployment intentionally serves only the clearly labelled synthetic
plumbing fixture from ``data/demo``. It never publishes the local research
dataset or the locked holdout, and it does not call external providers.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_SRC = ROOT / "packages" / "engine" / "src"
for path in (str(ROOT), str(ENGINE_SRC)):
    if path not in sys.path:
        sys.path.insert(0, path)

DEMO_DATA_DIR = ROOT / "data" / "demo"
CONFIG_PATH = ROOT / "config" / "strategy.yaml"
COSTS_PATH = ROOT / "config" / "costs.yaml"
DEFAULT_REGISTRY = Path(tempfile.gettempdir()) / "geoflux-demo.sqlite"
REGISTRY_PATH = Path(os.getenv("GEOFLUX_REGISTRY", str(DEFAULT_REGISTRY)))

os.environ.setdefault("GEOFLUX_DATA_DIR", str(DEMO_DATA_DIR))
os.environ.setdefault("GEOFLUX_CONFIG", str(CONFIG_PATH))
os.environ.setdefault("GEOFLUX_CONTEXT_FIXTURE", "1")
os.environ.setdefault("GEOFLUX_CORS_ORIGINS", "*")
os.environ["GEOFLUX_REGISTRY"] = str(REGISTRY_PATH)


def _seed_demo_registry() -> None:
    """Populate an ephemeral registry on cold starts with synthetic runs only."""
    from geoflux_research.registry import RunRegistry
    from geoflux_research.service import execute_run

    registry = RunRegistry(REGISTRY_PATH)
    if registry.history():
        return
    for split in ("development", "validation", "full"):
        execute_run(DEMO_DATA_DIR, split, CONFIG_PATH, COSTS_PATH, REGISTRY_PATH)


_seed_demo_registry()

from apps.api.geoflux_api.main import app  # noqa: E402

__all__ = ["app"]
