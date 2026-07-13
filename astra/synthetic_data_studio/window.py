"""Top-level ui.Window: toolbar + tab bar + content frame + log panel.

Layout is persistent except the middle content frame, which is cleared and
rebuilt whenever the active stage or underlying state changes (Section 5).
"""

import omni.kit.commands
import omni.kit.undo
import omni.ui as ui
import omni.usd

from .core import project_io, scene_utils
from .stages import (
    stage_generate,
    stage_label_management,
    stage_randomization,
    stage_scene_setup,
)
from .state import StudioState

STAGE_TITLES = {
    1: "1. Scene Setup",
    2: "2. Randomization",
    3: "3. Label Management",
    4: "4. Generate",
}

STAGE_BUILDERS = {
    1: stage_scene_setup.build_ui,
    2: stage_randomization.build_ui,
    3: stage_label_management.build_ui,
    4: stage_generate.build_ui,
}

_TAB_ACTIVE_STYLE = {"color": 0xFFFFFFFF, "background_color": 0xFF3A3A3A}
_TAB_INACTIVE_STYLE = {"color": 0xFFA0A0A0, "background_color": 0x00000000}
_TAB_DISABLED_STYLE = {"color": 0xFF5A5A5A, "background_color": 0x00000000}

_LOG_STYLE = {"font_size": 12, "color": 0xFFCCCCCC}


