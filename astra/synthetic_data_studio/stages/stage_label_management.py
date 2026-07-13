"""Stage 3 - Label Management: classes + per-hero-object assignment
(Section 8). Actually writing the USD Semantics schema happens at generation
time (core/semantics_utils.py::apply_all_labels), not here.
"""

import omni.ui as ui

_SECTION_TITLE_STYLE = {"font_size": 15, "color": 0xFFDDDDDD}
_LABEL_STYLE = {"color": 0xFFAAAAAA}
_WARNING_STYLE = {"color": 0xFF33AAFF}  # omni.ui packs 0xAABBGGRR -> renders amber
_NONE_ITEM = "-- none --"


def _section(title: str):
    ui.Label(title, style=_SECTION_TITLE_STYLE, height=20)
    ui.Line(height=1, style={"color": 0xFF3A3A3A})


def build_ui(state, rebuild_fn):
    if not hasattr(state, "_ui_adding_class"):
        state._ui_adding_class = False

    _build_classes_section(state, rebuild_fn)
    ui.Spacer(height=6)
    _build_assign_labels_section(state, rebuild_fn)
    ui.Spacer(height=6)

    unlabeled = state.unlabeled_hero_objects()
    if unlabeled:
        ui.Label(f"{len(unlabeled)} hero object(s) unlabeled", style=_WARNING_STYLE)
    else:
        ui.Label("All hero objects labeled.", style=_LABEL_STYLE)


def _build_classes_section(state, rebuild_fn):
    _section("Classes")

    if not state.classes:
        ui.Label("No classes yet.", style=_LABEL_STYLE)

    for name, color in state.classes.items():
        with ui.HStack(height=22, spacing=6):
            ui.Rectangle(width=14, height=14, style={"background_color": color, "border_radius": 2})
            ui.Label(name, style=_LABEL_STYLE)

    if state._ui_adding_class:
        with ui.HStack(height=24, spacing=4):
            name_field = ui.StringField(width=ui.Fraction(1))

            def on_confirm():
                name = name_field.model.get_value_as_string()
                if state.add_class(name):
                    state._ui_adding_class = False
                    rebuild_fn()
                else:
                    state.log(f"[Labels] Class name '{name}' is empty or already exists.")

            ui.Button("Add", width=50, clicked_fn=on_confirm)

            def on_cancel():
                state._ui_adding_class = False
                rebuild_fn()

            ui.Button("Cancel", width=60, clicked_fn=on_cancel)
    else:
        def on_add_class_clicked():
            state._ui_adding_class = True
            rebuild_fn()

        ui.Button("Add Class", height=24, clicked_fn=on_add_class_clicked)


def _build_assign_labels_section(state, rebuild_fn):
    _section("Assign Labels")

    if not state.hero_objects:
        ui.Label("No hero objects to label. Mark some in Stage 1.", style=_LABEL_STYLE)
        return

    class_names = list(state.classes.keys())
    items = [_NONE_ITEM] + class_names

    for prim_path in state.hero_objects:
        current = state.label_assignments.get(prim_path)
        current_index = items.index(current) if current in items else 0

        with ui.HStack(height=24, spacing=4):
            ui.Label(prim_path, style=_LABEL_STYLE, width=ui.Fraction(1))
            combo = ui.ComboBox(current_index, *items, width=140)

            def on_changed(model, item, path=prim_path):
                idx = model.get_item_value_model().get_value_as_int()
                selected = items[idx] if 0 <= idx < len(items) else _NONE_ITEM
                if selected == _NONE_ITEM:
                    state.label_assignments.pop(path, None)
                else:
                    state.label_assignments[path] = selected
                state.notify()

            combo.model.add_item_changed_fn(on_changed)
