"""Stage 4 - Generate (Section 9)."""

import omni.ui as ui

from ..core import generator

_SECTION_TITLE_STYLE = {"font_size": 15, "color": 0xFFDDDDDD}
_LABEL_STYLE = {"color": 0xFFAAAAAA}

EXPORT_FORMATS = ["YOLO", "COCO", "SEMANTIC_MASKS"]
EXPORT_FORMAT_LABELS = {"YOLO": "YOLO", "COCO": "COCO", "SEMANTIC_MASKS": "Semantic masks"}

# Format -> (want_bbox, want_instance_seg, want_semantic_seg), Section 9.
EXPORT_FORMAT_DATATYPES = {
    "YOLO": (True, False, False),
    "COCO": (True, True, False),
    "SEMANTIC_MASKS": (False, False, True),
}

# omni.ui packs color ints as 0xAABBGGRR -- pre-swapped to render as orange accent.
_PRIMARY_BUTTON_STYLE = {
    "Button": {"background_color": 0xFF2A6AB8, "border_radius": 3},
    "Button.Label": {"color": 0xFFFFFFFF},
    "Button:hovered": {"background_color": 0xFF327ACB},
}


def _section(title: str):
    ui.Label(title, style=_SECTION_TITLE_STYLE, height=20)
    ui.Line(height=1, style={"color": 0xFF3A3A3A})


def build_ui(state, rebuild_fn):
    cfg = state.generation

    _build_data_types_section(state, cfg, rebuild_fn)
    ui.Spacer(height=6)
    _build_export_format_section(state, cfg, rebuild_fn)
    ui.Spacer(height=6)
    _build_fields_section(state, cfg, rebuild_fn)
    ui.Spacer(height=8)
    _build_generate_buttons(state, cfg, rebuild_fn)


def _build_data_types_section(state, cfg, rebuild_fn):
    _section("Data Types")

    with ui.HStack(height=24, spacing=12):
        with ui.HStack(width=0, spacing=4):
            ui.CheckBox(width=20, height=20, enabled=False).model.set_value(True)
            ui.Label("RGB", style=_LABEL_STYLE)

        with ui.HStack(width=0, spacing=4):
            bbox_cb = ui.CheckBox(width=20, height=20)
            bbox_cb.model.set_value(cfg.want_bbox)

            def on_bbox(model):
                cfg.want_bbox = model.get_value_as_bool()

            bbox_cb.model.add_value_changed_fn(on_bbox)
            ui.Label("2D Bounding Box", style=_LABEL_STYLE)

        with ui.HStack(width=0, spacing=4):
            inst_cb = ui.CheckBox(width=20, height=20)
            inst_cb.model.set_value(cfg.want_instance_seg)

            def on_inst(model):
                cfg.want_instance_seg = model.get_value_as_bool()

            inst_cb.model.add_value_changed_fn(on_inst)
            ui.Label("Instance Segmentation", style=_LABEL_STYLE)

        with ui.HStack(width=0, spacing=4):
            sem_cb = ui.CheckBox(width=20, height=20)
            sem_cb.model.set_value(cfg.want_semantic_seg)

            def on_sem(model):
                cfg.want_semantic_seg = model.get_value_as_bool()

            sem_cb.model.add_value_changed_fn(on_sem)
            ui.Label("Semantic Segmentation", style=_LABEL_STYLE)


def _build_export_format_section(state, cfg, rebuild_fn):
    _section("Export Format")

    with ui.HStack(height=24, spacing=12):
        for fmt in EXPORT_FORMATS:
            with ui.HStack(width=0, spacing=4):
                radio = ui.CheckBox(width=20, height=20)
                radio.model.set_value(cfg.export_format == fmt)

                def on_selected(model, fmt=fmt):
                    if not model.get_value_as_bool():
                        # Radio semantics: the active format can't be
                        # unchecked directly, only replaced by picking
                        # another format.
                        model.set_value(True)
                        return
                    cfg.export_format = fmt
                    bbox, inst, sem = EXPORT_FORMAT_DATATYPES[fmt]
                    cfg.want_bbox = bbox
                    cfg.want_instance_seg = inst
                    cfg.want_semantic_seg = sem
                    rebuild_fn()

                radio.model.add_value_changed_fn(on_selected)
                ui.Label(EXPORT_FORMAT_LABELS[fmt], style=_LABEL_STYLE)


def _build_fields_section(state, cfg, rebuild_fn):
    _section("Output")

    with ui.HStack(height=24, spacing=4):
        ui.Label("Image count", width=100, style=_LABEL_STYLE)
        count_field = ui.IntField(width=80)
        count_field.model.set_value(cfg.num_images)

        def on_count(_model):
            cfg.num_images = max(1, count_field.model.get_value_as_int())

        count_field.model.add_end_edit_fn(on_count)

        ui.Label("Seed", width=40, style=_LABEL_STYLE)
        seed_field = ui.IntField(width=80)
        seed_field.model.set_value(cfg.seed)

        def on_seed(_model):
            cfg.seed = seed_field.model.get_value_as_int()

        seed_field.model.add_end_edit_fn(on_seed)

    with ui.HStack(height=24, spacing=4):
        ui.Label("Output folder", width=100, style=_LABEL_STYLE)
        folder_field = ui.StringField(width=ui.Fraction(1))
        folder_field.model.set_value(cfg.output_folder)

        def on_folder(_model):
            cfg.output_folder = folder_field.model.get_value_as_string()

        folder_field.model.add_end_edit_fn(on_folder)

        def on_browse():
            _open_folder_picker(state, cfg, folder_field, rebuild_fn)

        ui.Button("...", width=30, clicked_fn=on_browse)


def _open_folder_picker(state, cfg, folder_field, rebuild_fn):
    try:
        from omni.kit.window.filepicker import FilePickerDialog
    except Exception as exc:
        state.log(f"[Generate] ERROR: file picker unavailable: {exc}")
        return

    def on_selected(filename, dirname):
        chosen = dirname.rstrip("/\\") if dirname else filename
        cfg.output_folder = chosen
        folder_field.model.set_value(chosen)
        dialog.hide()

    dialog = FilePickerDialog(
        "Select Output Folder",
        apply_button_label="Select",
        click_apply_handler=lambda filename, dirname: on_selected(filename, dirname),
    )
    dialog.show()


def _build_generate_buttons(state, cfg, rebuild_fn):
    with ui.HStack(height=28, spacing=6):
        ui.Button(
            "Generate Sample Dataset",
            clicked_fn=lambda: _run(state, generator.run_sample, rebuild_fn),
        )
        ui.Button(
            "Generate Dataset",
            style=_PRIMARY_BUTTON_STYLE,
            clicked_fn=lambda: _run(state, generator.run_full, rebuild_fn),
        )


def _run(state, fn, rebuild_fn):
    try:
        fn(state)
    except Exception as exc:
        state.log(f"[Generate] ERROR: unexpected failure: {exc}")
    rebuild_fn()
