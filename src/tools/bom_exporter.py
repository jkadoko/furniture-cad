"""Automated Cut List, BOM, and DFA Assembly Guide Markdown/CSV exporter."""

import csv
from collections import defaultdict
from pathlib import Path

from core.spec import PieceSpec
from core.stock import STANDARD_STOCK, compute_board_feet


def render_cut_list_markdown(spec: PieceSpec, waste_factor: float = 0.15) -> str:
    """Render shop-ready Markdown Cut List, BOM, and DFA Assembly Guide."""
    ox, oy, oz = spec.overall_in
    lines: list[str] = [
        f"# Shop Plan & Cut List: {spec.title}",
        "",
        f"- **Piece ID**: `{spec.slug}`",
        (
            f"- **Overall Envelope (W × D × H)**: "
            f'{ox:.2f}" × {oy:.2f}" × {oz:.2f}"'
        ),
    ]
    if spec.ergonomic_anchor:
        lines.append(f"- **Ergonomic Anchor**: {spec.ergonomic_anchor}")
    if spec.description:
        lines.extend(["", spec.description])

    # Group identical cut rows by (label, species, nominal_stock, L, W, T).
    grouped: dict[tuple[str, str, str, float, float, float, str], list[str]] = (
        defaultdict(list)
    )
    species_bf: dict[tuple[str, str], float] = defaultdict(float)
    sheet_sqft: dict[tuple[str, str], float] = defaultdict(float)

    for part in spec.parts:
        key = (
            part.label,
            part.species,
            part.nominal_stock,
            round(part.length_in, 3),
            round(part.width_in, 3),
            round(part.thickness_in, 3),
            part.grain_axis,
        )
        for _ in range(part.quantity):
            grouped[key].append(part.part_id)

        profile = STANDARD_STOCK[part.nominal_stock]
        if profile.is_sheet_good:
            area = (
                (part.length_in * part.width_in) / 144.0 * float(part.quantity)
            )
            sheet_sqft[(part.species, part.nominal_stock)] += area * (
                1.0 + waste_factor
            )
        else:
            bf = compute_board_feet(
                length_in=part.length_in,
                width_in=part.width_in,
                nominal_stock=part.nominal_stock,
                quantity=part.quantity,
                waste_factor=waste_factor,
            )
            if bf > 0.0:
                species_bf[(part.species, part.nominal_stock)] += bf

    lines.extend(
        [
            "",
            "---",
            "",
            "## 1. Grouped Cut List (Finished Dimensions)",
            "",
            (
                "| Part Label | Qty | Species | Stock | "
                'Length (in) | Width (in) | Thickness (in) | Grain Axis |'
            ),
            "|---|---:|---|---|---:|---:|---:|---:|",
        ]
    )
    for (
        label,
        species,
        stock,
        length_in,
        width_in,
        thick_in,
        grain_axis,
    ), ids in grouped.items():
        pretty_species = species.replace("_", " ").title()
        lines.append(
            f"| {label} | {len(ids)} | {pretty_species} | `{stock}` | "
            f"{length_in:.2f} | {width_in:.2f} | {thick_in:.3f} | "
            f"`{grain_axis}` |"
        )

    lines.extend(
        [
            "",
            (
                "## 2. Rough Lumber Shopping Summary "
                f"(+{int(waste_factor * 100)}% Waste Allowance)"
            ),
            "",
            (
                "| Species | Nominal Stock | Rough Thickness (in) "
                "| Est. Board-Feet |"
            ),
            "|---|---|---:|---:|",
        ]
    )
    for (species, stock), total_bf in sorted(species_bf.items()):
        rough_t = STANDARD_STOCK[stock].rough_in
        pretty_species = species.replace("_", " ").title()
        lines.append(
            f"| {pretty_species} | `{stock}` | {rough_t:.2f} | "
            f"**{total_bf:.2f} bd ft** |"
        )

    if sheet_sqft:
        lines.extend(
            [
                "",
                "### Sheet Goods Summary (4' × 8' = 32 sq ft Panels)",
                "",
                "| Material | Stock | Area w/ Waste (sq ft) | 4'×8' Sheets |",
                "|---|---|---:|---:|",
            ]
        )
        for (species, stock), area_ft2 in sorted(sheet_sqft.items()):
            sheets = max(1, int((area_ft2 + 31.999) // 32.0))
            pretty_species = species.replace("_", " ").title()
            lines.append(
                f"| {pretty_species} | `{stock}` | {area_ft2:.1f} sq ft | "
                f"**{sheets} sheet(s)** |"
            )

    if spec.hardware:
        lines.extend(
            [
                "",
                "## 3. Hardware & Fasteners BOM",
                "",
                "| Item | Specification | Qty |",
                "|---|---|---:|",
            ]
        )
        for hw in spec.hardware:
            lines.append(f"| {hw.name} | {hw.spec_detail} | {hw.quantity} |")

    if spec.joints:
        lines.extend(
            [
                "",
                "## 4. Design for Assembly (DFA) Joinery Schedule",
                "",
                (
                    "| Joint ID | Type | Mating Parts | Depth (in) | "
                    "Glue Clearance (in) | Engineering Notes |"
                ),
                "|---|---|---|---:|---:|---|",
            ]
        )
        for joint in spec.joints:
            lines.append(
                f"| `{joint.joint_id}` | `{joint.joint_type}` | "
                f"`{joint.part_a}` ↔ `{joint.part_b}` | "
                f"{joint.depth_in:.3f} | {joint.clearance_in:.3f} | "
                f"{joint.notes} |"
            )

    if spec.assembly_steps:
        lines.extend(
            [
                "",
                "## 5. Step-by-Step Shop Assembly Sequence",
                "",
            ]
        )
        for step in sorted(
            spec.assembly_steps, key=lambda item: item.step_number
        ):
            lines.append(
                f"{step.step_number}. **{step.title}** — {step.description}"
            )

    lines.append("")
    return "\n".join(lines)


def export_bom_csv(spec: PieceSpec, output_path: Path) -> None:
    """Export per-part CSV BOM for spreadsheet or CNC/cut-optimizer import."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "part_id",
                "label",
                "subassembly",
                "species",
                "nominal_stock",
                "quantity",
                "length_in",
                "width_in",
                "thickness_in",
                "grain_axis",
                "est_board_feet_with_waste",
                "notes",
            ]
        )
        for part in spec.parts:
            bf = compute_board_feet(
                length_in=part.length_in,
                width_in=part.width_in,
                nominal_stock=part.nominal_stock,
                quantity=part.quantity,
            )
            writer.writerow(
                [
                    part.part_id,
                    part.label,
                    part.subassembly,
                    part.species,
                    part.nominal_stock,
                    part.quantity,
                    f"{part.length_in:.3f}",
                    f"{part.width_in:.3f}",
                    f"{part.thickness_in:.3f}",
                    part.grain_axis,
                    f"{bf:.3f}",
                    part.notes,
                ]
            )


def write_shop_plan_bundle(spec: PieceSpec, plans_root: Path) -> tuple[Path, Path]:
    """Write both cut_list.md and bom.csv under plans/<slug>/."""
    piece_dir = plans_root / spec.slug
    piece_dir.mkdir(parents=True, exist_ok=True)
    md_path = piece_dir / "cut_list.md"
    csv_path = piece_dir / "bom.csv"
    md_path.write_text(render_cut_list_markdown(spec), encoding="utf-8")
    export_bom_csv(spec, csv_path)
    return md_path, csv_path
