"""Unit tests for FurniCAD core stock, spec, DFA joinery, and BOM export."""

from pathlib import Path

import pytest

from core.joinery import validate_assembly_dfa
from core.spec import (
    AssemblyStep,
    HardwareItem,
    JointSpec,
    PartSpec,
    PieceSpec,
    catalog_reference_photos,
    load_piece_spec,
)
from core.stock import (
    StockValidationError,
    compute_board_feet,
    get_surfaced_thickness,
    validate_stock_thickness,
)
from tools.bom_exporter import export_bom_csv, render_cut_list_markdown


def test_surfaced_thickness_lookup() -> None:
    """Standard nominal lumber and sheet goods map to surfaced thicknesses."""
    assert get_surfaced_thickness("1/2") == pytest.approx(0.5)
    assert get_surfaced_thickness("3/4_ply") == pytest.approx(0.75)
    assert get_surfaced_thickness("4/4") == pytest.approx(0.75)
    assert get_surfaced_thickness("5/4") == pytest.approx(1.0)
    assert get_surfaced_thickness("6/4") == pytest.approx(1.25)
    assert get_surfaced_thickness("8/4") == pytest.approx(1.75)


def test_non_standard_stock_rejected_without_override() -> None:
    """Arbitrary stock thicknesses fail DFA validation unless custom-milled."""
    validate_stock_thickness("4/4", 0.75)
    with pytest.raises(StockValidationError):
        validate_stock_thickness("4/4", 0.62, custom_milled=False)
    validate_stock_thickness("4/4", 0.62, custom_milled=True)


def test_board_feet_calculation() -> None:
    """Board-foot math accounts for rough thickness and waste allowance."""
    # 24" x 18" of 4/4 (1.0" rough thickness) = 432 / 144 = 3.0 net bd ft
    net_bf = compute_board_feet(
        length_in=24.0,
        width_in=18.0,
        nominal_stock="4/4",
        quantity=1,
        waste_factor=0.0,
    )
    assert net_bf == pytest.approx(3.0)

    gross_bf = compute_board_feet(
        length_in=24.0,
        width_in=18.0,
        nominal_stock="4/4",
        quantity=2,
        waste_factor=0.15,
    )
    assert gross_bf == pytest.approx(6.9)


def test_non_destructive_photo_catalog(tmp_path: Path) -> None:
    """Cataloging reference photos never alters or deletes source images."""
    img_a = tmp_path / "sample_a.jpg"
    img_b = tmp_path / "sample_b.JPG"
    keep_file = tmp_path / ".keep"
    payload = b"\xff\xd8\xff\xe0test-jpeg-bytes"
    img_a.write_bytes(payload)
    img_b.write_bytes(payload)
    keep_file.write_text("", encoding="utf-8")

    records = catalog_reference_photos(tmp_path)
    assert len(records) == 2
    assert {r["filename"] for r in records} == {"sample_a.jpg", "sample_b.JPG"}
    assert img_a.read_bytes() == payload
    assert img_b.read_bytes() == payload


def test_dfa_interference_and_registered_joint() -> None:
    """Unregistered solid collisions fail; registered DFA joints pass."""
    runner = PartSpec(
        part_id="runner_left",
        label="Left Runner Foot",
        species="black_walnut",
        nominal_stock="8/4",
        length_in=16.0,
        width_in=2.25,
        thickness_in=1.75,
        grain_axis="Y",
        quantity=1,
        center_in=(-8.0, 0.0, 1.125),
        bbox_min_in=(-8.875, -8.0, 0.0),
        bbox_max_in=(-7.125, 8.0, 2.25),
    )
    slat = PartSpec(
        part_id="slat_l1",
        label="Center Slat",
        species="hard_maple",
        nominal_stock="1/2",
        length_in=23.0,
        width_in=1.25,
        thickness_in=0.5,
        grain_axis="Z",
        quantity=1,
        center_in=(-8.0, 0.0, 13.0),
        bbox_min_in=(-8.25, -0.625, 1.75),
        bbox_max_in=(-7.75, 0.625, 24.75),
    )

    # Without a registered joint, overlapping bboxes trigger an error.
    spec_unjoined = PieceSpec(
        slug="test_piece",
        title="Test Piece",
        overall_in=(18.0, 16.0, 25.0),
        parts=[runner, slat],
        joints=[],
        hardware=[],
        assembly_steps=[],
    )
    report_bad = validate_assembly_dfa(spec_unjoined)
    assert not report_bad.is_valid
    assert any("Unregistered overlap" in err for err in report_bad.errors)

    # Registering a stopped dado with valid glue clearance resolves it.
    dado = JointSpec(
        joint_id="j_runner_slat",
        joint_type="stopped_dado",
        part_a="runner_left",
        part_b="slat_l1",
        clearance_in=0.010,
        depth_in=0.5,
        notes="Stopped dado self-registers vertical slat.",
    )
    spec_joined = PieceSpec(
        slug="test_piece",
        title="Test Piece",
        overall_in=(18.0, 16.0, 25.0),
        parts=[runner, slat],
        joints=[dado],
        hardware=[
            HardwareItem(
                name="Felt Floor Glides",
                spec_detail='3/4" heavy-duty adhesive felt pads',
                quantity=4,
            )
        ],
        assembly_steps=[
            AssemblyStep(
                step_number=1,
                title="Dry-fit slats into runner dadoes",
                description="Insert slats into stopped dadoes to verify angle.",
            )
        ],
    )
    report_ok = validate_assembly_dfa(spec_joined)
    assert report_ok.is_valid, report_ok.errors


