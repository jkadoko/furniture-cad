"""Third-Angle 2D Orthographic Blueprint SVG generator (Front, Side, Top)."""

from html import escape
from typing import Any

from core.spec import PieceSpec

Box2D = tuple[float, float, float, float]


def _fallback_projections_from_spec(
    spec: PieceSpec,
) -> dict[str, list[Box2D]]:
    """Derive 2D projected part rectangles from PieceSpec when no .blend."""
    front: list[Box2D] = []
    side: list[Box2D] = []
    top: list[Box2D] = []

    ox, oy, oz = spec.overall_in
    front.append((-ox * 0.5, 0.0, ox * 0.5, oz))
    side.append((-oy * 0.5, 0.0, oy * 0.5, oz))
    top.append((-ox * 0.5, -oy * 0.5, ox * 0.5, oy * 0.5))

    for part in spec.parts:
        if part.bbox_min_in != part.bbox_max_in:
            x0, y0, z0 = part.bbox_min_in
            x1, y1, z1 = part.bbox_max_in
            front.append((x0, z0, x1, z1))
            side.append((y0, z0, y1, z1))
            top.append((x0, y0, x1, y1))
    return {"front": front, "side": side, "top": top}


def _dim_line_h(
    x0: float,
    x1: float,
    y: float,
    ref_y: float,
    label: str,
) -> list[str]:
    """Render horizontal engineering dimension line with extension ticks."""
    mid_x = 0.5 * (x0 + x1)
    return [
        (f'<line x1="{x0:.1f}" y1="{ref_y:.1f}" x2="{x0:.1f}" y2="{y + 6:.1f}" '
        f'stroke="#64748b" stroke-width="0.9" stroke-dasharray="3,2"/>'),
        (f'<line x1="{x1:.1f}" y1="{ref_y:.1f}" x2="{x1:.1f}" y2="{y + 6:.1f}" '
        f'stroke="#64748b" stroke-width="0.9" stroke-dasharray="3,2"/>'),
        (f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" '
        f'stroke="#0f172a" stroke-width="1.2"/>'),
        (f'<polygon points="{x0:.1f},{y:.1f} {x0 + 7:.1f},{y - 3:.1f} '
        f'{x0 + 7:.1f},{y + 3:.1f}" fill="#0f172a"/>'),
        (f'<polygon points="{x1:.1f},{y:.1f} {x1 - 7:.1f},{y - 3:.1f} '
        f'{x1 - 7:.1f},{y + 3:.1f}" fill="#0f172a"/>'),
        (f'<rect x="{mid_x - 32:.1f}" y="{y - 10:.1f}" width="64" height="18" '
        f'fill="#f8fafc"/>'),
        (f'<text x="{mid_x:.1f}" y="{y + 4:.1f}" text-anchor="middle" '
        f'font-family="Consolas, monospace" font-size="12" '
        f'font-weight="700" fill="#0f172a">{escape(label)}</text>'),
    ]


def _dim_line_v(
    x: float,
    y0: float,
    y1: float,
    ref_x: float,
    label: str,
) -> list[str]:
    """Render vertical engineering dimension line (y0 < y1 in SVG coords)."""
    mid_y = 0.5 * (y0 + y1)
    return [
        (f'<line x1="{ref_x:.1f}" y1="{y0:.1f}" x2="{x + 6:.1f}" y2="{y0:.1f}" '
        f'stroke="#64748b" stroke-width="0.9" stroke-dasharray="3,2"/>'),
        (f'<line x1="{ref_x:.1f}" y1="{y1:.1f}" x2="{x + 6:.1f}" y2="{y1:.1f}" '
        f'stroke="#64748b" stroke-width="0.9" stroke-dasharray="3,2"/>'),
        (f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" '
        f'stroke="#0f172a" stroke-width="1.2"/>'),
        (f'<polygon points="{x:.1f},{y0:.1f} {x - 3:.1f},{y0 + 7:.1f} '
        f'{x + 3:.1f},{y0 + 7:.1f}" fill="#0f172a"/>'),
        (f'<polygon points="{x:.1f},{y1:.1f} {x - 3:.1f},{y1 - 7:.1f} '
        f'{x + 3:.1f},{y1 - 7:.1f}" fill="#0f172a"/>'),
        (f'<rect x="{x - 28:.1f}" y="{mid_y - 9:.1f}" width="56" height="18" '
        f'fill="#f8fafc"/>'),
        (f'<text x="{x:.1f}" y="{mid_y + 4:.1f}" text-anchor="middle" '
        f'font-family="Consolas, monospace" font-size="12" '
        f'font-weight="700" fill="#0f172a">{escape(label)}</text>'),
    ]


