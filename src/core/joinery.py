"""Design for Assembly (DFA) validation, clearance, and overlap checks."""

from dataclasses import dataclass, field

from core.spec import PartSpec, PieceSpec
from core.stock import (
    STANDARD_STOCK,
    StockValidationError,
    validate_stock_thickness,
)

MIN_GLUE_CLEARANCE_IN = 0.003
MAX_GLUE_CLEARANCE_IN = 0.030
EPSILON_IN = 0.002


@dataclass
class DFAReport:
    """Validation findings for a PieceSpec assembly."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True when zero blocking DFA errors exist."""
        return not self.errors


def _boxes_overlap_volume(part_a: PartSpec, part_b: PartSpec) -> float:
    """Return 3D axis-aligned bounding-box intersection volume in in^3."""
    if part_a.bbox_min_in == part_a.bbox_max_in:
        return 0.0
    if part_b.bbox_min_in == part_b.bbox_max_in:
        return 0.0

    dx = min(part_a.bbox_max_in[0], part_b.bbox_max_in[0]) - max(
        part_a.bbox_min_in[0], part_b.bbox_min_in[0]
    )
    dy = min(part_a.bbox_max_in[1], part_b.bbox_max_in[1]) - max(
        part_a.bbox_min_in[1], part_b.bbox_min_in[1]
    )
    dz = min(part_a.bbox_max_in[2], part_b.bbox_max_in[2]) - max(
        part_a.bbox_min_in[2], part_b.bbox_min_in[2]
    )
    if dx <= EPSILON_IN or dy <= EPSILON_IN or dz <= EPSILON_IN:
        return 0.0
    return dx * dy * dz


def validate_assembly_dfa(spec: PieceSpec) -> DFAReport:
    """Validate stock thicknesses, joint clearances, and solid overlaps."""
    report = DFAReport()
    part_map = {part.part_id: part for part in spec.parts}

    if len(part_map) != len(spec.parts):
        report.errors.append("Duplicate part_id values detected in spec.")

    # 1. Validate surfaced stock thicknesses.
    for part in spec.parts:
        try:
            validate_stock_thickness(
                part.nominal_stock,
                part.thickness_in,
                custom_milled=part.custom_milled,
            )
        except StockValidationError as exc:
            report.errors.append(f"[{part.part_id}] {exc}")

    # 2. Validate joint references and glue clearances.
    joined_pairs: set[frozenset[str]] = set()
    for joint in spec.joints:
        if joint.part_a not in part_map:
            report.errors.append(
                f"Joint '{joint.joint_id}' references missing part_a "
                f"'{joint.part_a}'."
            )
        if joint.part_b not in part_map:
            report.errors.append(
                f"Joint '{joint.joint_id}' references missing part_b "
                f"'{joint.part_b}'."
            )
        if not (
            MIN_GLUE_CLEARANCE_IN
            <= joint.clearance_in
            <= MAX_GLUE_CLEARANCE_IN
        ):
            report.errors.append(
                f"Joint '{joint.joint_id}' clearance {joint.clearance_in:.4f}\""
                f" outside [{MIN_GLUE_CLEARANCE_IN}\", "
                f"{MAX_GLUE_CLEARANCE_IN}\"]."
            )
        joined_pairs.add(frozenset({joint.part_a, joint.part_b}))

    # 3. Pairwise solid bounding-box collision check.
    parts_list = spec.parts
    for idx_a in range(len(parts_list)):
        for idx_b in range(idx_a + 1, len(parts_list)):
            pa = parts_list[idx_a]
            pb = parts_list[idx_b]
            vol = _boxes_overlap_volume(pa, pb)
            if vol > 0.0:
                pair_key = frozenset({pa.part_id, pb.part_id})
                if pair_key not in joined_pairs:
                    report.errors.append(
                        f"Unregistered overlap ({vol:.3f} in^3) between "
                        f"'{pa.part_id}' and '{pb.part_id}' without a DFA "
                        f"JointSpec."
                    )

    # 4. Seasonal wood movement advisory on wide solid-wood panels.
    for part in spec.parts:
        profile = STANDARD_STOCK.get(part.nominal_stock)
        if (
            profile is not None
            and not profile.is_sheet_good
            and part.width_in > 10.0
        ):
            has_movement_joint = any(
                (joint.part_a == part.part_id or joint.part_b == part.part_id)
                and joint.joint_type
                in {
                    "figure_8_clip",
                    "through_spline_notch",
                    "stopped_dado",
                    "threaded_insert",
                }
                for joint in spec.joints
            )
            if not has_movement_joint:
                report.warnings.append(
                    f"Wide solid-wood panel '{part.part_id}' "
                    f"({part.width_in:.1f}\") should account for seasonal "
                    f"cross-grain movement."
                )

    return report