def test_cut_list_and_bom_export(tmp_path: Path) -> None:
    """Cut list Markdown and CSV match parametric part dimensions."""
    spec = PieceSpec(
        slug="mini_bench",
        title="Mini Entry Bench",
        overall_in=(36.0, 14.0, 18.0),
        parts=[
            PartSpec(
                part_id="top_panel",
                label="Bench Top",
                species="black_walnut",
                nominal_stock="5/4",
                length_in=36.0,
                width_in=14.0,
                thickness_in=1.0,
                grain_axis="X",
                quantity=1,
                center_in=(0.0, 0.0, 17.5),
                bbox_min_in=(-18.0, -7.0, 17.0),
                bbox_max_in=(18.0, 7.0, 18.0),
            ),
            PartSpec(
                part_id="leg_panel",
                label="Waterfall Leg",
                species="black_walnut",
                nominal_stock="5/4",
                length_in=17.0,
                width_in=14.0,
                thickness_in=1.0,
                grain_axis="Z",
                quantity=2,
                center_in=(-17.5, 0.0, 8.5),
                bbox_min_in=(-18.0, -7.0, 0.0),
                bbox_max_in=(-17.0, 7.0, 17.0),
            ),
        ],
        joints=[
            JointSpec(
                joint_id="j_top_leg",
                joint_type="through_spline_notch",
                part_a="top_panel",
                part_b="leg_panel",
                clearance_in=0.010,
                depth_in=0.5,
                notes="Rabbeted spline miter.",
            ),
            JointSpec(
                joint_id="j_wood_movement",
                joint_type="figure_8_clip",
                part_a="top_panel",
                part_b="leg_panel",
                clearance_in=0.010,
                depth_in=0.125,
                notes="Seasonal cross-grain movement allowance.",
            ),
        ],
        hardware=[
            HardwareItem(
                name="Figure-8 Fasteners",
                spec_detail="Heavy-gauge steel with #8 x 3/4\" screws",
                quantity=6,
            )
        ],
        assembly_steps=[
            AssemblyStep(
                step_number=1,
                title="Glue splined miters",
                description="Clamp top and legs square using spline alignment.",
            )
        ],
    )

    md_text = render_cut_list_markdown(spec)
    assert "Mini Entry Bench" in md_text
    assert "Bench Top" in md_text
    assert "36.00" in md_text
    assert "Figure-8 Fasteners" in md_text

    csv_path = tmp_path / "bom.csv"
    export_bom_csv(spec, csv_path)
    csv_content = csv_path.read_text(encoding="utf-8")
    assert "top_panel" in csv_content
    assert "leg_panel" in csv_content


def test_pilot_splayed_c_table_spec_validates() -> None:
    """models/splayed_c_table/spec.yaml passes all DFA and stock checks."""
    spec_path = Path("models/splayed_c_table/spec.yaml")
    assert spec_path.exists()
    spec = load_piece_spec(spec_path)
    report = validate_assembly_dfa(spec)
    assert report.is_valid, report.errors


def test_piece2_slatted_pedestal_dining_table_validates() -> None:
    """models/slatted_pedestal_dining_table/spec.yaml passes DFA checks."""
    spec_path = Path("models/slatted_pedestal_dining_table/spec.yaml")
    assert spec_path.exists(), "Dining table spec.yaml must exist"
    spec = load_piece_spec(spec_path)
    report = validate_assembly_dfa(spec)
    assert report.is_valid, report.errors
    assert not report.warnings, report.warnings
    assert spec.overall_in == pytest.approx((84.0, 40.0, 30.0))


def test_piece3_mitered_4door_credenza_validates() -> None:
    """models/mitered_4door_credenza/spec.yaml passes DFA checks."""
    spec_path = Path("models/mitered_4door_credenza/spec.yaml")
    assert spec_path.exists(), "Credenza spec.yaml must exist"
    spec = load_piece_spec(spec_path)
    report = validate_assembly_dfa(spec)
    assert report.is_valid, report.errors
    assert not report.warnings, report.warnings
    assert spec.overall_in == pytest.approx((68.0, 18.0, 34.0))
