"""Grain-axis-aware procedural Cycles PBR materials for Blender 5.3+."""

from typing import Any

SPECIES_PALETTES: dict[str, dict[str, Any]] = {
    "black_walnut": {
        "dark": (0.016, 0.008, 0.004, 1.0),
        "mid": (0.048, 0.023, 0.011, 1.0),
        "light": (0.095, 0.048, 0.022, 1.0),
        "roughness": 0.29,
        "bump_distance": 0.0007,
        "ring_scale": 4.0,
    },
    "smoked_walnut": {
        "dark": (0.010, 0.005, 0.003, 1.0),
        "mid": (0.032, 0.016, 0.008, 1.0),
        "light": (0.068, 0.035, 0.017, 1.0),
        "roughness": 0.26,
        "bump_distance": 0.00065,
        "ring_scale": 4.4,
    },
    "ebonized_walnut_ply": {
        "dark": (0.006, 0.004, 0.003, 1.0),
        "mid": (0.015, 0.009, 0.005, 1.0),
        "light": (0.026, 0.015, 0.009, 1.0),
        "roughness": 0.46,
        "bump_distance": 0.0003,
        "ring_scale": 5.0,
    },
    "hard_maple": {
        "dark": (0.480, 0.330, 0.175, 1.0),
        "mid": (0.680, 0.520, 0.315, 1.0),
        "light": (0.835, 0.690, 0.465, 1.0),
        "roughness": 0.28,
        "bump_distance": 0.00035,
        "ring_scale": 3.6,
    },
    "white_oak": {
        "dark": (0.240, 0.165, 0.095, 1.0),
        "mid": (0.395, 0.285, 0.175, 1.0),
        "light": (0.510, 0.385, 0.245, 1.0),
        "roughness": 0.36,
        "bump_distance": 0.0008,
        "ring_scale": 6.5,
    },
    "whitewashed_ash": {
        "dark": (0.360, 0.342, 0.315, 1.0),
        "mid": (0.585, 0.568, 0.538, 1.0),
        "light": (0.765, 0.752, 0.725, 1.0),
        "roughness": 0.36,
        "bump_distance": 0.00085,
        "ring_scale": 5.8,
    },
}


def _grain_scale_vector(grain_axis: str) -> tuple[float, float, float]:
    """Return local-object UV/3D scale stretching fibers along grain_axis."""
    if grain_axis == "X":
        return (1.6, 26.0, 32.0)
    if grain_axis == "Y":
        return (26.0, 1.6, 32.0)
    return (26.0, 32.0, 1.6)


def get_or_create_wood_material(
    bpy_mod: Any,
    species: str,
    grain_axis: str = "X",
    seed_offset: float = 0.0,
) -> Any:
    """Create a procedural Cycles wood shader aligned to grain_axis."""
    palette = SPECIES_PALETTES.get(species, SPECIES_PALETTES["black_walnut"])
    mat_name = f"Wood_{species}_{grain_axis}_{int(seed_offset * 100):03d}"
    existing = bpy_mod.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy_mod.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = palette["mid"]

    tree = mat.node_tree
    nodes = tree.nodes
    links = tree.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")

    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (
        seed_offset * 1.37,
        seed_offset * 2.91,
        seed_offset * 0.73,
    )
    mapping.inputs["Scale"].default_value = _grain_scale_vector(grain_axis)

    noise_fine = nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 14.0
    noise_fine.inputs["Detail"].default_value = 8.0
    noise_fine.inputs["Roughness"].default_value = 0.62

    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z" if grain_axis != "Z" else "X"
    wave.inputs["Scale"].default_value = palette["ring_scale"]
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 5.0
    wave.inputs["Detail Scale"].default_value = 1.8

    mix_factor = nodes.new("ShaderNodeMath")
    mix_factor.operation = "MULTIPLY_ADD"
    mix_factor.inputs[1].default_value = 0.68
    mix_factor.inputs[2].default_value = 0.18

    ramp = nodes.new("ShaderNodeValToRGB")
    elements = ramp.color_ramp.elements
    elements[0].position = 0.12
    elements[0].color = palette["dark"]
    elements[1].position = 0.88
    elements[1].color = palette["light"]
    mid_stop = elements.new(0.48)
    mid_stop.color = palette["mid"]

    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = palette["roughness"] - 0.05
    rough_map.inputs["To Max"].default_value = palette["roughness"] + 0.06

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = palette["bump_distance"]

    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])
    links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], mix_factor.inputs[0])
    links.new(noise_fine.outputs["Fac"], mix_factor.inputs[2])
    links.new(mix_factor.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise_fine.outputs["Fac"], rough_map.inputs["Value"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Satin hardwax oil coat if supported by BSDF inputs.
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18
        bsdf.inputs["Coat Roughness"].default_value = 0.26

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def get_or_create_metal_material(
    bpy_mod: Any,
    name: str = "Brushed_Steel",
    base_rgb: tuple[float, float, float, float] = (0.55, 0.56, 0.58, 1.0),
) -> Any:
    """Create a brushed metal hardware shader."""
    existing = bpy_mod.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy_mod.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = base_rgb
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = base_rgb
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.28
    return mat
