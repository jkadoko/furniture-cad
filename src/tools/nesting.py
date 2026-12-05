"""Guillotine rip/crosscut saw-kerf nesting optimizer and SVG exporter."""

import math
from collections import defaultdict
from dataclasses import dataclass, field
from html import escape

from core.spec import PieceSpec
from core.stock import STANDARD_STOCK

KERF_DEFAULT_IN = 0.125
SHEET_LENGTH_IN = 96.0
SHEET_WIDTH_IN = 48.0
SHEET_TRIM_IN = 0.5
BOARD_LENGTH_IN = 96.0
BOARD_WIDTH_IN = 8.5
BOARD_TRIM_LEN_IN = 2.0
BOARD_TRIM_WID_IN = 0.5


@dataclass(frozen=True)
class PlacedPart:
    """Single rectangular cut placed onto a sheet or rough board."""

    part_id: str
    label: str
    x_in: float
    y_in: float
    length_in: float
    width_in: float


@dataclass
class PackedStockUnit:
    """One packed 4'x8' sheet or rough lumber board."""

    species: str
    nominal_stock: str
    is_sheet_good: bool
    unit_index: int
    raw_length_in: float
    raw_width_in: float
    usable_length_in: float
    usable_width_in: float
    kerf_in: float
    placements: list[PlacedPart] = field(default_factory=list)
    _free_rects: list[tuple[float, float, float, float]] = field(
        default_factory=list, repr=False
    )

    def __post_init__(self) -> None:
        """Initialize usable free rectangle."""
        if not self._free_rects:
            self._free_rects.append(
                (0.0, 0.0, self.usable_length_in, self.usable_width_in)
            )

    @property
    def utilization(self) -> float:
        """Return net part area divided by usable stock area."""
        used = sum(p.length_in * p.width_in for p in self.placements)
        total = self.usable_length_in * self.usable_width_in
        return used / total if total > 0.0 else 0.0

    def try_place(
        self,
        part_id: str,
        label: str,
        length_in: float,
        width_in: float,
    ) -> bool:
        """Place part without 90° grain rotation using guillotine kerf cuts."""
        best_idx = -1
        best_short_leftover = float("inf")

        for idx, (_fx, _fy, fl, fw) in enumerate(self._free_rects):
            if length_in <= fl + 1e-6 and width_in <= fw + 1e-6:
                leftover = min(fl - length_in, fw - width_in)
                if leftover < best_short_leftover:
                    best_short_leftover = leftover
                    best_idx = idx

        if best_idx < 0:
            return False

        fx, fy, fl, fw = self._free_rects.pop(best_idx)
        self.placements.append(
            PlacedPart(
                part_id=part_id,
                label=label,
                x_in=fx,
                y_in=fy,
                length_in=length_in,
                width_in=width_in,
            )
        )

        rem_len = fl - length_in - self.kerf_in
        rem_wid = fw - width_in - self.kerf_in

        # Guillotine split: rip along full length first when wider strip left.
        if rem_wid > 0.25:
            self._free_rects.append(
                (fx, fy + width_in + self.kerf_in, fl, rem_wid)
            )
        if rem_len > 0.25:
            self._free_rects.append(
                (fx + length_in + self.kerf_in, fy, rem_len, width_in)
            )
        return True


def _expand_cut_items(
    spec: PieceSpec,
) -> dict[tuple[str, str, bool], list[tuple[str, str, float, float]]]:
    """Group individual rectangular cuts by (species, stock, is_sheet)."""
    batches: dict[
        tuple[str, str, bool], list[tuple[str, str, float, float]]
    ] = defaultdict(list)

    usable_board_w = BOARD_WIDTH_IN - BOARD_TRIM_WID_IN
    for part in spec.parts:
        profile = STANDARD_STOCK[part.nominal_stock]
        key = (part.species, part.nominal_stock, profile.is_sheet_good)

        if not profile.is_sheet_good and part.width_in > usable_board_w:
            n_strips = math.ceil(part.width_in / usable_board_w)
            strip_w = part.width_in / float(n_strips)
            for _ in range(part.quantity):
                for s_idx in range(1, n_strips + 1):
                    lbl = f"{part.label} ({s_idx}/{n_strips})"
                    batches[key].append(
                        (part.part_id, lbl, part.length_in, strip_w)
                    )
        else:
            for _ in range(part.quantity):
                batches[key].append(
                    (part.part_id, part.label, part.length_in, part.width_in)
                )
    return batches


