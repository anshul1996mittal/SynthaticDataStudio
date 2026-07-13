"""Stage 1 - Scene Setup: Environment / Camera / Hero Objects (Section 6)."""

import omni.ui as ui

from ..core import scene_utils

PRESETS = ["Empty (ground + light)", "Simple Room", "Warehouse", "Custom USD..."]

_SECTION_TITLE_STYLE = {"font_size": 15, "color": 0xFFDDDDDD}
_LABEL_STYLE = {"color": 0xFFAAAAAA}
_INFO_STYLE = {"color": 0xFFFFAA33}  # omni.ui packs 0xAABBGGRR


def _section(title: str):
    ui.Label(title, style=_SECTION_TITLE_STYLE, height=20)
    ui.Line(height=1, style={"color": 0xFF3A3A3A})


def build_ui(state, rebuild_fn):
    if not hasattr(state, "_ui_preset_index"):
        state._ui_preset_index = 0
    if not hasattr(state, "_ui_custom_usd_path"):
        state._ui_custom_usd_path = ""

    _build_environment_section(state, rebuild_fn)
    ui.Spacer(height=6)
    _build_camera_section(state, rebuild_fn)
    ui.Spacer(height=6)
    _build_hero_objects_section(state, rebuild_fn)


# ----------------------------------------------------------------------
# Environment
# ----------------------------------------------------------------------
def _build_environment_section(state, rebuild_fn):
    _section("Environment")

    with ui.HStack(spacing=4, height=24):
        ui.Label("Preset", width=60, style=_LABEL_STYLE)
        combo = ui.ComboBox(state._ui_preset_index, *PRESETS, width=ui.Fraction(1))

        def on_preset_changed(model, item):
            state._ui_preset_index = model.get_item_value_model().get_value_as_int()
            rebuild_fn()

        combo.model.add_item_changed_fn(on_preset_changed)

        def on_load_clicked():
            preset_name = PRESETS[state._ui_preset_index]
            if preset_name == "Custom USD...":
                _open_custom_usd_picker(state, rebuild_fn)
                return
            scene_utils.load_environment_preset(state, preset_name)

        ui.Button("Load", width=60, clicked_fn=on_load_clicked)

    if PRESETS[state._ui_preset_index] == "Custom USD..." and state._ui_custom_usd_path:
        ui.Label(f"Selected: {state._ui_custom_usd_path}", style=_LABEL_STYLE, word_wrap=True)

    with ui.HStack(spacing=4, height=24):
        ui.Button(
            "Add Ground Plane",
            clicked_fn=lambda: scene_utils.add_ground_plane(state),
        )
        ui.Button(
            "Add Dome Light",
            clicked_fn=lambda: scene_utils.add_dome_light(state),
        )

    ui.Button(
        "Import USD Reference...",
        height=24,
        clicked_fn=lambda: _open_import_reference_picker(state),
    )


def _open_custom_usd_picker(state, rebuild_fn):
    try:
        from omni.kit.window.filepicker import FilePickerDialog
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR: file picker unavailable: {exc}")
        return

    def on_selected(filename, dirname):
        usd_path = (dirname.rstrip("/\\") + "/" + filename) if dirname else filename
        state._ui_custom_usd_path = usd_path
        dialog.hide()
        scene_utils.load_environment_preset(state, "Custom USD...", custom_usd_path=usd_path)
        rebuild_fn()

    dialog = FilePickerDialog(
        "Select Custom USD",
        apply_button_label="Select",
        click_apply_handler=lambda filename, dirname: on_selected(filename, dirname),
    )
    dialog.show()


def _open_import_reference_picker(state):
    try:
        from omni.kit.window.filepicker import FilePickerDialog
    except Exception as exc:
        state.log(f"[SceneSetup] ERROR: file picker unavailable: {exc}")
        return

    def on_selected(filename, dirname):
        asset_path = (dirname.rstrip("/\\") + "/" + filename) if dirname else filename
        dialog.hide()
        scene_utils.import_usd_reference(state, asset_path)

    dialog = FilePickerDialog(
        "Import USD Reference",
        apply_button_label="Import",
        click_apply_handler=lambda filename, dirname: on_selected(filename, dirname),
    )
    dialog.show()


# ----------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------
def _build_camera_section(state, rebuild_fn):
    _section("Camera")

    with ui.HStack(spacing=4, height=24):
        width, height = state.generation.resolution

        def on_add_camera():
            w, h = state.generation.resolution
            scene_utils.add_camera(state, width=w, height=h)

        ui.Button("Add Camera", width=100, clicked_fn=on_add_camera)

        ui.Label("Resolution", width=60, style=_LABEL_STYLE)
        w_field = ui.IntField(width=55)
        w_field.model.set_value(width)
        ui.Label("x", width=10, style=_LABEL_STYLE)
        h_field = ui.IntField(width=55)
        h_field.model.set_value(height)

        def on_res_changed(_model):
            state.generation.resolution = (
                w_field.model.get_value_as_int(),
                h_field.model.get_value_as_int(),
            )

        w_field.model.add_end_edit_fn(on_res_changed)
        h_field.model.add_end_edit_fn(on_res_changed)

    if state.camera_path:
        ui.Label(f"Camera: {state.camera_path}", style=_LABEL_STYLE)
    else:
        ui.Label("No camera in scene yet.", style=_INFO_STYLE)


# ----------------------------------------------------------------------
# Hero objects
# ----------------------------------------------------------------------
def _build_hero_objects_section(state, rebuild_fn):
    _section("Hero Objects")

    ui.Button(
        "Mark Selection as Hero Object",
        height=24,
        clicked_fn=lambda: scene_utils.mark_selection_as_hero_objects(state),
    )

    if not state.hero_objects:
        ui.Label("No hero objects marked yet.", style=_LABEL_STYLE)
        return

    for prim_path in list(state.hero_objects):
        with ui.HStack(height=22, spacing=4):
            ui.Label(prim_path, style=_LABEL_STYLE)
            ui.Spacer()
            ui.Button(
                "x",
                width=22,
                clicked_fn=lambda p=prim_path: scene_utils.remove_hero_object(state, p),
            )
