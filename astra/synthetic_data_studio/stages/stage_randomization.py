"""Stage 2 - Randomization: pure config, read live at generation time
(Section 7). Nothing here touches the stage directly.
"""

import omni.ui as ui

_SECTION_TITLE_STYLE = {"font_size": 15, "color": 0xFFDDDDDD}
_LABEL_STYLE = {"color": 0xFFAAAAAA}


def build_ui(state, rebuild_fn):
    cfg = state.randomization

    _build_object_jitter(state, cfg, rebuild_fn)
    ui.Spacer(height=6)
    _build_camera_jitter(state, cfg, rebuild_fn)
    ui.Spacer(height=6)
    _build_light_range(state, cfg, rebuild_fn)


def _build_object_jitter(state, cfg, rebuild_fn):
    def on_toggle(model):
        cfg.object_enabled = model.get_value_as_bool()
        rebuild_fn()

    checkbox = ui.CheckBox(width=20, height=20)
    with ui.HStack(height=20, spacing=4):
        checkbox.model.set_value(cfg.object_enabled)
        checkbox.model.add_value_changed_fn(on_toggle)
        ui.Label("Hero object position / rotation jitter", style=_LABEL_STYLE)

    with ui.VStack(spacing=4, enabled=cfg.object_enabled):
        with ui.HStack(height=20, spacing=4):
            ui.Spacer(width=24)
            ui.Label("Position range (m)", width=140, style=_LABEL_STYLE)
            pos_slider = ui.FloatSlider(min=0.0, max=5.0, width=ui.Fraction(1))
            pos_slider.model.set_value(cfg.object_pos_range)

            def on_pos_changed(model):
                cfg.object_pos_range = model.get_value_as_float()

            pos_slider.model.add_value_changed_fn(on_pos_changed)

        with ui.HStack(height=20, spacing=4):
            ui.Spacer(width=24)
            rot_checkbox = ui.CheckBox(width=20, height=20)
            rot_checkbox.model.set_value(cfg.object_rot_enabled)

            def on_rot_toggle(model):
                cfg.object_rot_enabled = model.get_value_as_bool()
                rebuild_fn()

            rot_checkbox.model.add_value_changed_fn(on_rot_toggle)
            ui.Label("Rotation jitter", style=_LABEL_STYLE)

        with ui.HStack(height=20, spacing=4, enabled=cfg.object_rot_enabled):
            ui.Spacer(width=24)
            ui.Label("Rotation range (deg)", width=140, style=_LABEL_STYLE)
            rot_slider = ui.FloatSlider(min=0.0, max=180.0, width=ui.Fraction(1))
            rot_slider.model.set_value(cfg.object_rot_range)

            def on_rot_range_changed(model):
                cfg.object_rot_range = model.get_value_as_float()

            rot_slider.model.add_value_changed_fn(on_rot_range_changed)


def _build_camera_jitter(state, cfg, rebuild_fn):
    def on_toggle(model):
        cfg.camera_enabled = model.get_value_as_bool()
        rebuild_fn()

    with ui.HStack(height=20, spacing=4):
        checkbox = ui.CheckBox(width=20, height=20)
        checkbox.model.set_value(cfg.camera_enabled)
        checkbox.model.add_value_changed_fn(on_toggle)
        ui.Label("Camera jitter", style=_LABEL_STYLE)

    with ui.HStack(height=20, spacing=4, enabled=cfg.camera_enabled):
        ui.Spacer(width=24)
        ui.Label("Position range (m)", width=140, style=_LABEL_STYLE)
        cam_slider = ui.FloatSlider(min=0.0, max=5.0, width=ui.Fraction(1))
        cam_slider.model.set_value(cfg.camera_pos_range)

        def on_cam_changed(model):
            cfg.camera_pos_range = model.get_value_as_float()

        cam_slider.model.add_value_changed_fn(on_cam_changed)


def _build_light_range(state, cfg, rebuild_fn):
    def on_toggle(model):
        cfg.light_enabled = model.get_value_as_bool()
        rebuild_fn()

    with ui.HStack(height=20, spacing=4):
        checkbox = ui.CheckBox(width=20, height=20)
        checkbox.model.set_value(cfg.light_enabled)
        checkbox.model.add_value_changed_fn(on_toggle)
        ui.Label("Light intensity range", style=_LABEL_STYLE)

    with ui.HStack(height=20, spacing=4, enabled=cfg.light_enabled):
        ui.Spacer(width=24)
        ui.Label("Min", width=30, style=_LABEL_STYLE)
        min_field = ui.FloatField(width=70)
        min_field.model.set_value(cfg.light_intensity_min)

        def on_min_changed(_model):
            cfg.light_intensity_min = min_field.model.get_value_as_float()

        min_field.model.add_end_edit_fn(on_min_changed)

        ui.Label("Max", width=30, style=_LABEL_STYLE)
        max_field = ui.FloatField(width=70)
        max_field.model.set_value(cfg.light_intensity_max)

        def on_max_changed(_model):
            cfg.light_intensity_max = max_field.model.get_value_as_float()

        max_field.model.add_end_edit_fn(on_max_changed)