class StudioWindow:
    WINDOW_TITLE = "Synthetic Data Studio (Phase 1)"

    def __init__(self, state: StudioState):
        self.state = state
        self._active_stage = 1
        self._tab_buttons = {}
        self._log_label = None
        self._content_frame = None

        self._window = ui.Window(self.WINDOW_TITLE, width=460, height=780)
        self._window.frame.set_build_fn(self._build_window)

        self.state.add_listener(self._on_state_changed)

    def destroy(self):
        if self._window:
            self._window.frame.set_build_fn(None)
            self._window = None

    # ------------------------------------------------------------------
    # Top-level build
    # ------------------------------------------------------------------
    def _build_window(self):
        with ui.VStack(spacing=4):
            self._build_toolbar()
            ui.Line(height=1, style={"color": 0xFF4A4A4A})
            self._build_tab_bar()
            ui.Line(height=1, style={"color": 0xFF4A4A4A})

            self._content_frame = ui.ScrollingFrame(
                height=ui.Fraction(1),
                horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_AS_NEEDED,
            )
            self._rebuild_content()

            ui.Line(height=1, style={"color": 0xFF4A4A4A})
            self._build_log_panel()

    # ------------------------------------------------------------------
    # Toolbar
    # ------------------------------------------------------------------
    def _build_toolbar(self):
        with ui.HStack(height=26, spacing=4):
            ui.Button("New Project", width=0, clicked_fn=self._on_new_project)
            ui.Button("Open Project", width=0, clicked_fn=self._on_open_project)
            ui.Button("Save Project", width=0, clicked_fn=self._on_save_project)
            ui.Line(width=1, style={"color": 0xFF4A4A4A})
            ui.Button("Undo", width=0, clicked_fn=self._on_undo)
            ui.Button("Redo", width=0, clicked_fn=self._on_redo)
            ui.Spacer()
            ui.Button("Settings", width=0, clicked_fn=self._on_settings)

    def _on_new_project(self):
        try:
            omni.kit.commands.execute("NewStage")
        except Exception as exc:
            self.state.log(f"[Project] ERROR creating new stage: {exc}")
            return
        self.state.reset()
        self._active_stage = 1
        self.state.log("[Project] New project created.")
        self._rebuild_content()

    def _on_open_project(self):
        try:
            from omni.kit.window.filepicker import FilePickerDialog
        except Exception as exc:
            self.state.log(f"[Project] ERROR: file picker unavailable: {exc}")
            return

        def on_selected(filename, dirname):
            usd_path = (dirname.rstrip("/\\") + "/" + filename) if dirname else filename
            dialog.hide()
            self._open_project_from_path(usd_path)

        dialog = FilePickerDialog(
            "Open Project",
            apply_button_label="Open",
            click_apply_handler=lambda filename, dirname: on_selected(filename, dirname),
        )
        dialog.show()

    def _open_project_from_path(self, usd_path: str):
        try:
            usd_context = omni.usd.get_context()
            usd_context.open_stage(usd_path)
        except Exception as exc:
            self.state.log(f"[Project] ERROR opening stage '{usd_path}': {exc}")
            return

        self.state.reset()
        project_io.load_sidecar(self.state, usd_path)

        stage = usd_context.get_stage()
        self.state.camera_path = scene_utils.find_camera_on_stage(stage)
        self.state.hero_objects = scene_utils.find_hero_objects_on_stage(stage)
        # Sidecar label assignments may reference prims that no longer
        # exist; keep only assignments for hero objects re-derived from USD.
        self.state.label_assignments = {
            path: cls
            for path, cls in self.state.label_assignments.items()
            if path in self.state.hero_objects
        }
        self.state.log(f"[Project] Opened '{usd_path}'.")
        self._active_stage = 1
        self.state.notify()

    def _on_save_project(self):
        try:
            usd_context = omni.usd.get_context()
            stage_url = usd_context.get_stage_url()
            if not stage_url:
                self.state.log("[Project] Stage has not been saved before; use 'Save As' from the main File menu first.")
                return
            usd_context.save_stage()
        except Exception as exc:
            self.state.log(f"[Project] ERROR saving stage: {exc}")
            return

        project_io.save_sidecar(self.state, stage_url)
        self.state.log(f"[Project] Saved '{stage_url}'.")

    def _on_undo(self):
        try:
            omni.kit.undo.undo()
        except Exception as exc:
            self.state.log(f"[Project] ERROR on undo: {exc}")

    def _on_redo(self):
        try:
            omni.kit.undo.redo()
        except Exception as exc:
            self.state.log(f"[Project] ERROR on redo: {exc}")

    def _on_settings(self):
        if getattr(self, "_settings_window", None) is not None:
            self._settings_window.visible = True
            return

        settings_window = ui.Window("Synthetic Data Studio Settings", width=360, height=220)

        def build_settings():
            with ui.VStack(spacing=6, style={"margin": 8}):
                ui.Label("Default output folder root")
                folder_field = ui.StringField(height=22)
                folder_field.model.set_value(self.state.generation.output_folder)

                ui.Label("Default resolution")
                with ui.HStack(spacing=4):
                    w_field = ui.IntField(width=60)
                    w_field.model.set_value(self.state.generation.resolution[0])
                    ui.Label("x", width=12)
                    h_field = ui.IntField(width=60)
                    h_field.model.set_value(self.state.generation.resolution[1])

                def apply():
                    self.state.generation.output_folder = folder_field.model.get_value_as_string()
                    self.state.generation.resolution = (
                        w_field.model.get_value_as_int(),
                        h_field.model.get_value_as_int(),
                    )
                    self.state.log("[Settings] Defaults updated.")
                    self.state.notify()

                ui.Button("Apply", clicked_fn=apply)

        settings_window.frame.set_build_fn(build_settings)
        self._settings_window = settings_window

    # ------------------------------------------------------------------
    # Tab bar
    # ------------------------------------------------------------------
    def _build_tab_bar(self):
        self._tab_buttons = {}
        with ui.HStack(height=28, spacing=2):
            for stage_index in (1, 2, 3, 4):
                unlocked = self.state.stage_unlocked(stage_index)
                is_active = stage_index == self._active_stage
                if not unlocked:
                    style = _TAB_DISABLED_STYLE
                elif is_active:
                    style = _TAB_ACTIVE_STYLE
                else:
                    style = _TAB_INACTIVE_STYLE
                btn = ui.Button(
                    STAGE_TITLES[stage_index],
                    enabled=unlocked,
                    style=style,
                    clicked_fn=lambda idx=stage_index: self._on_tab_clicked(idx),
                )
                self._tab_buttons[stage_index] = btn

    def _on_tab_clicked(self, stage_index: int):
        if not self.state.stage_unlocked(stage_index):
            return
        self._active_stage = stage_index
        if stage_index == 2:
            self.state.stage2_visited = True
        self._rebuild_content()

    # ------------------------------------------------------------------
    # Content frame
    # ------------------------------------------------------------------
    def _rebuild_content(self):
        if self._content_frame is None:
            return
        # Active stage may have become locked again (e.g. camera deleted);
        # fall back to the highest unlocked stage.
        if not self.state.stage_unlocked(self._active_stage):
            for idx in (4, 3, 2, 1):
                if self.state.stage_unlocked(idx):
                    self._active_stage = idx
                    break

        with self._content_frame:
            with ui.VStack(spacing=8, style={"margin": 8}):
                builder = STAGE_BUILDERS[self._active_stage]
                try:
                    builder(self.state, self._rebuild_content)
                except Exception as exc:
                    ui.Label(f"UI error building stage {self._active_stage}: {exc}", style={"color": 0xFF4444FF})

    def _refresh_tab_bar_styles(self):
        for stage_index, btn in self._tab_buttons.items():
            unlocked = self.state.stage_unlocked(stage_index)
            is_active = stage_index == self._active_stage
            btn.enabled = unlocked
            if not unlocked:
                btn.set_style(_TAB_DISABLED_STYLE)
            elif is_active:
                btn.set_style(_TAB_ACTIVE_STYLE)
            else:
                btn.set_style(_TAB_INACTIVE_STYLE)

    # ------------------------------------------------------------------
    # Log panel
    # ------------------------------------------------------------------
    def _build_log_panel(self):
        with ui.VStack(height=120):
            ui.Label("Log", style={"font_size": 12, "color": 0xFF888888}, height=16)
            with ui.ScrollingFrame(height=ui.Fraction(1)):
                self._log_label = ui.Label(
                    self._format_log(),
                    alignment=ui.Alignment.LEFT_TOP,
                    word_wrap=True,
                    style=_LOG_STYLE,
                )

    def _format_log(self) -> str:
        if not self.state.log_lines:
            return "(no log messages yet)"
        return "\n".join(self.state.log_lines[-200:])

    # ------------------------------------------------------------------
    # State change handling
    # ------------------------------------------------------------------
    def _on_state_changed(self):
        if self._log_label is not None:
            self._log_label.text = self._format_log()
        if self._tab_buttons:
            self._refresh_tab_bar_styles()
        self._rebuild_content()