def pack_piece_stock(
    spec: PieceSpec,
    kerf_in: float = KERF_DEFAULT_IN,
) -> list[PackedStockUnit]:
    """Pack all piece parts onto standard 4'x8' sheets and rough boards."""
    batches = _expand_cut_items(spec)
    all_units: list[PackedStockUnit] = []

    for (species, stock, is_sheet), items in sorted(batches.items()):
        sorted_items = sorted(
            items, key=lambda it: (it[3], it[2]), reverse=True
        )
        units: list[PackedStockUnit] = []

        for part_id, label, length_in, width_in in sorted_items:
            if is_sheet:
                raw_l = max(SHEET_LENGTH_IN, length_in + 2.0 * SHEET_TRIM_IN)
                raw_w = max(SHEET_WIDTH_IN, width_in + 2.0 * SHEET_TRIM_IN)
                use_l = raw_l - 2.0 * SHEET_TRIM_IN
                use_w = raw_w - 2.0 * SHEET_TRIM_IN
            else:
                raw_l = max(BOARD_LENGTH_IN, length_in + BOARD_TRIM_LEN_IN)
                raw_w = max(BOARD_WIDTH_IN, width_in + BOARD_TRIM_WID_IN)
                use_l = raw_l - BOARD_TRIM_LEN_IN
                use_w = raw_w - BOARD_TRIM_WID_IN

            placed = False
            for unit in units:
                if unit.try_place(part_id, label, length_in, width_in):
                    placed = True
                    break

            if not placed:
                new_unit = PackedStockUnit(
                    species=species,
                    nominal_stock=stock,
                    is_sheet_good=is_sheet,
                    unit_index=len(units) + 1,
                    raw_length_in=raw_l,
                    raw_width_in=raw_w,
                    usable_length_in=use_l,
                    usable_width_in=use_w,
                    kerf_in=kerf_in,
                )
                ok = new_unit.try_place(part_id, label, length_in, width_in)
                if not ok:
                    raise ValueError(
                        f"Part '{part_id}' ({length_in}\"x{width_in}\") "
                        f"exceeds usable stock ({use_l}\"x{use_w}\")."
                    )
                units.append(new_unit)

        all_units.extend(units)

    return all_units


def render_nesting_svg(
    spec: PieceSpec,
    units: list[PackedStockUnit],
) -> str:
    """Render 2D saw-kerf cut-layout diagrams as a standalone SVG."""
    scale = 9.0
    margin_x = 48.0
    cursor_y = 76.0
    svg_w = 1020.0

    palette = [
        "#d9b38c",
        "#c69c6d",
        "#b58863",
        "#a3b899",
        "#8fa8b8",
        "#cbb89d",
    ]
    body: list[str] = []

    for u_idx, unit in enumerate(units):
        kind = "4'×8' Sheet" if unit.is_sheet_good else "Rough Board"
        pretty_sp = unit.species.replace("_", " ").title()
        header = (
            f"{pretty_sp} [{unit.nominal_stock}] — {kind} #{unit.unit_index} "
            f'({unit.raw_length_in:.0f}" × {unit.raw_width_in:.1f}", '
            f"Utilization: {unit.utilization * 100.0:.1f}%, "
            f'Kerf: {unit.kerf_in:.3f}")'
        )
        body.append(
            f'<text x="{margin_x:.1f}" y="{cursor_y - 10.0:.1f}" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="14" '
            f'font-weight="600" fill="#1e293b">{escape(header)}</text>'
        )

        rw = unit.usable_length_in * scale
        rh = unit.usable_width_in * scale
        body.append(
            f'<rect x="{margin_x:.1f}" y="{cursor_y:.1f}" '
            f'width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="#f1f5f9" stroke="#475569" stroke-width="1.5"/>'
        )

        for p_idx, part in enumerate(unit.placements):
            px = margin_x + part.x_in * scale
            py = cursor_y + part.y_in * scale
            pw = part.length_in * scale
            ph = part.width_in * scale
            fill = palette[(u_idx + p_idx) % len(palette)]
            body.append(
                f'<rect x="{px:.2f}" y="{py:.2f}" width="{pw:.2f}" '
                f'height="{ph:.2f}" fill="{fill}" fill-opacity="0.85" '
                f'stroke="#1e293b" stroke-width="1.0"/>'
            )
            if pw >= 44.0 and ph >= 11.0:
                short_lbl = part.label[:22]
                dim_txt = f'{part.length_in:.1f}"×{part.width_in:.1f}"'
                label_txt = (
                    f"{short_lbl} ({dim_txt})" if pw >= 120.0 else dim_txt
                )
                font_sz = 10 if ph >= 16.0 else 8
                body.append(
                    f'<text x="{px + 4.0:.1f}" y="{py + font_sz + 2.0:.1f}" '
                    f'font-family="Consolas, monospace" '
                    f'font-size="{font_sz}" fill="#0f172a">'
                    f"{escape(label_txt)}</text>"
                )

        cursor_y += rh + 44.0

    total_h = max(220.0, cursor_y + 20.0)
    header_svg = [
        (f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {svg_w:.0f} {total_h:.0f}" '
        f'width="{svg_w:.0f}" height="{total_h:.0f}">'),
        f'<rect width="{svg_w:.0f}" height="{total_h:.0f}" fill="#ffffff"/>',
        (f'<text x="{margin_x:.1f}" y="34" '
        f'font-family="Segoe UI, Arial, sans-serif" font-size="20" '
        f'font-weight="700" fill="#0f172a">'
        f"{escape(spec.title)} — Saw-Kerf Cut Layout (GRAIN ──►)</text>"),
    ]
    return "\n".join(header_svg + body + ["</svg>"])
