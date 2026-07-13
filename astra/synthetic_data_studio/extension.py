import omni.ext

from .core.commands import deregister_all, register_all
from .state import StudioState
from .window import StudioWindow


class SyntheticDataStudioExtension(omni.ext.IExt):
    """astra.synthetic_data_studio -- Synthetic Data Studio (Phase 1)."""

    def on_startup(self, ext_id: str):
        self._ext_id = ext_id
        register_all()
        self._state = StudioState()
        self._window = StudioWindow(self._state)
        self._state.log("[Extension] Synthetic Data Studio (Phase 1) started.")

    def on_shutdown(self):
        if self._window:
            self._window.destroy()
            self._window = None
        self._state = None
        deregister_all()
