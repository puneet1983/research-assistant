"""Central YAML configuration loader with safe defaults and env overrides."""
from __future__ import annotations
import os
from functools import lru_cache
from pathlib import Path
import yaml

CONFIG_PATH = Path(os.getenv("APP_CONFIG_PATH", Path(__file__).resolve().parent.parent / "config.yaml"))

@lru_cache(maxsize=1)
def get_config() -> dict:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Configuration file not found: {CONFIG_PATH}")
    with CONFIG_PATH.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream) or {}
    if not isinstance(data, dict):
        raise ValueError("config.yaml must contain a YAML mapping at its root")
    return data

def config_value(section: str, key: str, default=None):
    return get_config().get(section, {}).get(key, default)