def render_orthographic_svg(
    spec: PieceSpec,
    projections: dict[str, Any] | None = None,
) -> str:
    """Render Third-Angle Top, Front, and Right-Side orthographic views."""
    svg_w, svg_h = 1360.0, 920.0
    ox, oy, oz = spec.overall_in

    # Auto-scale so all 3 views fit comfortably inside the blueprint sheet.
    max_span_w = ox + oy + 12.0
    max_span_h = oy + oz + 12.0
    px_per_in = min(920.0 / max(max_span_w, 1.0), 620.0 / max(max_span_h, 1.0))

    proj = projections or _fallback_projections_from_spec(spec)

    # View origins: Top Plan above Front Elevation; Right Side to the right.
    left_pad = 95.0
    top_pad = 105.0
    gap = 120.0

    w_px = ox * px_per_in
    d_px = oy * px_per_in
    h_px = oz * px_per_in

    top_cx = left_pad + w_px * 0.5
    top_cy = top_pad + d_px * 0.5

    front_cx = top_cx
    front_bot_y = top_pad + d_px + gap + h_px

    side_cx = left_pad + w_px + gap + d_px * 0.5
    side_bot_y = front_bot_y

    elems: list[str] = [
        (f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" '
        f'width="{svg_w:.0f}" height="{svg_h:.0f}">'),
        f'<rect width="{svg_w:.0f}" height="{svg_h:.0f}" fill="#f8fafc"/>',
        (f'<rect x="20" y="20" width="{svg_w - 40:.0f}" '
        f'height="{svg_h - 40:.0f}" fill="none" stroke="#0f172a" '
        f'stroke-width="2"/>'),
    ]

    def _draw_polys_or_boxes(
        view_key: str,
        map_pt: Any,
    ) -> None:
        items = proj.get(view_key, [])
        for item in items:
            if (
                isinstance(item, (list, tuple))
                and len(item) == 4
                and isinstance(item[0], (int, float))
            ):
                u0, v0, u1, v1 = item
                sx0, sy0 = map_pt(u0, v0)
                sx1, sy1 = map_pt(u1, v1)
                rx = min(sx0, sx1)
                ry = min(sy0, sy1)
                rw = abs(sx1 - sx0)
                rh = abs(sy1 - sy0)
                elems.append(
                    f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" '
                    f'height="{rh:.2f}" fill="#e2e8f0" fill-opacity="0.28" '
                    f'stroke="#1e293b" stroke-width="1.1"/>'
                )
            elif isinstance(item, list) and item:
                pts_str = " ".join(
                    f"{map_pt(pt[0], pt[1])[0]:.2f},"
                    f"{map_pt(pt[0], pt[1])[1]:.2f}"
                    for pt in item
                )
                elems.append(
                    f'<polygon points="{pts_str}" fill="#e2e8f0" '
                    f'fill-opacity="0.22" stroke="#1e293b" '
                    f'stroke-width="1.0"/>'
                )

    # 1. TOP PLAN VIEW (X horizontal, Y vertical).
    _draw_polys_or_boxes(
        "top",
        lambda x_in, y_in: (
            top_cx + x_in * px_per_in,
            top_cy - y_in * px_per_in,
        ),
    )
    elems.append(
        f'<text x="{top_cx:.1f}" y="{top_pad + d_px + 28:.1f}" '
        f'text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="13" font-weight="700" fill="#334155">'
        f"TOP PLAN VIEW</text>"
    )
    elems.extend(
        _dim_line_v(
            x=left_pad + w_px + 38.0,
            y0=top_pad,
            y1=top_pad + d_px,
            ref_x=left_pad + w_px,
            label=f'{oy:.2f}"',
        )
    )

    # 2. FRONT ELEVATION (X horizontal, Z vertical up from front_bot_y).
    _draw_polys_or_boxes(
        "front",
        lambda x_in, z_in: (
            front_cx + x_in * px_per_in,
            front_bot_y - z_in * px_per_in,
        ),
    )
    elems.append(
        f'<text x="{front_cx:.1f}" y="{front_bot_y + 58:.1f}" '
        f'text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="13" font-weight="700" fill="#334155">'
        f"FRONT ELEVATION</text>"
    )
    elems.extend(
        _dim_line_h(
            x0=left_pad,
            x1=left_pad + w_px,
            y=front_bot_y + 32.0,
            ref_y=front_bot_y,
            label=f'{ox:.2f}"',
        )
    )

    # 3. RIGHT SIDE ELEVATION (Y horizontal, Z vertical up from side_bot_y).
    _draw_polys_or_boxes(
        "side",
        lambda y_in, z_in: (
            side_cx + y_in * px_per_in,
            side_bot_y - z_in * px_per_in,
        ),
    )
    elems.append(
        f'<text x="{side_cx:.1f}" y="{side_bot_y + 58:.1f}" '
        f'text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="13" font-weight="700" fill="#334155">'
        f"RIGHT SIDE ELEVATION</text>"
    )
    elems.extend(
        _dim_line_h(
            x0=side_cx - d_px * 0.5,
            x1=side_cx + d_px * 0.5,
            y=side_bot_y + 32.0,
            ref_y=side_bot_y,
            label=f'{oy:.2f}"',
        )
    )
    elems.extend(
        _dim_line_v(
            x=side_cx + d_px * 0.5 + 42.0,
            y0=side_bot_y - h_px,
            y1=side_bot_y,
            ref_x=side_cx + d_px * 0.5,
            label=f'{oz:.2f}"',
        )
    )

    # 4. Engineering Title Block (Bottom-Right Corner).
    tb_x, tb_y, tb_w, tb_h = svg_w - 430.0, svg_h - 155.0, 400.0, 125.0
    total_qty = sum(p.quantity for p in spec.parts)
    elems.extend(
        [
            (f'<rect x="{tb_x:.0f}" y="{tb_y:.0f}" width="{tb_w:.0f}" '
            f'height="{tb_h:.0f}" fill="#ffffff" stroke="#0f172a" '
            f'stroke-width="1.5"/>'),
            (f'<text x="{tb_x + 14:.0f}" y="{tb_y + 26:.0f}" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="15" '
            f'font-weight="700" fill="#0f172a">FURNICAD SHOP BLUEPRINT</text>'),
            (f'<text x="{tb_x + 14:.0f}" y="{tb_y + 48:.0f}" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="12" '
            f'fill="#334155">{escape(spec.title)}</text>'),
            (f'<text x="{tb_x + 14:.0f}" y="{tb_y + 70:.0f}" '
            f'font-family="Consolas, monospace" font-size="11" '
            f'fill="#475569">Envelope: {ox:.2f}" W × {oy:.2f}" D × '
            f'{oz:.2f}" H</text>'),
            (f'<text x="{tb_x + 14:.0f}" y="{tb_y + 90:.0f}" '
            f'font-family="Consolas, monospace" font-size="11" '
            f'fill="#475569">Discrete Parts: {total_qty} | '
            f"DFA Joints: {len(spec.joints)}</text>"),
            (f'<text x="{tb_x + 14:.0f}" y="{tb_y + 110:.0f}" '
            f'font-family="Consolas, monospace" font-size="11" '
            f'fill="#475569">Projection: Third-Angle | Units: Inches</text>'),
            "</svg>",
        ]
    )
    return "\n".join(elems)
