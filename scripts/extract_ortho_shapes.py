"""Extract 2D orthographic face projections in inches from .blend files."""

import json
from pathlib import Path

import bpy

ROOT_DIR = Path(__file__).resolve().parent.parent
M_TO_IN = 1.0 / 0.0254


def _extract_blend_projections(blend_path: Path, slug: str) -> dict:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path.resolve()))
    depsgraph = bpy.context.evaluated_depsgraph_get()

    front_polys: list[list[tuple[float, float]]] = []
    side_polys: list[list[tuple[float, float]]] = []
    top_polys: list[list[tuple[float, float]]] = []

    target_col = bpy.data.collections.get(slug)
    candidates = (
        list(target_col.objects)
        if target_col is not None
        else [o for o in bpy.data.objects if o.type == "MESH"]
    )

    for obj in candidates:
        if obj.type != "MESH" or obj.name.startswith("Studio_"):
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mat = obj.matrix_world
        rot = mat.to_3x3()

        # Sort faces back-to-front so painter's order looks crisp in SVG.
        for poly in mesh.polygons:
            wnorm = (rot @ poly.normal).normalized()
            wverts = [mat @ mesh.vertices[v_idx].co for v_idx in poly.vertices]
            if wnorm.y < -0.25:
                front_polys.append(
                    [
                        (round(v.x * M_TO_IN, 3), round(v.z * M_TO_IN, 3))
                        for v in wverts
                    ]
                )
            if wnorm.x > 0.25:
                side_polys.append(
                    [
                        (round(v.y * M_TO_IN, 3), round(v.z * M_TO_IN, 3))
                        for v in wverts
                    ]
                )
            if wnorm.z > 0.25:
                top_polys.append(
                    [
                        (round(v.x * M_TO_IN, 3), round(v.y * M_TO_IN, 3))
                        for v in wverts
                    ]
                )

        eval_obj.to_mesh_clear()

    return {
        "front": front_polys,
        "side": side_polys,
        "top": top_polys,
    }


def main() -> None:
    """Extract projections for every models/<slug>/<slug>.blend file."""
    models_dir = ROOT_DIR / "models"
    for blend_file in sorted(models_dir.glob("*/*.blend")):
        slug = blend_file.parent.name
        data = _extract_blend_projections(blend_file, slug)
        out_json = blend_file.parent / "ortho_projections.json"
        out_json.write_text(json.dumps(data), encoding="utf-8")
        print(
            f"[OK] Extracted ortho polygons for {slug} -> "
            f"{out_json.relative_to(ROOT_DIR)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
