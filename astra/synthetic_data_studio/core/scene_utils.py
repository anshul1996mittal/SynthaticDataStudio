"""Environment presets, ground/light/camera creation, hero-object tagging,
and stage save/load. Every stage-mutating call goes through
omni.kit.commands.execute(...) (see core/commands.py) so it lands on Isaac
Sim's native undo stack.
"""

import os

import omni.kit.commands
import omni.usd

from .commands import HERO_OBJECT_KEY, register_all

register_all()

GROUND_PLANE_PATH = "/World/GroundPlane"
DOME_LIGHT_PATH = "/World/DomeLight"
CAMERA_PATH = "/World/Camera"

# Relative to the Isaac Sim asset root (resolved at call time, never hardcoded).
ENVIRONMENT_ASSET_PATHS = {
    "Simple Room": "/Isaac/Environments/Simple_Room/simple_room.usd",
    "Warehouse": "/Isaac/Environments/Simple_Warehouse/warehouse.usd",
}


def _get_stage():
    return omni.usd.get_context().get_stage()


def _get_isaac_asset_root() -> str | None:
    try:
        from isaacsim.storage.native import get_assets_root_path

        return get_assets_root_path()
    except Exception:
        pass
    try:
        # Older Isaac Sim releases exposed this under isaac.core.
        from omni.isaac.core.utils.nucleus import get_assets_root_path

        return get_assets_root_path()
    except Exception:
        return None


def add_ground_plane(state) -> bool:
    """Idempotent: safe to call repeatedly."""
    try:
        stage = _get_stage()
        if not stage:
            state.log("[SceneSetup] No open stage; cannot add ground plane.")
            return False
        already_present = bool(stage.GetPrimAtPath(GROUND_PLANE_PATH))
        omni.kit.commands.execute("CreateGroundPlaneCommand", prim_path=GROUND_PLANE_PATH)
        if already_present:
            state.log("[SceneSetup] Ground plane already exists, skipped.")
        else:
            state.log(f"[SceneSetup] Added ground plane at {GROUND_PLANE_PATH}.")
        return True
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR adding ground plane: {exc}")
        return False


def add_dome_light(state) -> bool:
    """Idempotent: safe to call repeatedly."""
    try:
        stage = _get_stage()
        if not stage:
            state.log("[SceneSetup] No open stage; cannot add dome light.")
            return False
        already_present = bool(stage.GetPrimAtPath(DOME_LIGHT_PATH))
        omni.kit.commands.execute("CreateDomeLightCommand", prim_path=DOME_LIGHT_PATH)
        if already_present:
            state.log("[SceneSetup] Dome light already exists, skipped.")
        else:
            state.log(f"[SceneSetup] Added dome light at {DOME_LIGHT_PATH}.")
        return True
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR adding dome light: {exc}")
        return False


def load_environment_preset(state, preset_name: str, custom_usd_path: str | None = None) -> bool:
    """Loads one of the Environment presets described in Section 6."""
    try:
        if preset_name == "Empty (ground + light)":
            ok_ground = add_ground_plane(state)
            ok_light = add_dome_light(state)
            return ok_ground and ok_light

        if preset_name == "Custom USD...":
            if not custom_usd_path:
                state.log("[SceneSetup] No file selected for Custom USD preset.")
                return False
            return import_usd_reference(state, custom_usd_path)

        if preset_name in ENVIRONMENT_ASSET_PATHS:
            asset_root = _get_isaac_asset_root()
            if not asset_root:
                state.log(
                    f"[SceneSetup] ERROR: could not resolve Isaac Sim asset root for preset '{preset_name}'."
                )
                return False
            full_path = asset_root.rstrip("/") + ENVIRONMENT_ASSET_PATHS[preset_name]
            return import_usd_reference(state, full_path, prim_path="/World/Environment")

        state.log(f"[SceneSetup] Unknown environment preset '{preset_name}'.")
        return False
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR loading preset '{preset_name}': {exc}")
        return False


