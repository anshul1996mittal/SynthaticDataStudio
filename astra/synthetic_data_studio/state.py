"""Plain-data state model shared by the window shell and every stage.

A single StudioState instance is created once by the extension and handed to
every stage's UI-builder function so stages can read/write shared state
without depending on each other directly.
"""

from dataclasses import dataclass, field


DEFAULT_OUTPUT_FOLDER = "C:/synthetic_data_studio_output"

# Small fixed palette auto-assigned to classes as they're added.
# omni.ui packs color ints as 0xAABBGGRR (not 0xAARRGGBB) -- these are
# pre-swapped so they render as the intended hue (red, green, yellow, ...).
CLASS_COLOR_PALETTE = [
    0xFF4B19E6,  # red
    0xFF4BB43C,  # green
    0xFF19E1FF,  # yellow
    0xFFD86343,  # blue
    0xFF3182F5,  # orange
    0xFFB41E91,  # purple
    0xFFF0F046,  # cyan
    0xFFE632F0,  # magenta
    0xFF0CF6BC,  # lime
    0xFFBEBEFA,  # pink
]


@dataclass
class RandomizationConfig:
    object_enabled: bool = True
    object_pos_range: float = 0.25  # +/- meters, X/Y
    object_rot_enabled: bool = True
    object_rot_range: float = 180.0  # +/- degrees, Z

    camera_enabled: bool = False
    camera_pos_range: float = 0.5

    light_enabled: bool = True
    light_intensity_min: float = 300.0
    light_intensity_max: float = 2000.0

    def to_dict(self) -> dict:
        return {
            "object_enabled": self.object_enabled,
            "object_pos_range": self.object_pos_range,
            "object_rot_enabled": self.object_rot_enabled,
            "object_rot_range": self.object_rot_range,
            "camera_enabled": self.camera_enabled,
            "camera_pos_range": self.camera_pos_range,
            "light_enabled": self.light_enabled,
            "light_intensity_min": self.light_intensity_min,
            "light_intensity_max": self.light_intensity_max,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RandomizationConfig":
        cfg = cls()
        for key, value in (data or {}).items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
        return cfg


@dataclass
class GenerationConfig:
    want_bbox: bool = True
    want_instance_seg: bool = True
    want_semantic_seg: bool = False
    export_format: str = "COCO"  # "YOLO" | "COCO" | "SEMANTIC_MASKS"
    num_images: int = 100
    sample_count: int = 10
    seed: int = 42
    output_folder: str = DEFAULT_OUTPUT_FOLDER
    resolution: tuple = (640, 480)

    def to_dict(self) -> dict:
        return {
            "want_bbox": self.want_bbox,
            "want_instance_seg": self.want_instance_seg,
            "want_semantic_seg": self.want_semantic_seg,
            "export_format": self.export_format,
            "num_images": self.num_images,
            "sample_count": self.sample_count,
            "seed": self.seed,
            "output_folder": self.output_folder,
            "resolution": list(self.resolution),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GenerationConfig":
        cfg = cls()
        for key, value in (data or {}).items():
            if key == "resolution" and value:
                cfg.resolution = tuple(value)
            elif hasattr(cfg, key):
                setattr(cfg, key, value)
        return cfg


class StudioState:
    """Shared, mutable state for the whole extension window."""

    MAX_LOG_LINES = 500

    def __init__(self):
        self.camera_path: str | None = None
        self.hero_objects: list[str] = []
        self.randomization: RandomizationConfig = RandomizationConfig()
        self.classes: dict[str, int] = {}
        self.label_assignments: dict[str, str] = {}
        self.generation: GenerationConfig = GenerationConfig()
        self.log_lines: list[str] = []

        # UI-only bookkeeping, not persisted: which stage the user has
        # navigated to, used purely to satisfy the "Stage 3 unlocks once
        # Stage 2 has been visited" gate.
        self.stage2_visited: bool = False

        # Subscribers (typically the window) notified after any mutation so
        # they can rebuild the content frame / re-check tab gating.
        self._listeners: list = []

    def reset(self):
        """Reset to defaults, e.g. on New Project."""
        self.camera_path = None
        self.hero_objects = []
        self.randomization = RandomizationConfig()
        self.classes = {}
        self.label_assignments = {}
        self.generation = GenerationConfig()
        self.log_lines = []
        self.stage2_visited = False
        self.notify()

    # ------------------------------------------------------------------
    # Change notification
    # ------------------------------------------------------------------
    def add_listener(self, callback):
        self._listeners.append(callback)

    def notify(self):
        for callback in list(self._listeners):
            try:
                callback()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    def log(self, line: str):
        self.log_lines.append(line)
        if len(self.log_lines) > self.MAX_LOG_LINES:
            self.log_lines = self.log_lines[-self.MAX_LOG_LINES :]
        self.notify()

    # ------------------------------------------------------------------
    # Classes / labels
    # ------------------------------------------------------------------
    def add_class(self, name: str) -> bool:
        name = (name or "").strip()
        if not name or name in self.classes:
            return False
        color = CLASS_COLOR_PALETTE[len(self.classes) % len(CLASS_COLOR_PALETTE)]
        self.classes[name] = color
        self.notify()
        return True

    def unlabeled_hero_objects(self) -> list[str]:
        return [p for p in self.hero_objects if not self.label_assignments.get(p)]

    # ------------------------------------------------------------------
    # Stage gating
    # ------------------------------------------------------------------
    def stage2_unlocked(self) -> bool:
        return bool(self.camera_path) and len(self.hero_objects) > 0

    def stage3_unlocked(self) -> bool:
        return self.stage2_visited

    def stage4_unlocked(self) -> bool:
        return len(self.hero_objects) > 0 and len(self.unlabeled_hero_objects()) == 0

    def stage_unlocked(self, stage_index: int) -> bool:
        if stage_index == 1:
            return True
        if stage_index == 2:
            return self.stage2_unlocked()
        if stage_index == 3:
            return self.stage3_unlocked()
        if stage_index == 4:
            return self.stage4_unlocked()
        return False
