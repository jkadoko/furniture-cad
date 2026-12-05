"""Unit tests for saw-kerf nesting, 2D orthographic SVGs, and showcase pack."""

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

from core.spec import PartSpec, PieceSpec, load_piece_spec
from tools.nesting import (
    KERF_DEFAULT_IN,
    pack_piece_stock,
    render_nesting_svg,
)
from tools.ortho_svg import render_orthographic_svg
from tools.showcase_exporter import build_showcase_bundle


def _rects_respect_kerf(
    placements: list,
    kerf_in: float,
    eps: float = 1e-4,
) -> bool:
    """Verify every pair of placed rectangles maintains >= kerf_in gap."""
    for idx_a in range(len(placements)):
        a = placements[idx_a]
        for idx_b in range(idx_a + 1, len(placements)):
            b = placements[idx_b]
            sep_x = (
                a.x_in + a.length_in + kerf_in <= b.x_in + eps
                or b.x_in + b.length_in + kerf_in <= a.x_in + eps
            )
            sep_y = (
                a.y_in + a.width_in + kerf_in <= b.y_in + eps
                or b.y_in + b.width_in + kerf_in <= a.y_in + eps
            )
            if not (sep_x or sep_y):
                return False
    return True


def test_sheet_nesting_enforces_kerf_and_grain_lock() -> None:
    """Plywood parts pack onto 4x8 sheets without 90° cross-grain rotation."""
    spec = load_piece_spec(Path("models/mitered_4door_credenza/spec.yaml"))
    stocks = pack_piece_stock(spec, kerf_in=KERF_DEFAULT_IN)
    assert stocks, "Expected packed stock sheets and boards"

    ply_34 = [s for s in stocks if s.nominal_stock == "3/4_ply"]
    assert len(ply_34) >= 2

    for sheet in stocks:
        assert 0.0 < sheet.utilization <= 1.0
        for item in sheet.placements:
            assert item.x_in >= 0.0
            assert item.y_in >= 0.0
            assert item.x_in + item.length_in <= sheet.usable_length_in + 1e-4
            assert item.y_in + item.width_in <= sheet.usable_width_in + 1e-4
        assert _rects_respect_kerf(sheet.placements, KERF_DEFAULT_IN)

    # Verify doors keep their 26.80" grain length along the 96" sheet grain.
    door_rects = [
        p
        for s in ply_34
        for p in s.placements
        if p.part_id == "inset_doors"
    ]
    assert len(door_rects) == 4
    for dr in door_rects:
        assert dr.length_in == pytest.approx(26.80)
        assert dr.width_in == pytest.approx(15.75)

    svg = render_nesting_svg(spec, stocks)
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "3/4_ply" in svg


def test_wide_solid_panel_splits_into_edge_glued_strips() -> None:
    """Wide solid hardwood tops split into edge-glue strips on rough boards."""
    spec = load_piece_spec(Path("models/splayed_c_table/spec.yaml"))
    stocks = pack_piece_stock(spec, kerf_in=0.125)
    walnut_54 = [s for s in stocks if s.nominal_stock == "5/4"]
    assert walnut_54

    top_strips = [
        p
        for s in walnut_54
        for p in s.placements
        if p.part_id == "top_panel"
    ]
    assert len(top_strips) == 3
    assert sum(p.width_in for p in top_strips) == pytest.approx(18.0)


def test_orthographic_svg_renders_three_views() -> None:
    """Orthographic exporter produces valid 3-view SVG with dimensions."""
    spec = PieceSpec(
        slug="sample_box",
        title="Sample Box",
        overall_in=(24.0, 16.0, 30.0),
        parts=[
            PartSpec(
                part_id="box_top",
                label="Top",
                species="black_walnut",
                nominal_stock="4/4",
                length_in=24.0,
                width_in=16.0,
                thickness_in=0.75,
                grain_axis="X",
                bbox_min_in=(-12.0, -8.0, 29.25),
                bbox_max_in=(12.0, 8.0, 30.0),
            )
        ],
    )
    svg = render_orthographic_svg(spec)
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "FRONT ELEVATION" in svg
    assert "RIGHT SIDE ELEVATION" in svg
    assert "TOP PLAN VIEW" in svg
    assert '24.00"' in svg
    assert '16.00"' in svg
    assert '30.00"' in svg


def test_showcase_bundle_creates_article_and_og_card(tmp_path: Path) -> None:
    """Showcase exporter builds Why/What/How article and 1200x627 OG image."""
    specs = [
        load_piece_spec(Path("models/splayed_c_table/spec.yaml")),
        load_piece_spec(Path("models/slatted_pedestal_dining_table/spec.yaml")),
        load_piece_spec(Path("models/mitered_4door_credenza/spec.yaml")),
    ]
    article_path, og_path = build_showcase_bundle(
        specs=specs,
        renders_root=Path("renders"),
        output_dir=tmp_path,
    )
    assert article_path.exists()
    text = article_path.read_text(encoding="utf-8")
    assert "## Why" in text
    assert "## What" in text
    assert "## How" in text
    assert "flowchart TD" in text
    assert "hiring" not in text.lower()
    assert "employer" not in text.lower()

    assert og_path.exists()
    with Image.open(og_path) as img:
        assert img.size == (1200, 627)