def import_usd_reference(state, asset_path: str, prim_path: str | None = None) -> bool:
    try:
        stage = _get_stage()
        if not stage:
            state.log("[SceneSetup] No open stage; cannot import reference.")
            return False
        if not prim_path:
            base_name = os.path.splitext(os.path.basename(asset_path))[0] or "Reference"
            safe_name = "".join(c if (c.isalnum() or c == "_") else "_" for c in base_name)
            prim_path = f"/World/{safe_name}"
            suffix = 1
            while stage.GetPrimAtPath(prim_path):
                suffix += 1
                prim_path = f"/World/{safe_name}_{suffix}"
        omni.kit.commands.execute("AddReferenceCommand", prim_path=prim_path, asset_path=asset_path)
        state.log(f"[SceneSetup] Imported reference '{asset_path}' at {prim_path}.")
        return True
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR importing reference '{asset_path}': {exc}")
        return False


def add_camera(state, width: int = 640, height: int = 480) -> bool:
    """Single-camera only: re-clicking with an existing camera logs instead
    of creating a second one (Section 6)."""
    try:
        stage = _get_stage()
        if not stage:
            state.log("[SceneSetup] No open stage; cannot add camera.")
            return False
        if state.camera_path and stage.GetPrimAtPath(state.camera_path):
            state.log(
                f"[SceneSetup] A camera already exists at {state.camera_path}. "
                "Phase 1 supports a single camera only."
            )
            return False
        omni.kit.commands.execute("CreateCameraCommand", prim_path=CAMERA_PATH)
        state.camera_path = CAMERA_PATH
        state.generation.resolution = (width, height)
        state.log(f"[SceneSetup] Added camera at {CAMERA_PATH} ({width}x{height}).")
        state.notify()
        return True
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR adding camera: {exc}")
        return False


def mark_selection_as_hero_objects(state) -> int:
    """Reads the current viewport/stage selection, adds each selected prim
    to state.hero_objects, and tags it with the sds_hero_object custom-data
    flag via an undoable command. Returns the number of newly-added prims."""
    try:
        context = omni.usd.get_context()
        selection = context.get_selection()
        selected_paths = selection.get_selected_prim_paths()
        if not selected_paths:
            state.log("[SceneSetup] Nothing selected; select an object first.")
            return 0

        added = 0
        for path in selected_paths:
            if path in state.hero_objects:
                continue
            omni.kit.commands.execute("SetHeroObjectFlagCommand", prim_path=path, value=True)
            state.hero_objects.append(path)
            added += 1

        if added:
            state.log(f"[SceneSetup] Marked {added} object(s) as hero objects.")
            state.notify()
        else:
            state.log("[SceneSetup] Selected object(s) are already hero objects.")
        return added
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR marking selection as hero objects: {exc}")
        return 0


def remove_hero_object(state, prim_path: str):
    try:
        if prim_path in state.hero_objects:
            state.hero_objects.remove(prim_path)
        state.label_assignments.pop(prim_path, None)
        omni.kit.commands.execute("SetHeroObjectFlagCommand", prim_path=prim_path, value=False)
        state.log(f"[SceneSetup] Removed hero object {prim_path}.")
        state.notify()
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR removing hero object '{prim_path}': {exc}")


def find_hero_objects_on_stage(stage) -> list[str]:
    """Scans the stage for prims carrying the hero-object custom-data flag.
    Used by Open Project to re-derive state.hero_objects from the USD itself
    rather than from the sidecar (Section 5)."""
    found = []
    if not stage:
        return found
    for prim in stage.Traverse():
        custom_data = prim.GetCustomData()
        if custom_data.get(HERO_OBJECT_KEY):
            found.append(str(prim.GetPath()))
    return found


def find_camera_on_stage(stage) -> str | None:
    if not stage:
        return None
    from pxr import UsdGeom

    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Camera):
            return str(prim.GetPath())
    return None
