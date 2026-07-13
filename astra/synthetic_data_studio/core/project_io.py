"""Reads/writes the <scene_name>.sds.json sidecar next to a saved USD stage.

The sidecar holds only randomization + generation config. Hero-object tags
and semantic labels already live in the USD itself (custom data / Semantics
schema) and must not be duplicated here.
"""

import json
import os

from ..state import GenerationConfig, RandomizationConfig

SIDECAR_SUFFIX = ".sds.json"


def sidecar_path_for(usd_path: str) -> str:
    base, _ext = os.path.splitext(usd_path)
    return base + SIDECAR_SUFFIX


def save_sidecar(state, usd_path: str) -> bool:
    try:
        path = sidecar_path_for(usd_path)
        payload = {
            "version": 1,
            "randomization": state.randomization.to_dict(),
            "generation": state.generation.to_dict(),
            "classes": state.classes,
            "label_assignments": state.label_assignments,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        state.log(f"[Project] Saved sidecar to {path}.")
        return True
    except Exception as exc:
        state.log(f"[Project] ERROR saving sidecar for '{usd_path}': {exc}")
        return False


def load_sidecar(state, usd_path: str) -> bool:
    path = sidecar_path_for(usd_path)
    if not os.path.exists(path):
        state.log(f"[Project] No sidecar found at {path}; using defaults.")
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        state.randomization = RandomizationConfig.from_dict(payload.get("randomization"))
        state.generation = GenerationConfig.from_dict(payload.get("generation"))
        state.classes = payload.get("classes", {}) or {}
        state.label_assignments = payload.get("label_assignments", {}) or {}
        state.log(f"[Project] Loaded sidecar from {path}.")
        state.notify()
        return True
    except Exception as exc:
        state.log(f"[Project] ERROR loading sidecar from '{path}': {exc}")
        return False
