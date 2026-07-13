"""Builds and runs the Replicator graph. The only file that imports
omni.replicator.core.

Per the phase-1 build order (UI/UX first, Replicator wiring second), this
module currently implements the guard clauses, label application, and
logging described in Section 10 of the brief, but stops short of building
the actual rep.trigger/writer graph -- that is TODO for the follow-up pass,
once we can verify the exact omni.replicator.core call signatures against
the installed Isaac Sim version. Calling run_sample/run_full now is safe:
it validates preconditions and logs clearly instead of doing nothing
silently or crashing.
"""

import os

from . import semantics_utils

GENERATION_NOT_YET_IMPLEMENTED = (
    "Replicator graph wiring is not implemented yet (Phase 1 UI/UX pass). "
    "Scene validated OK; hook up core/generator.py::build_and_run next."
)


def _validate_preconditions(state) -> bool:
    if not state.camera_path:
        state.log("[Generate] ERROR: no camera in scene. Add one in Stage 1 first.")
        return False
    if not state.hero_objects:
        state.log("[Generate] ERROR: no hero objects marked. Mark at least one in Stage 1 first.")
        return False
    return True


def _resolve_annotation_flags(state):
    return {
        "bounding_box_2d_tight": bool(state.generation.want_bbox),
        "instance_segmentation": bool(state.generation.want_instance_seg),
        "semantic_segmentation": bool(state.generation.want_semantic_seg),
    }


def build_and_run(state, num_frames: int, output_subdir: str) -> bool:
    """Internal entry point shared by run_sample/run_full.

    Returns True if the run completed (or was safely skipped with a logged
    reason), False only if a hard precondition failed before anything ran.
    """
    if not _validate_preconditions(state):
        return False

    try:
        semantics_utils.apply_all_labels(state)
    except Exception as exc:
        state.log(f"[Generate] ERROR applying labels before generation: {exc}")
        return False

    output_dir = os.path.join(state.generation.output_folder, output_subdir)
    annotations = _resolve_annotation_flags(state)

    state.log(
        f"[Generate] Starting generation: {num_frames} frame(s) -> {output_dir} "
        f"(bbox={annotations['bounding_box_2d_tight']}, "
        f"instance_seg={annotations['instance_segmentation']}, "
        f"semantic_seg={annotations['semantic_segmentation']})"
    )

    try:
        os.makedirs(output_dir, exist_ok=True)
    except Exception as exc:
        state.log(f"[Generate] ERROR creating output directory '{output_dir}': {exc}")
        return False

    try:
        import omni.replicator.core as rep  # noqa: F401

        # TODO(phase-1-part-2): build the trigger/randomization graph, render
        # product, and BasicWriter exactly as specified in Section 10, then
        # call rep.orchestrator.run(). Left unimplemented intentionally for
        # this UI/UX-first pass -- see GENERATION_NOT_YET_IMPLEMENTED.
        state.log(f"[Generate] {GENERATION_NOT_YET_IMPLEMENTED}")
        return True
    except ImportError as exc:
        state.log(f"[Generate] ERROR: omni.replicator.core not available: {exc}")
        return False
    except Exception as exc:
        state.log(f"[Generate] ERROR during generation: {exc}")
        return False


def run_sample(state) -> bool:
    return build_and_run(state, num_frames=state.generation.sample_count, output_subdir="preview")


def run_full(state) -> bool:
    return build_and_run(state, num_frames=state.generation.num_images, output_subdir="dataset")
