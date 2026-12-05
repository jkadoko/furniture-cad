"""Blender 5.3+ scene setup, custom metadata tagging, and Cycles studio rig."""

import math
from pathlib import Path
from typing import Any

from core.spec import PartSpec

IN_TO_M = 0.0254


def in_to_m(inches: float) -> float:
    """Convert inches to Blender meters."""
    return inches * IN_TO_M


def vec_in_to_m(
    vec_in: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Convert a 3D inch coordinate/size tuple to Blender meters."""
    return (
        vec_in[0] * IN_TO_M,
        vec_in[1] * IN_TO_M,
        vec_in[2] * IN_TO_M,
    )


def reset_clean_scene(bpy_mod: Any) -> Any:
    """Clear all objects/materials in an isolated background Blender run."""
    bpy_mod.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy_mod.context.scene
    scene.unit_settings.system = "IMPERIAL"
    scene.unit_settings.length_unit = "INCHES"
    scene.unit_settings.scale_length = 1.0
    return scene


def configure_cycles_engine(
    bpy_mod: Any,
    samples: int = 192,
    res_x: int = 1920,
    res_y: int = 1440,
) -> None:
    """Configure Cycles renderer with GPU acceleration and OIDN denoising."""
    scene = bpy_mod.context.scene
    try:
        scene.render.engine = "CYCLES"
    except TypeError:
        pass

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100

    cycles = scene.cycles
    cycles.samples = samples
    cycles.use_denoising = True
    if hasattr(cycles, "use_adaptive_sampling"):
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = 0.01

    # Enable discrete GPU compute when available (OPTIX -> CUDA -> HIP).
    # Skip ONEAPI auto-select to avoid multi-minute SYCL kernel compiles on iGPU.
    cycles.device = "CPU"
    cycles_addon = bpy_mod.context.preferences.addons.get("cycles")
    if cycles_addon is not None:
        prefs = cycles_addon.preferences
        for compute_type in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = compute_type
                prefs.get_devices()
            except (TypeError, AttributeError, RuntimeError):
                continue
            gpu_devs = [d for d in prefs.devices if d.type != "CPU"]
            if gpu_devs:
                for dev in prefs.devices:
                    dev.use = True
                cycles.device = "GPU"
                break

    # Use AgX or Filmic high-contrast view transform when available.
    view_prop = scene.view_settings.bl_rna.properties.get("view_transform")
    if view_prop is not None:
        valid_transforms = [
            item.identifier for item in view_prop.enum_items
        ]
        if "AgX" in valid_transforms:
            scene.view_settings.view_transform = "AgX"
        elif "Filmic" in valid_transforms:
            scene.view_settings.view_transform = "Filmic"


def tag_part_metadata(obj: Any, part: PartSpec) -> None:
    """Attach single-source-of-truth BOM custom properties to Blender object."""
    obj["part_id"] = part.part_id
    obj["label"] = part.label
    obj["subassembly"] = part.subassembly
    obj["species"] = part.species
    obj["nominal_stock"] = part.nominal_stock
    obj["grain_axis"] = part.grain_axis
    obj["cut_length_in"] = float(part.length_in)
    obj["cut_width_in"] = float(part.width_in)
    obj["cut_thickness_in"] = float(part.thickness_in)
    obj["quantity"] = int(part.quantity)


def add_edge_bevel(bpy_mod: Any, obj: Any, bevel_in: float = 0.0625) -> None:
    """Apply realistic router/sandpaper edge break modifier to solid part."""
    if bevel_in <= 0.0:
        return
    mod = obj.modifiers.new(name="RouterEdgeBreak", type="BEVEL")
    mod.width = in_to_m(bevel_in)
    mod.segments = 3
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)
    if hasattr(mod, "harden_normals"):
        mod.harden_normals = True


def build_studio_environment(
    bpy_mod: Any,
    target_point_m: tuple[float, float, float] = (0.0, 0.0, 0.32),
    camera_loc_m: tuple[float, float, float] = (1.18, -1.42, 0.96),
    focal_length_mm: float = 52.0,
    include_floor: bool = True,
    scale_factor: float = 1.0,
    backdrop_color: tuple[float, float, float, float] = (
        0.76,
        0.74,
        0.71,
        1.0,
    ),
) -> Any:
    """Create warm architectural studio lighting, backdrop, and camera."""
    scene = bpy_mod.context.scene
    studio_col = bpy_mod.data.collections.new("Studio_Rig")
    scene.collection.children.link(studio_col)

    def _link_only_to_studio(obj: Any) -> None:
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        studio_col.objects.link(obj)

    # World ambient lighting.
    world = bpy_mod.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg_node = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg_node.inputs["Color"].default_value = (0.72, 0.70, 0.67, 1.0)
    bg_node.inputs["Strength"].default_value = 0.35

    # Studio seamless curved cyclorama backdrop (no horizon seam).
    if include_floor:
        import bmesh as _bm

        bm = _bm.new()
        half_w = 5.5 * scale_factor
        front_y = -4.5 * scale_factor
        curve_start_y = 1.6 * scale_factor
        radius = 1.6 * scale_factor
        wall_top_z = 4.2 * scale_factor

        profile_yz: list[tuple[float, float]] = [(front_y, 0.0), (curve_start_y, 0.0)]
        for step in range(1, 13):
            ang = -math.pi * 0.5 + (math.pi * 0.5) * (step / 12.0)
            yy = curve_start_y + radius * math.cos(ang)
            zz = radius + radius * math.sin(ang)
            profile_yz.append((yy, zz))
        profile_yz.append((curve_start_y + radius, wall_top_z))

        rows = []
        for yy, zz in profile_yz:
            v_left = bm.verts.new((-half_w, yy, zz))
            v_right = bm.verts.new((half_w, yy, zz))
            rows.append((v_left, v_right))
        for idx in range(len(rows) - 1):
            l0, r0 = rows[idx]
            l1, r1 = rows[idx + 1]
            f = bm.faces.new((l0, r0, r1, l1))
            f.smooth = True

        cyc_mesh = bpy_mod.data.meshes.new("Studio_Cyclorama_Mesh")
        bm.to_mesh(cyc_mesh)
        bm.free()
        floor = bpy_mod.data.objects.new("Studio_Cyclorama", cyc_mesh)
        _link_only_to_studio(floor)

        # Rotate cyclorama around Z so diagonal camera sees smooth wall.
        cam_angle = math.atan2(camera_loc_m[0], -camera_loc_m[1])
        floor.rotation_euler = (0.0, 0.0, cam_angle)

        floor_mat = bpy_mod.data.materials.new("Studio_Floor_Mat")
        floor_mat.use_nodes = True
        nodes = floor_mat.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = backdrop_color
        bsdf.inputs["Roughness"].default_value = 0.78
        floor.data.materials.append(floor_mat)

    # Target empty for camera and area lights.
    target = bpy_mod.data.objects.new("Studio_Target", None)
    target.location = target_point_m
    studio_col.objects.link(target)

    def _add_tracked_area_light(
        name: str,
        loc: tuple[float, float, float],
        energy: float,
        size: float,
        color: tuple[float, float, float],
    ) -> Any:
        light_data = bpy_mod.data.lights.new(name=name, type="AREA")
        light_data.energy = energy
        light_data.size = size
        light_data.color = color
        light_obj = bpy_mod.data.objects.new(name=name, object_data=light_data)
        light_obj.location = loc
        studio_col.objects.link(light_obj)
        track = light_obj.constraints.new(type="TRACK_TO")
        track.target = target
        track.track_axis = "TRACK_NEGATIVE_Z"
        track.up_axis = "UP_Y"
        return light_obj

    s2 = scale_factor * scale_factor
    _add_tracked_area_light(
        "Key_Softbox",
        loc=(-1.35 * scale_factor, -1.55 * scale_factor, 1.85 * scale_factor),
        energy=135.0 * s2,
        size=1.4 * scale_factor,
        color=(1.0, 0.96, 0.91),
    )
    _add_tracked_area_light(
        "Fill_Softbox",
        loc=(1.75 * scale_factor, -1.10 * scale_factor, 1.30 * scale_factor),
        energy=55.0 * s2,
        size=1.8 * scale_factor,
        color=(0.93, 0.96, 1.0),
    )
    _add_tracked_area_light(
        "Rim_Backlight",
        loc=(0.25 * scale_factor, 1.65 * scale_factor, 1.75 * scale_factor),
        energy=85.0 * s2,
        size=1.1 * scale_factor,
        color=(1.0, 0.98, 0.94),
    )

    cam_data = bpy_mod.data.cameras.new("Studio_Camera")
    cam_data.lens = focal_length_mm
    cam_obj = bpy_mod.data.objects.new("Studio_Camera", cam_data)
    cam_obj.location = camera_loc_m
    studio_col.objects.link(cam_obj)
    cam_track = cam_obj.constraints.new(type="TRACK_TO")
    cam_track.target = target
    cam_track.track_axis = "TRACK_NEGATIVE_Z"
    cam_track.up_axis = "UP_Y"
    scene.camera = cam_obj
    return studio_col


def render_to_file(bpy_mod: Any, output_path: Path) -> None:
    """Render active scene camera to PNG file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy_mod.context.scene
    scene.render.filepath = str(output_path.resolve())
    bpy_mod.ops.render.render(write_still=True)
