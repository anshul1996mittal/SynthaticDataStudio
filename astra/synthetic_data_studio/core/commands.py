"""Small, version-independent omni.kit.commands.Command implementations.

Isaac Sim / Kit ship built-in commands for most prim-creation tasks, but
their exact names/signatures drift across releases, and there is no
standard command at all for writing USD custom data (used here to tag hero
objects). To keep every stage-mutating action funneled through
omni.kit.commands.execute() (Section 2 of the brief) -- and therefore onto
Isaac Sim's native undo stack -- without depending on Kit-version-specific
command names, this module defines a small set of our own commands and
registers them once at import time.
"""

import omni.kit.commands
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux

HERO_OBJECT_KEY = "sds_hero_object"


def _get_stage():
    return omni.usd.get_context().get_stage()


class CreateGroundPlaneCommand(omni.kit.commands.Command):
    """Idempotent: no-ops if a prim already exists at prim_path."""

    def __init__(self, prim_path: str = "/World/GroundPlane", size: float = 100.0):
        self._prim_path = prim_path
        self._size = size
        self._created = False

    def do(self):
        stage = _get_stage()
        if not stage:
            return None
        if stage.GetPrimAtPath(self._prim_path):
            self._created = False
            return stage.GetPrimAtPath(self._prim_path)
        mesh = UsdGeom.Mesh.Define(stage, Sdf.Path(self._prim_path))
        half = self._size / 2.0
        mesh.CreatePointsAttr(
            [
                Gf.Vec3f(-half, -half, 0),
                Gf.Vec3f(half, -half, 0),
                Gf.Vec3f(half, half, 0),
                Gf.Vec3f(-half, half, 0),
            ]
        )
        mesh.CreateFaceVertexCountsAttr([4])
        mesh.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
        mesh.CreateExtentAttr([(-half, -half, 0), (half, half, 0)])
        mesh.CreateNormalsAttr([Gf.Vec3f(0, 0, 1)] * 4)
        self._created = True
        return mesh.GetPrim()

    def undo(self):
        if self._created:
            stage = _get_stage()
            if stage and stage.GetPrimAtPath(self._prim_path):
                stage.RemovePrim(Sdf.Path(self._prim_path))


class CreateDomeLightCommand(omni.kit.commands.Command):
    def __init__(self, prim_path: str = "/World/DomeLight", intensity: float = 1000.0):
        self._prim_path = prim_path
        self._intensity = intensity
        self._created = False

    def do(self):
        stage = _get_stage()
        if not stage:
            return None
        if stage.GetPrimAtPath(self._prim_path):
            self._created = False
            return stage.GetPrimAtPath(self._prim_path)
        light = UsdLux.DomeLight.Define(stage, Sdf.Path(self._prim_path))
        light.CreateIntensityAttr(self._intensity)
        self._created = True
        return light.GetPrim()

    def undo(self):
        if self._created:
            stage = _get_stage()
            if stage and stage.GetPrimAtPath(self._prim_path):
                stage.RemovePrim(Sdf.Path(self._prim_path))


class CreateCameraCommand(omni.kit.commands.Command):
    def __init__(self, prim_path: str = "/World/Camera", position=(0.0, -5.0, 2.0)):
        self._prim_path = prim_path
        self._position = position
        self._created = False

    def do(self):
        stage = _get_stage()
        if not stage:
            return None
        if stage.GetPrimAtPath(self._prim_path):
            self._created = False
            return stage.GetPrimAtPath(self._prim_path)
        camera = UsdGeom.Camera.Define(stage, Sdf.Path(self._prim_path))
        xform = UsdGeom.Xformable(camera.GetPrim())
        xform.AddTranslateOp().Set(Gf.Vec3d(*self._position))
        self._created = True
        return camera.GetPrim()

    def undo(self):
        if self._created:
            stage = _get_stage()
            if stage and stage.GetPrimAtPath(self._prim_path):
                stage.RemovePrim(Sdf.Path(self._prim_path))


class AddReferenceCommand(omni.kit.commands.Command):
    def __init__(self, prim_path: str, asset_path: str):
        self._prim_path = prim_path
        self._asset_path = asset_path
        self._created = False

    def do(self):
        stage = _get_stage()
        if not stage:
            return None
        prim = stage.GetPrimAtPath(self._prim_path)
        if not prim:
            prim = stage.DefinePrim(self._prim_path, "Xform")
            self._created = True
        prim.GetReferences().AddReference(self._asset_path)
        return prim

    def undo(self):
        stage = _get_stage()
        if not stage:
            return
        prim = stage.GetPrimAtPath(self._prim_path)
        if prim:
            prim.GetReferences().ClearReferences()
            if self._created:
                stage.RemovePrim(Sdf.Path(self._prim_path))


class SetHeroObjectFlagCommand(omni.kit.commands.Command):
    """Sets/clears the sds_hero_object custom-data flag on a prim."""

    def __init__(self, prim_path: str, value: bool):
        self._prim_path = prim_path
        self._value = value
        self._previous = None
        self._had_previous = False

    def do(self):
        stage = _get_stage()
        if not stage:
            return
        prim = stage.GetPrimAtPath(self._prim_path)
        if not prim:
            return
        custom_data = prim.GetCustomData()
        self._had_previous = HERO_OBJECT_KEY in custom_data
        self._previous = custom_data.get(HERO_OBJECT_KEY)
        prim.SetCustomDataByKey(HERO_OBJECT_KEY, self._value)

    def undo(self):
        stage = _get_stage()
        if not stage:
            return
        prim = stage.GetPrimAtPath(self._prim_path)
        if not prim:
            return
        if self._had_previous:
            prim.SetCustomDataByKey(HERO_OBJECT_KEY, self._previous)
        else:
            prim.ClearCustomDataByKey(HERO_OBJECT_KEY)


_REGISTERED = False


def register_all():
    global _REGISTERED
    if _REGISTERED:
        return
    omni.kit.commands.register(CreateGroundPlaneCommand)
    omni.kit.commands.register(CreateDomeLightCommand)
    omni.kit.commands.register(CreateCameraCommand)
    omni.kit.commands.register(AddReferenceCommand)
    omni.kit.commands.register(SetHeroObjectFlagCommand)
    _REGISTERED = True


def deregister_all():
    global _REGISTERED
    if not _REGISTERED:
        return
    for cls in (
        CreateGroundPlaneCommand,
        CreateDomeLightCommand,
        CreateCameraCommand,
        AddReferenceCommand,
        SetHeroObjectFlagCommand,
    ):
        try:
            omni.kit.commands.unregister(cls)
        except Exception:
            pass
    _REGISTERED = False
