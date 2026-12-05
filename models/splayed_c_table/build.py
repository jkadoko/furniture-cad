"""Parametric Blender 5.3 CAD & Cycles generator for splayed_c_table."""

import argparse
import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))
venv_site = ROOT_DIR / ".venv" / "Lib" / "site-packages"
if venv_site.exists():
    sys.path.append(str(venv_site))

from core.spec import PieceSpec, load_piece_spec
from tools.blender_builder import (
    add_edge_bevel,
    build_studio_environment,
    configure_cycles_engine,
    in_to_m,
    render_to_file,
    reset_clean_scene,
    tag_part_metadata,
)
from tools.materials import (
    get_or_create_wood_material,
)


def _link_to_collection(obj: Any, collection: Any) -> None:
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    collection.objects.link(obj)


def _create_rounded_top_panel(
    width_x_in: float,
    depth_y_in: float,
    thick_z_in: float,
    z_bottom_in: float,
    corner_r_in: float,
    collection: Any,
) -> Any:
    """Create rounded-rectangle solid walnut tabletop mesh."""
    bm = bmesh.new()
    hx = in_to_m(width_x_in * 0.5)
    hy = in_to_m(depth_y_in * 0.5)
    rad = min(in_to_m(corner_r_in), hx * 0.45, hy * 0.45)
    z0 = in_to_m(z_bottom_in)
    z1 = in_to_m(z_bottom_in + thick_z_in)

    corners = [
        (hx - rad, hy - rad, 0.0),
        (-hx + rad, hy - rad, math.pi * 0.5),
        (-hx + rad, -hy + rad, math.pi),
        (hx - rad, -hy + rad, math.pi * 1.5),
    ]
    arc_steps = 10
    bottom_verts = []
    for cx, cy, start_ang in corners:
        for step in range(arc_steps + 1):
            ang = start_ang + (math.pi * 0.5) * (step / arc_steps)
            vx = cx + rad * math.cos(ang)
            vy = cy + rad * math.sin(ang)
            bottom_verts.append(bm.verts.new((vx, vy, z0)))

    bottom_face = bm.faces.new(bottom_verts)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[bottom_face])
    top_verts = [
        ele for ele in extruded["geom"] if isinstance(ele, bmesh.types.BMVert)
    ]
    bmesh.ops.translate(bm, verts=top_verts, vec=(0.0, 0.0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Top_Panel_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("top_panel", mesh)
    _link_to_collection(obj, collection)
    return obj


def _create_arched_runner(
    name: str,
    x_center_in: float,
    length_y_in: float,
    height_z_in: float,
    thick_x_in: float,
    collection: Any,
) -> Any:
    """Create arched solid walnut runner foot with end curves & floor relief."""
    bm = bmesh.new()
    hy = in_to_m(length_y_in * 0.5)
    hz = in_to_m(height_z_in)
    tx = in_to_m(thick_x_in)
    top_r = in_to_m(1.35)
    pad_len = in_to_m(2.75)
    arch_h = in_to_m(0.65)

    # Build 2D profile in (Y, Z) at X = -tx/2, then extrude along +X by tx.
    pts_yz: list[tuple[float, float]] = []

    # Bottom profile from -hy to +hy with smooth center arch relief.
    pts_yz.append((-hy, 0.0))
    pts_yz.append((-hy + pad_len, 0.0))
    arch_span_half = hy - pad_len
    for step in range(1, 16):
        frac = step / 16.0
        yy = -arch_span_half + (2.0 * arch_span_half * frac)
        zz = arch_h * math.sin(math.pi * frac)
        pts_yz.append((yy, zz))
    pts_yz.append((hy - pad_len, 0.0))
    pts_yz.append((hy, 0.0))

    # Right rounded top corner (+hy, hz).
    pts_yz.append((hy, hz - top_r))
    for step in range(1, 9):
        ang = (math.pi * 0.5) * (step / 8.0)
        yy = (hy - top_r) + top_r * math.cos(ang)
        zz = (hz - top_r) + top_r * math.sin(ang)
        pts_yz.append((yy, zz))

    # Left rounded top corner (-hy, hz).
    for step in range(9):
        ang = (math.pi * 0.5) + (math.pi * 0.5) * (step / 8.0)
        yy = (-hy + top_r) + top_r * math.cos(ang)
        zz = (hz - top_r) + top_r * math.sin(ang)
        pts_yz.append((yy, zz))
    pts_yz.append((-hy, hz - top_r))

    side_verts = [bm.verts.new((-tx * 0.5, yy, zz)) for yy, zz in pts_yz]
    face = bm.faces.new(side_verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [
        ele for ele in ext["geom"] if isinstance(ele, bmesh.types.BMVert)
    ]
    bmesh.ops.translate(bm, verts=moved, vec=(tx, 0.0, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (in_to_m(x_center_in), 0.0, 0.0)
    _link_to_collection(obj, collection)
    return obj


def _create_box_board(
    name: str,
    dims_xyz_in: tuple[float, float, float],
    location_in: tuple[float, float, float],
    collection: Any,
) -> Any:
    """Create an oriented rectangular board centered at location_in."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (
        in_to_m(dims_xyz_in[0]),
        in_to_m(dims_xyz_in[1]),
        in_to_m(dims_xyz_in[2]),
    )
    bmesh.ops.scale(bm, verts=bm.verts, vec=(sx, sy, sz))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (
        in_to_m(location_in[0]),
        in_to_m(location_in[1]),
        in_to_m(location_in[2]),
    )
    _link_to_collection(obj, collection)
    return obj


def _create_oriented_slat(
    name: str,
    p_bot_in: tuple[float, float, float],
    p_top_in: tuple[float, float, float],
    depth_x_in: float,
    thick_y_in: float,
    collection: Any,
) -> Any:
    """Create a 1.0\" deep (X) x 0.5\" thick (Y) slat with local Z along axis."""
    v_bot = Vector(tuple(in_to_m(c) for c in p_bot_in))
    v_top = Vector(tuple(in_to_m(c) for c in p_top_in))
    axis_z = v_top - v_bot
    length_m = axis_z.length
    z_dir = axis_z.normalized()

    # Keep slat depth aligned inward/outward (X) and 0.5" thickness along Y.
    ref_x = Vector((1.0, 0.0, 0.0))
    y_dir = z_dir.cross(ref_x).normalized()
    x_dir = y_dir.cross(z_dir).normalized()

    rot_mat = Matrix((x_dir, y_dir, z_dir)).transposed().to_4x4()
    mid = (v_bot + v_top) * 0.5

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(
        bm,
        verts=bm.verts,
        vec=(in_to_m(depth_x_in), in_to_m(thick_y_in), length_m),
    )
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = Matrix.Translation(mid) @ rot_mat
    _link_to_collection(obj, collection)
    return obj


def _apply_boolean_difference(target_obj: Any, cutter_obj: Any) -> None:
    """Cut a crisp mortise/notch into target_obj using cutter_obj."""
    mod = target_obj.modifiers.new(name="DFA_Joint_Cut", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter_obj
    if hasattr(mod, "solver"):
        mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def build_splayed_c_table_scene(
    spec: PieceSpec,
    exploded: bool = False,
) -> dict[str, list[Any]]:
    """Construct all discrete walnut & maple parts for splayed_c_table."""
    reset_clean_scene(bpy)
    piece_col = bpy.data.collections.new(spec.slug)
    bpy.context.scene.collection.children.link(piece_col)
    cutter_col = bpy.data.collections.new("Temp_Cutters")
    bpy.context.scene.collection.children.link(cutter_col)

    part_lookup = {p.part_id: p for p in spec.parts}

    mat_walnut_x = get_or_create_wood_material(
        bpy, "black_walnut", grain_axis="X", seed_offset=0.12
    )
    mat_walnut_y_l = get_or_create_wood_material(
        bpy, "black_walnut", grain_axis="Y", seed_offset=0.35
    )
    mat_walnut_y_r = get_or_create_wood_material(
        bpy, "black_walnut", grain_axis="Y", seed_offset=0.71
    )
    mat_maple_x = get_or_create_wood_material(
        bpy, "hard_maple", grain_axis="X", seed_offset=0.22
    )

    # 1. Walnut Tabletop (20" x 18" x 1.0", Z = 24.0" .. 25.0").
    top_obj = _create_rounded_top_panel(
        width_x_in=20.0,
        depth_y_in=18.0,
        thick_z_in=1.0,
        z_bottom_in=24.0,
        corner_r_in=1.35,
        collection=piece_col,
    )
    top_obj.data.materials.append(mat_walnut_x)
    tag_part_metadata(top_obj, part_lookup["top_panel"])

    # 2. Left & Right Arched Walnut Runner Feet (X = ±6.75").
    runner_l = _create_arched_runner(
        "runner_left",
        x_center_in=-6.75,
        length_y_in=16.5,
        height_z_in=2.5,
        thick_x_in=1.75,
        collection=piece_col,
    )
    runner_l.data.materials.append(mat_walnut_y_l)
    tag_part_metadata(runner_l, part_lookup["runner_left"])

    runner_r = _create_arched_runner(
        "runner_right",
        x_center_in=6.75,
        length_y_in=16.5,
        height_z_in=2.5,
        thick_x_in=1.75,
        collection=piece_col,
    )
    runner_r.data.materials.append(mat_walnut_y_r)
    tag_part_metadata(runner_r, part_lookup["runner_right"])

    # 3. Front & Back Hard Maple Stretchers + visible 3/8" dowel pins in explode.
    stretcher_f = _create_box_board(
        "stretcher_front",
        dims_xyz_in=(11.75, 0.75, 1.625),
        location_in=(0.0, -4.35, 1.45),
        collection=piece_col,
    )
    stretcher_f.data.materials.append(mat_maple_x)
    tag_part_metadata(stretcher_f, part_lookup["stretcher_front"])

    stretcher_b = _create_box_board(
        "stretcher_back",
        dims_xyz_in=(11.75, 0.75, 1.625),
        location_in=(0.0, 4.35, 1.45),
        collection=piece_col,
    )
    stretcher_b.data.materials.append(mat_maple_x)
    tag_part_metadata(stretcher_b, part_lookup["stretcher_back"])

    # 4. Ten Fanned Hard-Maple Slats + 10 Bridged Top Spline Keys.
    y_bots = [-1.80, -0.90, 0.0, 0.90, 1.80]
    y_tops = [-5.80, -2.90, 0.0, 2.90, 5.80]
    pattern_ids = [
        "slat_outer_quad",
        "slat_inner_quad",
        "slat_center_pair",
        "slat_inner_quad",
        "slat_outer_quad",
    ]

    slat_objs_left: list[Any] = []
    slat_objs_right: list[Any] = []
    key_objs_left: list[Any] = []
    key_objs_right: list[Any] = []
    cutters_top: list[Any] = []
    cutters_runner_l: list[Any] = []
    cutters_runner_r: list[Any] = []

    for side_sign, side_tag in ((-1.0, "L"), (1.0, "R")):
        for idx in range(5):
            yb = y_bots[idx]
            yt = y_tops[idx]
            x_bot = side_sign * 6.75
            x_top = side_sign * 9.50
            p_bot = Vector((x_bot, yb, 1.75))
            p_top = Vector((x_top, yt, 24.85))
            u_axis = (p_top - p_bot).normalized()

            slat_mat = get_or_create_wood_material(
                bpy,
                "hard_maple",
                grain_axis="Z",
                seed_offset=0.15 * (idx + 1) + (0.07 if side_sign > 0 else 0.0),
            )
            slat_name = f"slat_{side_tag}_{idx + 1}"
            slat_obj = _create_oriented_slat(
                name=slat_name,
                p_bot_in=(p_bot.x, p_bot.y, p_bot.z),
                p_top_in=(p_top.x, p_top.y, p_top.z),
                depth_x_in=1.00,
                thick_y_in=0.50,
                collection=piece_col,
            )
            slat_obj.data.materials.append(slat_mat)
            tag_part_metadata(slat_obj, part_lookup[pattern_ids[idx]])
            add_edge_bevel(bpy, slat_obj, bevel_in=0.03)

            # Bridged 0.50"-wide maple spline key flush with walnut top & rim.
            key_len_x = 1.45
            key_cx = side_sign * (10.002 - key_len_x * 0.5)
            key_obj = _create_box_board(
                name=f"spline_key_{side_tag}_{idx + 1}",
                dims_xyz_in=(key_len_x, 0.50, 0.50),
                location_in=(key_cx, yt, 24.752),
                collection=piece_col,
            )
            key_obj.data.materials.append(mat_maple_x)
            tag_part_metadata(key_obj, part_lookup["top_spline_keys"])
            add_edge_bevel(bpy, key_obj, bevel_in=0.025)

            # Coaxial boolean cutters (+0.010" DFA glue clearance).
            top_seg_a = p_top - u_axis * 1.35
            top_seg_b = p_top + u_axis * 0.45
            notch_slat = _create_oriented_slat(
                name=f"cut_top_slat_{side_tag}_{idx + 1}",
                p_bot_in=(top_seg_a.x, top_seg_a.y, top_seg_a.z),
                p_top_in=(top_seg_b.x, top_seg_b.y, top_seg_b.z),
                depth_x_in=1.02,
                thick_y_in=0.52,
                collection=cutter_col,
            )
            notch_key = _create_box_board(
                name=f"cut_top_key_{side_tag}_{idx + 1}",
                dims_xyz_in=(key_len_x + 0.04, 0.52, 0.54),
                location_in=(key_cx, yt, 24.76),
                collection=cutter_col,
            )
            cutters_top.extend([notch_slat, notch_key])

            # Coaxial stopped mortise inside top face of walnut runner.
            run_seg_a = p_bot - u_axis * 0.10
            run_seg_b = p_bot + u_axis * 1.40
            runner_pocket = _create_oriented_slat(
                name=f"cut_run_{side_tag}_{idx + 1}",
                p_bot_in=(run_seg_a.x, run_seg_a.y, run_seg_a.z),
                p_top_in=(run_seg_b.x, run_seg_b.y, run_seg_b.z),
                depth_x_in=1.02,
                thick_y_in=0.52,
                collection=cutter_col,
            )
            if side_sign < 0:
                slat_objs_left.append(slat_obj)
                key_objs_left.append(key_obj)
                cutters_runner_l.append(runner_pocket)
            else:
                slat_objs_right.append(slat_obj)
                key_objs_right.append(key_obj)
                cutters_runner_r.append(runner_pocket)

    # Apply boolean joinery cuts to walnut top and arched walnut runners.
    for cutter in cutters_top:
        _apply_boolean_difference(top_obj, cutter)
    for cutter in cutters_runner_l:
        _apply_boolean_difference(runner_l, cutter)
    for cutter in cutters_runner_r:
        _apply_boolean_difference(runner_r, cutter)

    # Remove temporary boolean cutters cleanly.
    for obj in list(cutter_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(cutter_col)

    # Apply realistic edge bevels on machined walnut & stretcher boards.
    add_edge_bevel(bpy, top_obj, bevel_in=0.075)
    add_edge_bevel(bpy, runner_l, bevel_in=0.065)
    add_edge_bevel(bpy, runner_r, bevel_in=0.065)
    add_edge_bevel(bpy, stretcher_f, bevel_in=0.045)
    add_edge_bevel(bpy, stretcher_b, bevel_in=0.045)

    for obj in piece_col.objects:
        if obj.type == "MESH":
            for poly in obj.data.polygons:
                poly.use_smooth = True

    if exploded:
        # Lift entire assembly off floor and explode along DFA sub-assembly axes.
        base_lift_z = in_to_m(5.0)
        top_obj.location.z += base_lift_z + in_to_m(6.8)

        runner_l.location.x += in_to_m(-3.4)
        runner_l.location.z += base_lift_z - in_to_m(2.2)
        runner_r.location.x += in_to_m(3.4)
        runner_r.location.z += base_lift_z - in_to_m(2.2)

        stretcher_f.location.z += base_lift_z - in_to_m(2.2)
        stretcher_b.location.z += base_lift_z - in_to_m(2.2)

        for obj in slat_objs_left:
            obj.location.x += in_to_m(-4.6)
            obj.location.z += base_lift_z + in_to_m(1.2)
        for obj in slat_objs_right:
            obj.location.x += in_to_m(4.6)
            obj.location.z += base_lift_z + in_to_m(1.2)
        for obj in key_objs_left:
            obj.location.x += in_to_m(-2.4)
            obj.location.z += base_lift_z + in_to_m(4.3)
        for obj in key_objs_right:
            obj.location.x += in_to_m(2.4)
            obj.location.z += base_lift_z + in_to_m(4.3)

        # Add visible 3/8" birch dowel pins floating in alignment between
        # stretchers and runners to illustrate the DFA registration joints!
        dowel_mat = get_or_create_wood_material(
            bpy, "hard_maple", grain_axis="X", seed_offset=0.88
        )
        for y_st in (-4.35, 4.35):
            for z_off in (-0.42, 0.42):
                for x_pin in (-7.45, 7.45):
                    bpy.ops.mesh.primitive_cylinder_add(
                        radius=in_to_m(0.1875),
                        depth=in_to_m(1.50),
                        location=(
                            in_to_m(x_pin),
                            in_to_m(y_st),
                            base_lift_z + in_to_m(1.45 + z_off - 2.2),
                        ),
                        rotation=(0.0, math.pi * 0.5, 0.0),
                    )
                    pin = bpy.context.active_object
                    pin.name = f"dowel_pin_{x_pin:.1f}_{y_st:.1f}_{z_off:.2f}"
                    pin.data.materials.append(dowel_mat)
                    _link_to_collection(pin, piece_col)

    return {
        "top": [top_obj],
        "runners": [runner_l, runner_r],
        "stretchers": [stretcher_f, stretcher_b],
        "slats": slat_objs_left + slat_objs_right,
        "keys": key_objs_left + key_objs_right,
    }


def _parse_blender_cli() -> argparse.Namespace:
    argv = sys.argv
    extra = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=("all", "model", "render-hero", "render-exploded"),
        default="all",
    )
    parser.add_argument("--samples", type=int, default=48)
    return parser.parse_args(extra)


def main() -> None:
    """Build .blend file and render studio hero + exploded DFA views."""
    args = _parse_blender_cli()
    spec_path = ROOT_DIR / "models" / "splayed_c_table" / "spec.yaml"
    spec = load_piece_spec(spec_path)

    blend_out = ROOT_DIR / "models" / "splayed_c_table" / "splayed_c_table.blend"
    hero_out = ROOT_DIR / "renders" / "splayed_c_table" / "studio_hero.png"
    exploded_out = (
        ROOT_DIR / "renders" / "splayed_c_table" / "exploded_dfa.png"
    )

    if args.mode in ("all", "model", "render-hero"):
        groups = build_splayed_c_table_scene(spec, exploded=False)
        build_studio_environment(
            bpy,
            target_point_m=(0.0, 0.0, in_to_m(13.0)),
            camera_loc_m=(in_to_m(41.0), in_to_m(-48.0), in_to_m(35.5)),
            focal_length_mm=52.0,
            include_floor=True,
        )
        configure_cycles_engine(
            bpy, samples=args.samples, res_x=1280, res_y=960
        )
        blend_out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out.resolve()))
        total_parts = sum(len(v) for v in groups.values())
        print(
            f"[OK] Saved assembled CAD ({total_parts} discrete solid objects) "
            f"-> {blend_out.relative_to(ROOT_DIR)}",
            flush=True,
        )

        if args.mode in ("all", "render-hero"):
            render_to_file(bpy, hero_out)
            print(
                f"[OK] Rendered studio hero -> "
                f"{hero_out.relative_to(ROOT_DIR)}",
                flush=True,
            )

    if args.mode in ("all", "render-exploded"):
        build_splayed_c_table_scene(spec, exploded=True)
        build_studio_environment(
            bpy,
            target_point_m=(0.0, 0.0, in_to_m(18.5)),
            camera_loc_m=(in_to_m(56.0), in_to_m(-66.0), in_to_m(44.0)),
            focal_length_mm=50.0,
            include_floor=True,
        )
        configure_cycles_engine(
            bpy, samples=args.samples, res_x=1280, res_y=960
        )
        render_to_file(bpy, exploded_out)
        print(
            f"[OK] Rendered exploded DFA view -> "
            f"{exploded_out.relative_to(ROOT_DIR)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
