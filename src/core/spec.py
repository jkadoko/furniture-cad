"""Declarative furniture piece specification and non-destructive cataloger."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

VALID_GRAIN_AXES = frozenset({"X", "Y", "Z"})
VALID_JOINT_TYPES = frozenset(
    {
        "stopped_dado",
        "through_dado",
        "through_spline_notch",
        "blind_spline",
        "rabbet",
        "dowel",
        "floating_tenon",
        "mortise_tenon",
        "half_lap",
        "pocket_hole",
        "figure_8_clip",
        "threaded_insert",
    }
)
IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".webp"})


@dataclass(frozen=True)
class PartSpec:
    """Discrete wooden or metal furniture component specification."""

    part_id: str
    label: str
    species: str
    nominal_stock: str
    length_in: float
    width_in: float
    thickness_in: float
    grain_axis: str
    quantity: int = 1
    center_in: tuple[float, float, float] = (0.0, 0.0, 0.0)
    bbox_min_in: tuple[float, float, float] = (0.0, 0.0, 0.0)
    bbox_max_in: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)
    explode_offset_in: tuple[float, float, float] = (0.0, 0.0, 0.0)
    bevel_in: float = 0.0625
    corner_radius_in: float = 0.0
    custom_milled: bool = False
    subassembly: str = "main"
    notes: str = ""

    def __post_init__(self) -> None:
        """Validate grain axis and positive dimensions."""
        if self.grain_axis not in VALID_GRAIN_AXES:
            raise ValueError(
                f"Part '{self.part_id}' has invalid grain_axis "
                f"'{self.grain_axis}'. Must be one of {VALID_GRAIN_AXES}."
            )
        if (
            self.length_in <= 0.0
            or self.width_in <= 0.0
            or self.thickness_in <= 0.0
            or self.quantity < 1
        ):
            raise ValueError(
                f"Part '{self.part_id}' must have positive dimensions "
                f"and quantity >= 1."
            )


@dataclass(frozen=True)
class JointSpec:
    """Design for Assembly (DFA) carpentry joint linking two parts."""

    joint_id: str
    joint_type: str
    part_a: str
    part_b: str
    clearance_in: float = 0.010
    depth_in: float = 0.375
    notes: str = ""

    def __post_init__(self) -> None:
        """Validate joint type."""
        if self.joint_type not in VALID_JOINT_TYPES:
            raise ValueError(
                f"Joint '{self.joint_id}' has unsupported type "
                f"'{self.joint_type}'."
            )


@dataclass(frozen=True)
class HardwareItem:
    """Purchased fastener, insert, glide, or hinge item."""

    name: str
    spec_detail: str
    quantity: int


@dataclass(frozen=True)
class AssemblyStep:
    """Ordered shop sub-assembly or final assembly step."""

    step_number: int
    title: str
    description: str


@dataclass(frozen=True)
class PieceSpec:
    """Complete parametric specification for a manufacturable piece."""

    slug: str
    title: str
    overall_in: tuple[float, float, float]
    parts: list[PartSpec]
    joints: list[JointSpec] = field(default_factory=list)
    hardware: list[HardwareItem] = field(default_factory=list)
    assembly_steps: list[AssemblyStep] = field(default_factory=list)
    description: str = ""
    ergonomic_anchor: str = ""


def _to_vec3(raw: Any, default: tuple[float, float, float]) -> tuple[
    float, float, float
]:
    if raw is None:
        return default
    if len(raw) != 3:
        raise ValueError(f"Expected 3-element vector, got {raw!r}.")
    return (float(raw[0]), float(raw[1]), float(raw[2]))


def load_piece_spec(path: Path) -> PieceSpec:
    """Load and validate a PieceSpec from a YAML file."""
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)

    parts = [
        PartSpec(
            part_id=str(item["part_id"]),
            label=str(item["label"]),
            species=str(item["species"]),
            nominal_stock=str(item["nominal_stock"]),
            length_in=float(item["length_in"]),
            width_in=float(item["width_in"]),
            thickness_in=float(item["thickness_in"]),
            grain_axis=str(item["grain_axis"]),
            quantity=int(item.get("quantity", 1)),
            center_in=_to_vec3(item.get("center_in"), (0.0, 0.0, 0.0)),
            bbox_min_in=_to_vec3(item.get("bbox_min_in"), (0.0, 0.0, 0.0)),
            bbox_max_in=_to_vec3(item.get("bbox_max_in"), (0.0, 0.0, 0.0)),
            rotation_deg=_to_vec3(item.get("rotation_deg"), (0.0, 0.0, 0.0)),
            explode_offset_in=_to_vec3(
                item.get("explode_offset_in"), (0.0, 0.0, 0.0)
            ),
            bevel_in=float(item.get("bevel_in", 0.0625)),
            corner_radius_in=float(item.get("corner_radius_in", 0.0)),
            custom_milled=bool(item.get("custom_milled", False)),
            subassembly=str(item.get("subassembly", "main")),
            notes=str(item.get("notes", "")),
        )
        for item in data.get("parts", [])
    ]

    joints = [
        JointSpec(
            joint_id=str(j["joint_id"]),
            joint_type=str(j["joint_type"]),
            part_a=str(j["part_a"]),
            part_b=str(j["part_b"]),
            clearance_in=float(j.get("clearance_in", 0.010)),
            depth_in=float(j.get("depth_in", 0.375)),
            notes=str(j.get("notes", "")),
        )
        for j in data.get("joints", [])
    ]

    hardware = [
        HardwareItem(
            name=str(h["name"]),
            spec_detail=str(h["spec_detail"]),
            quantity=int(h["quantity"]),
        )
        for h in data.get("hardware", [])
    ]

    steps = [
        AssemblyStep(
            step_number=int(s["step_number"]),
            title=str(s["title"]),
            description=str(s["description"]),
        )
        for s in data.get("assembly_steps", [])
    ]

    return PieceSpec(
        slug=str(data["slug"]),
        title=str(data["title"]),
        overall_in=_to_vec3(data["overall_in"], (0.0, 0.0, 0.0)),
        parts=parts,
        joints=joints,
        hardware=hardware,
        assembly_steps=steps,
        description=str(data.get("description", "")),
        ergonomic_anchor=str(data.get("ergonomic_anchor", "")),
    )


def catalog_reference_photos(data_dir: Path) -> list[dict[str, Any]]:
    """Non-destructively list reference images in data_dir without EXIF."""
    if not data_dir.exists():
        return []

    records: list[dict[str, Any]] = []
    for entry in sorted(data_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_file():
            continue
        if entry.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        stat = entry.stat()
        records.append(
            {
                "filename": entry.name,
                "size_bytes": stat.st_size,
            }
        )
    return records
