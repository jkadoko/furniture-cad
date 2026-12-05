"""Parametric Blender 5.3 CAD & Cycles generator for dining table Piece #2."""

import argparse
import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy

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
    get_or_create_metal_material,
    get_or_create_wood_material,
)

NUM_TIERS = 14
TIER_Z0_IN = 0.125
TIER_PITCH_IN = 1.973
LOUVER_THICK_Z_IN = 1.000
LOUVER_DEPTH_IN = 1.500
DADO_DEPTH_IN = 0.250


def _link_to_collection(obj: Any, collection: Any) -> None:
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    collection.objects.link(obj)


def _create_box_board(
    name: str,
    dims_xyz_in: tuple[float, float, float],
    location_in: tuple[float, float, float],
    collection: Any,
) -> Any:
    """Create a rectangular solid board centered at location_in."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(
        bm,
        verts=bm.verts,
        vec=(
            in_to_m(dims_xyz_in[0]),
            in_to_m(dims_xyz_in[1]),
            in_to_m(dims_xyz_in[2]),
        ),
    )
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


def _create_mitered_frame_member(
    name: str,
    quad_xy_in: list[tuple[float, float]],
    z_bottom_in: float,
    thick_z_in: float,
    collection: Any,
) -> Any:
    """Extrude a 45°-mitered horizontal frame trapezoid in Z."""
    bm = bmesh.new()
    cx = sum(pt[0] for pt in quad_xy_in) * 0.25
    cy = sum(pt[1] for pt in quad_xy_in) * 0.25
    cz = z_bottom_in + thick_z_in * 0.5

    z0 = in_to_m(-thick_z_in * 0.5)
    z1 = in_to_m(thick_z_in * 0.5)
    verts_bot = [
        bm.verts.new((in_to_m(px - cx), in_to_m(py - cy), z0))
        for px, py in quad_xy_in
    ]
    face_bot = bm.faces.new(verts_bot)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face_bot])
    verts_top = [
        ele for ele in ext["geom"] if isinstance(ele, bmesh.types.BMVert)
    ]
    bmesh.ops.translate(bm, verts=verts_top, vec=(0.0, 0.0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (in_to_m(cx), in_to_m(cy), in_to_m(cz))
    _link_to_collection(obj, collection)
    return obj


def _create_dadoed_core_wall(
    name: str,
    wall_width_in: float,
    wall_height_in: float,
    wall_thick_in: float,
    axis: str,
    outward_sign: float,
    location_in: tuple[float, float, float],
    collection: Any,
) -> Any:
    """Create a 3/4\" core wall with 14 pre-cut 1/4\" horizontal dadoes."""
    bm = bmesh.new()
    half_t = wall_thick_in * 0.5
    inner_coord = -outward_sign * half_t
    outer_coord = outward_sign * half_t
    dado_floor = outward_sign * (half_t - DADO_DEPTH_IN)

    # Build 2D profile (cross_coord, z_in) from Z = 0 up to wall_height_in.
    profile_tz: list[tuple[float, float]] = [
        (inner_coord, 0.0),
        (outer_coord, 0.0),
    ]
    for tier in range(NUM_TIERS):
        z_bot = TIER_Z0_IN + tier * TIER_PITCH_IN - 0.005
        z_top = z_bot + LOUVER_THICK_Z_IN + 0.010
        profile_tz.extend(
            [
                (outer_coord, z_bot),
                (dado_floor, z_bot),
                (dado_floor, z_top),
                (outer_coord, z_top),
            ]
        )
    profile_tz.extend(
        [
            (outer_coord, wall_height_in),
            (inner_coord, wall_height_in),
        ]
    )

    hw = in_to_m(wall_width_in * 0.5)
    hz_mid = wall_height_in * 0.5
    if axis == "Y":
        # Wide side wall spanning Y, thickness along X.
        verts_a = [
            bm.verts.new((in_to_m(tx), -hw, in_to_m(zz - hz_mid)))
            for tx, zz in profile_tz
        ]
        extrude_vec = (0.0, 2.0 * hw, 0.0)
    else:
        # Narrow end wall spanning X, thickness along Y.
        verts_a = [
            bm.verts.new((-hw, in_to_m(ty), in_to_m(zz - hz_mid)))
            for ty, zz in profile_tz
        ]
        extrude_vec = (2.0 * hw, 0.0, 0.0)

    face_a = bm.faces.new(verts_a)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face_a])
    moved = [
        ele for ele in ext["geom"] if isinstance(ele, bmesh.types.BMVert)
    ]
    bmesh.ops.translate(bm, verts=moved, vec=extrude_vec)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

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


