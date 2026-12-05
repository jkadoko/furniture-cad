"""Parametric Blender 5.3 CAD & Cycles generator for mitered_4door_credenza."""

import argparse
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


def _create_hexahedron_part(
    name: str,
    front_quad_xz_in: list[tuple[float, float]],
    back_quad_xz_in: list[tuple[float, float]],
    y_front_outer_in: float,
    y_front_inner_in: float,
    y_back_in: float,
    inner_indices: tuple[int, int],
    collection: Any,
) -> Any:
    """Build a beveled 45°-mitered face-frame member from front/back quads."""
    bm = bmesh.new()
    all_x = [pt[0] for pt in front_quad_xz_in + back_quad_xz_in]
    all_z = [pt[1] for pt in front_quad_xz_in + back_quad_xz_in]
    cx = sum(all_x) / len(all_x)
    cz = sum(all_z) / len(all_z)
    cy = 0.5 * (y_front_outer_in + y_back_in)

    f_verts = []
    for idx, (px, pz) in enumerate(front_quad_xz_in):
        py = y_front_inner_in if idx in inner_indices else y_front_outer_in
        f_verts.append(
            bm.verts.new((in_to_m(px - cx), in_to_m(py - cy), in_to_m(pz - cz)))
        )

    b_verts = [
        bm.verts.new(
            (in_to_m(px - cx), in_to_m(y_back_in - cy), in_to_m(pz - cz))
        )
        for px, pz in back_quad_xz_in
    ]

    bm.faces.new((f_verts[0], f_verts[1], f_verts[2], f_verts[3]))
    bm.faces.new((b_verts[3], b_verts[2], b_verts[1], b_verts[0]))
    for idx in range(4):
        nxt = (idx + 1) % 4
        bm.faces.new((f_verts[idx], f_verts[nxt], b_verts[nxt], b_verts[idx]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (in_to_m(cx), in_to_m(cy), in_to_m(cz))
    _link_to_collection(obj, collection)
    return obj


def _create_open_frame_pull(
    name: str,
    door_cx_in: float,
    door_front_y_in: float,
    door_cz_in: float,
    metal_mat: Any,
    collection: Any,
) -> list[Any]:
    """Build a 3.75\" x 8.50\" rectangular open-frame pull on 4 standoffs."""
    pw = 3.75
    ph = 8.50
    bar = 0.42
    standoff_len = 0.85
    ring_y = door_front_y_in - standoff_len - bar * 0.5
    post_y = door_front_y_in - standoff_len * 0.5

    objs: list[Any] = []
    # Top & bottom horizontal bars.
    for z_sign, tag in ((1.0, "top"), (-1.0, "bot")):
        hbar = _create_box_board(
            f"{name}_{tag}",
            dims_xyz_in=(pw, bar, bar),
            location_in=(
                door_cx_in,
                ring_y,
                door_cz_in + z_sign * (ph * 0.5 - bar * 0.5),
            ),
            collection=collection,
        )
        hbar.data.materials.append(metal_mat)
        add_edge_bevel(bpy, hbar, bevel_in=0.03)
        objs.append(hbar)

    # Left & right vertical bars between horizontal bars.
    for x_sign, tag in ((-1.0, "left"), (1.0, "right")):
        vbar = _create_box_board(
            f"{name}_{tag}",
            dims_xyz_in=(bar, bar, ph - 2.0 * bar),
            location_in=(
                door_cx_in + x_sign * (pw * 0.5 - bar * 0.5),
                ring_y,
                door_cz_in,
            ),
            collection=collection,
        )
        vbar.data.materials.append(metal_mat)
        add_edge_bevel(bpy, vbar, bevel_in=0.03)
        objs.append(vbar)

    # 4 corner standoff posts back to the door surface.
    for x_sign in (-1.0, 1.0):
        for z_sign in (-1.0, 1.0):
            post = _create_box_board(
                f"{name}_post_{x_sign:+.0f}_{z_sign:+.0f}",
                dims_xyz_in=(0.36, standoff_len, 0.36),
                location_in=(
                    door_cx_in + x_sign * (pw * 0.5 - bar * 0.5),
                    post_y,
                    door_cz_in + z_sign * (ph * 0.5 - bar * 0.5),
                ),
                collection=collection,
            )
            post.data.materials.append(metal_mat)
            add_edge_bevel(bpy, post, bevel_in=0.02)
            objs.append(post)

    return objs


def build_credenza_scene(
    spec: PieceSpec,
    exploded: bool = False,
) -> dict[str, list[Any]]:
    """Construct all discrete ash frame, carcass, door, and hardware parts."""
    reset_clean_scene(bpy)
    piece_col = bpy.data.collections.new(spec.slug)
    bpy.context.scene.collection.children.link(piece_col)

    part_lookup = {p.part_id: p for p in spec.parts}

    mat_ash_x = get_or_create_wood_material(
        bpy, "whitewashed_ash", grain_axis="X", seed_offset=0.14
    )
    mat_ash_y = get_or_create_wood_material(
        bpy, "whitewashed_ash", grain_axis="Y", seed_offset=0.38
    )
    mat_ash_z_l = get_or_create_wood_material(
        bpy, "whitewashed_ash", grain_axis="Z", seed_offset=0.52
    )
    mat_ash_z_r = get_or_create_wood_material(
        bpy, "whitewashed_ash", grain_axis="Z", seed_offset=0.79
    )
    mat_nickel = get_or_create_metal_material(
        bpy,
        name="Brushed_Satin_Nickel",
        base_rgb=(0.62, 0.63, 0.65, 1.0),
    )

    # 1. Beveled Mitered Picture-Frame Front (Y = -9.0" .. -8.0").
    # Top rail: outer (-34..+34, Z=34), inner beveled (-31.75..+31.75, Z=31.75).
    face_top = _create_hexahedron_part(
        "face_top_rail",
        front_quad_xz_in=[
            (-34.0, 34.0),
            (34.0, 34.0),
            (31.75, 31.75),
            (-31.75, 31.75),
        ],
        back_quad_xz_in=[
            (-34.0, 34.0),
            (34.0, 34.0),
            (31.75, 31.75),
            (-31.75, 31.75),
        ],
        y_front_outer_in=-9.00,
        y_front_inner_in=-8.72,
        y_back_in=-8.00,
        inner_indices=(2, 3),
        collection=piece_col,
    )
    face_top.data.materials.append(mat_ash_x)
    tag_part_metadata(face_top, part_lookup["face_top_rail"])
    add_edge_bevel(bpy, face_top, bevel_in=0.04)

    face_stile_l = _create_hexahedron_part(
        "face_stile_left",
        front_quad_xz_in=[
            (-34.0, 0.0),
            (-31.75, 0.0),
            (-31.75, 31.75),
            (-34.0, 34.0),
        ],
        back_quad_xz_in=[
            (-34.0, 0.0),
            (-31.75, 0.0),
            (-31.75, 31.75),
            (-34.0, 34.0),
        ],
        y_front_outer_in=-9.00,
        y_front_inner_in=-8.72,
        y_back_in=-8.00,
        inner_indices=(1, 2),
        collection=piece_col,
    )
    face_stile_l.data.materials.append(mat_ash_z_l)
    tag_part_metadata(face_stile_l, part_lookup["face_leg_stiles"])
    add_edge_bevel(bpy, face_stile_l, bevel_in=0.04)

    face_stile_r = _create_hexahedron_part(
        "face_stile_right",
        front_quad_xz_in=[
            (31.75, 0.0),
            (34.0, 0.0),
            (34.0, 34.0),
            (31.75, 31.75),
        ],
        back_quad_xz_in=[
            (31.75, 0.0),
            (34.0, 0.0),
            (34.0, 34.0),
            (31.75, 31.75),
        ],
        y_front_outer_in=-9.00,
        y_front_inner_in=-8.72,
        y_back_in=-8.00,
        inner_indices=(0, 3),
        collection=piece_col,
    )
    face_stile_r.data.materials.append(mat_ash_z_r)
    tag_part_metadata(face_stile_r, part_lookup["face_leg_stiles"])
    add_edge_bevel(bpy, face_stile_r, bevel_in=0.04)

    face_bot = _create_box_board(
        "face_bottom_rail",
        dims_xyz_in=(63.5, 1.0, 1.5),
        location_in=(0.0, -8.35, 4.00),
        collection=piece_col,
    )
    face_bot.data.materials.append(mat_ash_x)
    tag_part_metadata(face_bot, part_lookup["face_bottom_rail"])
    add_edge_bevel(bpy, face_bot, bevel_in=0.04)

    # 2. Top Perimeter Frame + Side Frames + Rear 8/4 Leg Posts.
    top_rear = _create_box_board(
        "top_frame_rear",
        dims_xyz_in=(63.5, 2.0, 1.0),
        location_in=(0.0, 8.0, 33.5),
        collection=piece_col,
    )
    top_rear.data.materials.append(mat_ash_x)
    tag_part_metadata(top_rear, part_lookup["top_frame_rear"])
    add_edge_bevel(bpy, top_rear, bevel_in=0.04)

    top_end_l = _create_box_board(
        "top_frame_end_left",
        dims_xyz_in=(2.25, 17.0, 1.0),
        location_in=(-32.875, 0.5, 33.5),
        collection=piece_col,
    )
    top_end_r = _create_box_board(
        "top_frame_end_right",
        dims_xyz_in=(2.25, 17.0, 1.0),
        location_in=(32.875, 0.5, 33.5),
        collection=piece_col,
    )
    for te in (top_end_l, top_end_r):
        te.data.materials.append(mat_ash_y)
        tag_part_metadata(te, part_lookup["top_frame_ends"])
        add_edge_bevel(bpy, te, bevel_in=0.04)

    rear_post_l = _create_box_board(
        "rear_post_left",
        dims_xyz_in=(1.75, 2.0, 33.0),
        location_in=(-33.125, 8.0, 16.5),
        collection=piece_col,
    )
    rear_post_r = _create_box_board(
        "rear_post_right",
        dims_xyz_in=(1.75, 2.0, 33.0),
        location_in=(33.125, 8.0, 16.5),
        collection=piece_col,
    )
    rear_post_l.data.materials.append(mat_ash_z_l)
    rear_post_r.data.materials.append(mat_ash_z_r)
    for rp in (rear_post_l, rear_post_r):
        tag_part_metadata(rp, part_lookup["rear_leg_posts"])
        add_edge_bevel(bpy, rp, bevel_in=0.04)

    side_rails_l: list[Any] = []
    side_rails_r: list[Any] = []
    for x_sign, tag, bucket in (
        (-1.0, "left", side_rails_l),
        (1.0, "right", side_rails_r),
    ):
        sr_top = _create_box_board(
            f"side_rail_upper_{tag}",
            dims_xyz_in=(1.0, 15.0, 1.75),
            location_in=(x_sign * 33.5, -0.5, 32.125),
            collection=piece_col,
        )
        sr_bot = _create_box_board(
            f"side_rail_lower_{tag}",
            dims_xyz_in=(1.0, 15.0, 1.50),
            location_in=(x_sign * 33.5, -0.5, 4.00),
            collection=piece_col,
        )
        for sr in (sr_top, sr_bot):
            sr.data.materials.append(mat_ash_y)
            tag_part_metadata(sr, part_lookup["side_frame_rails"])
            add_edge_bevel(bpy, sr, bevel_in=0.04)
            bucket.append(sr)

    # 3. Structural Inner 3/4" Plywood Carcass + Recessed Top/End Panels.
    deck_top = _create_box_board(
        "carcass_top_deck",
        dims_xyz_in=(63.5, 15.0, 0.75),
        location_in=(0.0, -0.5, 33.4375),
        collection=piece_col,
    )
    deck_bot = _create_box_board(
        "carcass_bottom_deck",
        dims_xyz_in=(64.5, 16.25, 0.75),
        location_in=(0.0, 0.125, 5.125),
        collection=piece_col,
    )
    for dk in (deck_top, deck_bot):
        dk.data.materials.append(mat_ash_x)
        tag_part_metadata(dk, part_lookup["carcass_decks"])
        add_edge_bevel(bpy, dk, bevel_in=0.025)

    end_panel_l = _create_box_board(
        "carcass_end_left",
        dims_xyz_in=(0.75, 15.5, 27.0),
        location_in=(-33.4375, -0.25, 18.25),
        collection=piece_col,
    )
    end_panel_r = _create_box_board(
        "carcass_end_right",
        dims_xyz_in=(0.75, 15.5, 27.0),
        location_in=(33.4375, -0.25, 18.25),
        collection=piece_col,
    )
    end_panel_l.data.materials.append(mat_ash_z_l)
    end_panel_r.data.materials.append(mat_ash_z_r)
    for ep in (end_panel_l, end_panel_r):
        tag_part_metadata(ep, part_lookup["carcass_end_panels"])
        add_edge_bevel(bpy, ep, bevel_in=0.025)

    divider = _create_box_board(
        "center_divider",
        dims_xyz_in=(0.75, 15.75, 27.5),
        location_in=(0.0, 0.0, 19.25),
        collection=piece_col,
    )
    divider.data.materials.append(mat_ash_z_l)
    tag_part_metadata(divider, part_lookup["center_divider"])

    shelf_l = _create_box_board(
        "shelf_left_bay",
        dims_xyz_in=(31.125, 14.75, 0.75),
        location_in=(-16.2, -0.25, 18.25),
        collection=piece_col,
    )
    shelf_r = _create_box_board(
        "shelf_right_bay",
        dims_xyz_in=(31.125, 14.75, 0.75),
        location_in=(16.2, -0.25, 18.25),
        collection=piece_col,
    )
    for sh in (shelf_l, shelf_r):
        sh.data.materials.append(mat_ash_x)
        tag_part_metadata(sh, part_lookup["adjustable_shelves"])
        add_edge_bevel(bpy, sh, bevel_in=0.025)

    back_panel = _create_box_board(
        "squaring_back_panel",
        dims_xyz_in=(64.5, 0.25, 28.5),
        location_in=(0.0, 8.625, 19.0),
        collection=piece_col,
    )
    back_panel.data.materials.append(mat_ash_x)
    tag_part_metadata(back_panel, part_lookup["squaring_back_panel"])

    # 4. Four Flush-Inset Vertical-Grain Doors + 8 Euro Hinges + 4 Frame Pulls.
    # Door opening: X in [-31.75, +31.75] = 63.50"; Z in [4.75, 31.75] = 27.00".
    reveal = 0.10
    door_w = (63.50 - 5.0 * reveal) / 4.0
    door_h = 27.00 - 2.0 * reveal
    door_cz = 4.75 + reveal + door_h * 0.5
    door_front_y = -8.78

    doors: list[Any] = []
    pulls: list[Any] = []
    hinges: list[Any] = []

    for idx in range(4):
        dcx = -31.75 + reveal + idx * (door_w + reveal) + door_w * 0.5
        d_mat = get_or_create_wood_material(
            bpy,
            "whitewashed_ash",
            grain_axis="Z",
            seed_offset=0.23 * (idx + 1),
        )
        door = _create_box_board(
            f"inset_door_{idx + 1}",
            dims_xyz_in=(door_w, 0.75, door_h),
            location_in=(dcx, door_front_y + 0.375, door_cz),
            collection=piece_col,
        )
        door.data.materials.append(d_mat)
        tag_part_metadata(door, part_lookup["inset_doors"])
        add_edge_bevel(bpy, door, bevel_in=0.04)
        doors.append(door)

        pull_parts = _create_open_frame_pull(
            name=f"pull_door_{idx + 1}",
            door_cx_in=dcx,
            door_front_y_in=door_front_y,
            door_cz_in=door_cz,
            metal_mat=mat_nickel,
            collection=piece_col,
        )
        pulls.extend(pull_parts)

        # Two 35mm concealed Euro hinges per door on outer/divider stiles.
        hinge_side = -1.0 if idx in (0, 2) else 1.0
        hx = dcx + hinge_side * (door_w * 0.5 - 0.85)
        for hz_off, htag in ((-9.5, "bot"), (9.5, "top")):
            hinge = _create_box_board(
                f"euro_hinge_{idx + 1}_{htag}",
                dims_xyz_in=(1.35, 2.10, 1.40),
                location_in=(hx, door_front_y + 1.15, door_cz + hz_off),
                collection=piece_col,
            )
            hinge.data.materials.append(mat_nickel)
            hinges.append(hinge)

    if exploded:
        # 1. Lift top perimeter rim + recessed top deck.
        for tp in (top_rear, top_end_l, top_end_r):
            tp.location.z += in_to_m(8.0)
        deck_top.location.z += in_to_m(4.5)

        # 2. Step rabbeted 1/4" squaring back panel rearward (+Y).
        back_panel.location.y += in_to_m(9.5)

        # 3. Step Left & Right framed side assemblies outward (±X).
        for lp in [end_panel_l, rear_post_l] + side_rails_l:
            lp.location.x += in_to_m(-8.0)
        for rp in [end_panel_r, rear_post_r] + side_rails_r:
            rp.location.x += in_to_m(8.0)

        # 4. Slide interior shelves slightly forward to reveal 2-bay interior.
        for sh in (shelf_l, shelf_r):
            sh.location.y += in_to_m(-4.2)

        # 5. Step splined beveled front face frame forward (-Y) + spline keys.
        face_top.location.y += in_to_m(-9.0)
        face_top.location.z += in_to_m(2.2)
        face_stile_l.location.y += in_to_m(-9.0)
        face_stile_l.location.x += in_to_m(-1.8)
        face_stile_r.location.y += in_to_m(-9.0)
        face_stile_r.location.x += in_to_m(1.8)
        face_bot.location.y += in_to_m(-9.0)
        face_bot.location.z += in_to_m(-1.5)

        # Render two 1/4" ash miter splines at the 45° top corners.
        spline_mat = get_or_create_wood_material(
            bpy, "hard_maple", grain_axis="Z", seed_offset=0.61
        )
        for sx in (-33.0, 33.0):
            sp = _create_box_board(
                f"miter_spline_{sx:+.0f}",
                dims_xyz_in=(1.1, 0.25, 1.1),
                location_in=(sx, -8.5 - 9.0, 33.0 + 1.1),
                collection=piece_col,
            )
            sp.rotation_euler = (0.0, 0.785398, 0.0)
            sp.data.materials.append(spline_mat)

        # 6. Float 8 Euro hinges, 4 doors, and 4 open-frame pulls forward.
        for hg in hinges:
            hg.location.y += in_to_m(-13.0)
        for idx, dr in enumerate(doors):
            dr.location.y += in_to_m(-16.5)
            dr.location.x += in_to_m((idx - 1.5) * 1.4)

        # Each pull has 8 sub-objects per door (4 bars + 4 standoffs).
        for idx in range(4):
            fan_x = (idx - 1.5) * 1.4
            for sub_obj in pulls[idx * 8 : (idx + 1) * 8]:
                sub_obj.location.y += in_to_m(-21.0)
                sub_obj.location.x += in_to_m(fan_x)

    return {
        "face_frame": [face_top, face_stile_l, face_stile_r, face_bot],
        "carcass": [
            top_rear,
            top_end_l,
            top_end_r,
            rear_post_l,
            rear_post_r,
            deck_top,
            deck_bot,
            end_panel_l,
            end_panel_r,
            divider,
            shelf_l,
            shelf_r,
            back_panel,
            *side_rails_l,
            *side_rails_r,
        ],
        "doors": doors,
        "hardware": pulls + hinges,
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
    parser.add_argument("--samples", type=int, default=40)
    return parser.parse_args(extra)


def main() -> None:
    """Build .blend file and render studio hero + exploded DFA views."""
    args = _parse_blender_cli()
    slug = "mitered_4door_credenza"
    spec_path = ROOT_DIR / "models" / slug / "spec.yaml"
    spec = load_piece_spec(spec_path)

    blend_out = ROOT_DIR / "models" / slug / f"{slug}.blend"
    hero_out = ROOT_DIR / "renders" / slug / "studio_hero.png"
    exploded_out = ROOT_DIR / "renders" / slug / "exploded_dfa.png"

    # Warm charcoal-taupe studio backdrop so whitewashed ash & nickel pulls pop!
    dark_gallery_backdrop = (0.28, 0.27, 0.25, 1.0)

    if args.mode in ("all", "model", "render-hero"):
        groups = build_credenza_scene(spec, exploded=False)
        build_studio_environment(
            bpy,
            target_point_m=(0.0, 0.0, in_to_m(17.5)),
            camera_loc_m=(in_to_m(-64.0), in_to_m(-78.0), in_to_m(42.0)),
            focal_length_mm=46.0,
            include_floor=True,
            scale_factor=2.1,
            backdrop_color=dark_gallery_backdrop,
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
        build_credenza_scene(spec, exploded=True)
        build_studio_environment(
            bpy,
            target_point_m=(0.0, in_to_m(-4.0), in_to_m(19.5)),
            camera_loc_m=(in_to_m(-96.0), in_to_m(-118.0), in_to_m(60.0)),
            focal_length_mm=44.0,
            include_floor=True,
            scale_factor=2.6,
            backdrop_color=dark_gallery_backdrop,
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
