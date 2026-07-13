"""Writes the USD Semantics API schema onto hero objects based on
state.label_assignments. Safe to call repeatedly (idempotent) -- called
automatically right before generation (Section 8), no separate "Apply"
button in Phase 1.
"""

import omni.usd


def _apply_semantic_label(prim, class_name: str) -> bool:
    """Applies (or updates) a Semantics:Semantics_<class> schema instance on
    a single prim. Returns True on success."""
    try:
        from pxr import Semantics

        api = Semantics.SemanticsAPI.Get(prim, "Semantics")
        if not api:
            api = Semantics.SemanticsAPI.Apply(prim, "Semantics")
            api.CreateSemanticTypeAttr()
            api.CreateSemanticDataAttr()
        api.GetSemanticTypeAttr().Set("class")
        api.GetSemanticDataAttr().Set(class_name)
        return True
    except Exception:
        return False


def apply_all_labels(state) -> int:
    """Writes semantic labels for every entry in state.label_assignments.
    Returns the number of prims successfully labeled."""
    stage = omni.usd.get_context().get_stage()
    if not stage:
        state.log("[Labels] No open stage; cannot apply semantic labels.")
        return 0

    applied = 0
    for prim_path, class_name in state.label_assignments.items():
        if not class_name:
            continue
        prim = stage.GetPrimAtPath(prim_path)
        if not prim or not prim.IsValid():
            state.log(f"[Labels] WARNING: hero object '{prim_path}' no longer exists on stage, skipping.")
            continue
        try:
            if _apply_semantic_label(prim, class_name):
                applied += 1
            else:
                state.log(f"[Labels] ERROR: failed to apply label '{class_name}' to '{prim_path}'.")
        except Exception as exc:
            state.log(f"[Labels] ERROR applying label to '{prim_path}': {exc}")

    state.log(f"[Labels] Applied semantic labels to {applied}/{len(state.label_assignments)} object(s).")
    return applied