def build_dining_table_scene(
    spec: PieceSpec,
    exploded: bool = False,
) -> dict[str, list[Any]]:
    """Construct all discrete planks, rims, cores, and 112 mitered louvers."""
    reset_clean_scene(bpy)
    piece_col = bpy.data.collections.new(spec.slug)
    bpy.context.scene.collection.children.link(piece_col)

    part_lookup = {p.part_id: p for p in spec.parts}

    mat_rim_y = get_or_create_wood_material(
        bpy, "smoked_walnut", grain_axis="Y", seed_offset=0.41
    )
    mat_core_z = get_or_create_wood_material(
        bpy, "ebonized_walnut_ply", grain_axis="Z", seed_offset=0.19
    )
    mat_core_y = get_or_create_wood_material(
        bpy, "ebonized_walnut_ply", grain_axis="Y", seed_offset=0.53
    )

    # 1. Six Solid 5/4 Smoked Walnut Tabletop Planks (84" x 6.667" x 1.0").
    plank_w = 40.0 / 6.0
    planks: list[Any] = []
    for idx in range(6):
        yc = -20.0 + (idx + 0.5) * plank_w
        plank = _create_box_board(
            name=f"top_plank_{idx + 1}",
            dims_xyz_in=(84.0, plank_w - 0.008, 1.0),
            location_in=(0.0, yc, 29.5),
            collection=piece_col,
        )
        p_mat = get_or_create_wood_material(
            bpy, "smoked_walnut", grain_axis="X", seed_offset=0.17 * (idx + 1)
        )
        plank.data.materials.append(p_mat)
        tag_part_metadata(plank, part_lookup["top_planks"])
        add_edge_bevel(bpy, plank, bevel_in=0.045)
        planks.append(plank)

    # 2. Four 6/4 Mitered Build-Down Rim Rails (Z = 27.75" .. 29.00").
    rim_w = 3.0
    mat_rim_f = get_or_create_wood_material(
        bpy, "smoked_walnut", grain_axis="X", seed_offset=0.63
    )
    mat_rim_b = get_or_create_wood_material(
        bpy, "smoked_walnut", grain_axis="X", seed_offset=0.81
    )

    rim_front = _create_mitered_frame_member(
        "rim_front",
        quad_xy_in=[
            (-42.0, -20.0),
            (42.0, -20.0),
            (42.0 - rim_w, -20.0 + rim_w),
            (-42.0 + rim_w, -20.0 + rim_w),
        ],
        z_bottom_in=27.75,
        thick_z_in=1.25,
        collection=piece_col,
    )
    rim_front.data.materials.append(mat_rim_f)
    tag_part_metadata(rim_front, part_lookup["rim_long"])
    add_edge_bevel(bpy, rim_front, bevel_in=0.05)

    rim_back = _create_mitered_frame_member(
        "rim_back",
        quad_xy_in=[
            (42.0, 20.0),
            (-42.0, 20.0),
            (-42.0 + rim_w, 20.0 - rim_w),
            (42.0 - rim_w, 20.0 - rim_w),
        ],
        z_bottom_in=27.75,
        thick_z_in=1.25,
        collection=piece_col,
    )
    rim_back.data.materials.append(mat_rim_b)
    tag_part_metadata(rim_back, part_lookup["rim_long"])
    add_edge_bevel(bpy, rim_back, bevel_in=0.05)

    rim_left = _create_mitered_frame_member(
        "rim_left",
        quad_xy_in=[
            (-42.0, 20.0),
            (-42.0, -20.0),
            (-42.0 + rim_w, -20.0 + rim_w),
            (-42.0 + rim_w, 20.0 - rim_w),
        ],
        z_bottom_in=27.75,
        thick_z_in=1.25,
        collection=piece_col,
    )
    rim_left.data.materials.append(mat_rim_y)
    tag_part_metadata(rim_left, part_lookup["rim_end"])
    add_edge_bevel(bpy, rim_left, bevel_in=0.05)

    rim_right = _create_mitered_frame_member(
        "rim_right",
        quad_xy_in=[
            (42.0, -20.0),
            (42.0, 20.0),
            (42.0 - rim_w, 20.0 - rim_w),
            (42.0 - rim_w, -20.0 + rim_w),
        ],
        z_bottom_in=27.75,
        thick_z_in=1.25,
        collection=piece_col,
    )
    rim_right.data.materials.append(mat_rim_y)
    tag_part_metadata(rim_right, part_lookup["rim_end"])
    add_edge_bevel(bpy, rim_right, bevel_in=0.05)

    # 3. Twin Underside Anti-Cupping Battens (X = ±9.5", Z = 28.25"..29.00").
    battens: list[Any] = []
    for xb, tag in ((-9.5, "L"), (9.5, "R")):
        batten = _create_box_board(
            f"stiffener_batten_{tag}",
            dims_xyz_in=(3.0, 33.5, 0.75),
            location_in=(xb, 0.0, 28.625),
            collection=piece_col,
        )
        batten.data.materials.append(mat_rim_y)
        tag_part_metadata(batten, part_lookup["stiffener_battens"])
        add_edge_bevel(bpy, batten, bevel_in=0.04)
        battens.append(batten)

    # 4. Twin 14-Tier Louvered Pedestal Columns (X = -24.5" and +24.5").
    ped_objs: dict[str, list[Any]] = {
        "L_all": [],
        "L_top_flange": [],
        "R_core": [],
        "R_top_flange": [],
        "R_louvers_front": [],
        "R_louvers_back": [],
        "R_louvers_outer": [],
        "R_louvers_inner": [],
    }

    for ped_x, ptag in ((-24.5, "L"), (24.5, "R")):
        # Structural dadoed 3/4" core box: outer 9.5" (X) x 21.5" (Y) x 27.75".
        wall_w_l = _create_dadoed_core_wall(
            f"core_{ptag}_west",
            wall_width_in=21.5,
            wall_height_in=27.75,
            wall_thick_in=0.75,
            axis="Y",
            outward_sign=-1.0,
            location_in=(ped_x - 4.375, 0.0, 13.875),
            collection=piece_col,
        )
        wall_w_r = _create_dadoed_core_wall(
            f"core_{ptag}_east",
            wall_width_in=21.5,
            wall_height_in=27.75,
            wall_thick_in=0.75,
            axis="Y",
            outward_sign=1.0,
            location_in=(ped_x + 4.375, 0.0, 13.875),
            collection=piece_col,
        )
        wall_n_f = _create_dadoed_core_wall(
            f"core_{ptag}_front",
            wall_width_in=8.0,
            wall_height_in=27.75,
            wall_thick_in=0.75,
            axis="X",
            outward_sign=-1.0,
            location_in=(ped_x, -10.375, 13.875),
            collection=piece_col,
        )
        wall_n_b = _create_dadoed_core_wall(
            f"core_{ptag}_back",
            wall_width_in=8.0,
            wall_height_in=27.75,
            wall_thick_in=0.75,
            axis="X",
            outward_sign=1.0,
            location_in=(ped_x, 10.375, 13.875),
            collection=piece_col,
        )
        for cw in (wall_w_l, wall_w_r):
            cw.data.materials.append(mat_core_z)
            tag_part_metadata(cw, part_lookup["core_side_panels"])
        for ew in (wall_n_f, wall_n_b):
            ew.data.materials.append(mat_core_z)
            tag_part_metadata(ew, part_lookup["core_end_panels"])

        flange_top = _create_box_board(
            f"flange_top_{ptag}",
            dims_xyz_in=(8.0, 20.0, 0.75),
            location_in=(ped_x, 0.0, 27.375),
            collection=piece_col,
        )
        flange_bot = _create_box_board(
            f"flange_plinth_{ptag}",
            dims_xyz_in=(8.0, 20.0, 0.75),
            location_in=(ped_x, 0.0, 0.50),
            collection=piece_col,
        )
        for fl in (flange_top, flange_bot):
            fl.data.materials.append(mat_core_y)
            tag_part_metadata(fl, part_lookup["core_flange_plates"])

        if ptag == "L":
            ped_objs["L_all"].extend(
                [wall_w_l, wall_w_r, wall_n_f, wall_n_b, flange_bot]
            )
            ped_objs["L_top_flange"].append(flange_top)
        else:
            ped_objs["R_core"].extend(
                [wall_w_l, wall_w_r, wall_n_f, wall_n_b, flange_bot]
            )
            ped_objs["R_top_flange"].append(flange_top)

        # 14 Mitered Horizontal Louver Rings (outer 12" x 24", depth 1.50").
        ox0, ox1 = ped_x - 6.0, ped_x + 6.0
        ix0, ix1 = ped_x - 4.5, ped_x + 4.5
        oy0, oy1 = -12.0, 12.0
        iy0, iy1 = -10.5, 10.5

        for tier in range(NUM_TIERS):
            z_bot = TIER_Z0_IN + tier * TIER_PITCH_IN
            mat_lv_x = get_or_create_wood_material(
                bpy,
                "smoked_walnut",
                grain_axis="X",
                seed_offset=0.09 * (tier + 1) + (0.04 if ptag == "R" else 0.0),
            )
            mat_lv_y = get_or_create_wood_material(
                bpy,
                "smoked_walnut",
                grain_axis="Y",
                seed_offset=0.11 * (tier + 1) + (0.05 if ptag == "R" else 0.0),
            )

            lv_front = _create_mitered_frame_member(
                f"lv_{ptag}_{tier + 1:02d}_front",
                quad_xy_in=[(ox0, oy0), (ox1, oy0), (ix1, iy0), (ix0, iy0)],
                z_bottom_in=z_bot,
                thick_z_in=LOUVER_THICK_Z_IN,
                collection=piece_col,
            )
            lv_back = _create_mitered_frame_member(
                f"lv_{ptag}_{tier + 1:02d}_back",
                quad_xy_in=[(ox1, oy1), (ox0, oy1), (ix0, iy1), (ix1, iy1)],
                z_bottom_in=z_bot,
                thick_z_in=LOUVER_THICK_Z_IN,
                collection=piece_col,
            )
            lv_west = _create_mitered_frame_member(
                f"lv_{ptag}_{tier + 1:02d}_west",
                quad_xy_in=[(ox0, oy1), (ox0, oy0), (ix0, iy0), (ix0, iy1)],
                z_bottom_in=z_bot,
                thick_z_in=LOUVER_THICK_Z_IN,
                collection=piece_col,
            )
            lv_east = _create_mitered_frame_member(
                f"lv_{ptag}_{tier + 1:02d}_east",
                quad_xy_in=[(ox1, oy0), (ox1, oy1), (ix1, iy1), (ix1, iy0)],
                z_bottom_in=z_bot,
                thick_z_in=LOUVER_THICK_Z_IN,
                collection=piece_col,
            )

            for short_lv in (lv_front, lv_back):
                short_lv.data.materials.append(mat_lv_x)
                tag_part_metadata(short_lv, part_lookup["louver_short"])
                add_edge_bevel(bpy, short_lv, bevel_in=0.035)
            for long_lv in (lv_west, lv_east):
                long_lv.data.materials.append(mat_lv_y)
                tag_part_metadata(long_lv, part_lookup["louver_long"])
                add_edge_bevel(bpy, long_lv, bevel_in=0.035)

            if ptag == "L":
                ped_objs["L_all"].extend([lv_front, lv_back, lv_west, lv_east])
            else:
                ped_objs["R_louvers_front"].append(lv_front)
                ped_objs["R_louvers_back"].append(lv_back)
                ped_objs["R_louvers_outer"].append(lv_east)
                ped_objs["R_louvers_inner"].append(lv_west)

    if exploded:
        # 1. Lift & fan the 6 solid planks to show 3/8" dowel registration.
        dowel_mat = get_or_create_wood_material(
            bpy, "hard_maple", grain_axis="Y", seed_offset=0.33
        )
        for idx, plank in enumerate(planks):
            spread_y = (idx - 2.5) * 1.35
            plank.location.y += in_to_m(spread_y)
            plank.location.z += in_to_m(18.0)

        for seam_idx in range(5):
            y_seam = -20.0 + (seam_idx + 1) * plank_w + (seam_idx - 2.0) * 1.35
            for x_pin in (-30.0, -10.0, 10.0, 30.0):
                bpy.ops.mesh.primitive_cylinder_add(
                    radius=in_to_m(0.1875),
                    depth=in_to_m(1.50),
                    location=(
                        in_to_m(x_pin),
                        in_to_m(y_seam),
                        in_to_m(29.5 + 18.0),
                    ),
                    rotation=(math.pi * 0.5, 0.0, 0.0),
                )
                pin = bpy.context.active_object
                pin.data.materials.append(dowel_mat)
                _link_to_collection(pin, piece_col)

        # 2. Explode 6/4 mitered build-down perimeter rim + 4/4 battens.
        rim_front.location.y += in_to_m(-3.5)
        rim_front.location.z += in_to_m(10.5)
        rim_back.location.y += in_to_m(3.5)
        rim_back.location.z += in_to_m(10.5)
        rim_left.location.x += in_to_m(-3.5)
        rim_left.location.z += in_to_m(10.5)
        rim_right.location.x += in_to_m(3.5)
        rim_right.location.z += in_to_m(10.5)
        for batten in battens:
            batten.location.z += in_to_m(8.0)

        # 3. Lift upper knockdown flanges + render 8 steel/brass 1/4"-20 bolts.
        brass_mat = get_or_create_metal_material(
            bpy,
            name="Brass_Hardware",
            base_rgb=(0.78, 0.58, 0.22, 1.0),
        )
        for fl in ped_objs["L_top_flange"] + ped_objs["R_top_flange"]:
            fl.location.z += in_to_m(4.2)

        for ped_x in (-24.5, 24.5):
            for bx in (-2.6, 2.6):
                for by in (-7.5, 7.5):
                    bpy.ops.mesh.primitive_cylinder_add(
                        radius=in_to_m(0.22),
                        depth=in_to_m(1.75),
                        location=(
                            in_to_m(ped_x + bx),
                            in_to_m(by),
                            in_to_m(27.4 + 6.4),
                        ),
                    )
                    bolt = bpy.context.active_object
                    bolt.data.materials.append(brass_mat)
                    _link_to_collection(bolt, piece_col)

        # 4. Radially explode Right Pedestal louvers to reveal 14 core dadoes!
        for lv in ped_objs["R_louvers_front"]:
            lv.location.y += in_to_m(-8.5)
        for lv in ped_objs["R_louvers_back"]:
            lv.location.y += in_to_m(8.5)
        for lv in ped_objs["R_louvers_outer"]:
            lv.location.x += in_to_m(9.0)
        for lv in ped_objs["R_louvers_inner"]:
            lv.location.x += in_to_m(-7.5)

    return {
        "planks": planks,
        "rim": [rim_front, rim_back, rim_left, rim_right],
        "battens": battens,
        "pedestals": (
            ped_objs["L_all"]
            + ped_objs["L_top_flange"]
            + ped_objs["R_core"]
            + ped_objs["R_top_flange"]
            + ped_objs["R_louvers_front"]
            + ped_objs["R_louvers_back"]
            + ped_objs["R_louvers_outer"]
            + ped_objs["R_louvers_inner"]
        ),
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
    parser.add_argument("--samples", type=int, default=36)
    return parser.parse_args(extra)


def main() -> None:
    """Build .blend file and render studio hero + exploded DFA views."""
    args = _parse_blender_cli()
    slug = "slatted_pedestal_dining_table"
    spec_path = ROOT_DIR / "models" / slug / "spec.yaml"
    spec = load_piece_spec(spec_path)

    blend_out = ROOT_DIR / "models" / slug / f"{slug}.blend"
    hero_out = ROOT_DIR / "renders" / slug / "studio_hero.png"
    exploded_out = ROOT_DIR / "renders" / slug / "exploded_dfa.png"

    if args.mode in ("all", "model", "render-hero"):
        groups = build_dining_table_scene(spec, exploded=False)
        build_studio_environment(
            bpy,
            target_point_m=(0.0, 0.0, in_to_m(15.0)),
            camera_loc_m=(in_to_m(-86.0), in_to_m(-92.0), in_to_m(47.0)),
            focal_length_mm=44.0,
            include_floor=True,
            scale_factor=2.3,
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
        build_dining_table_scene(spec, exploded=True)
        build_studio_environment(
            bpy,
            target_point_m=(in_to_m(2.5), 0.0, in_to_m(23.0)),
            camera_loc_m=(in_to_m(-108.0), in_to_m(-126.0), in_to_m(66.0)),
            focal_length_mm=43.0,
            include_floor=True,
            scale_factor=2.8,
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
