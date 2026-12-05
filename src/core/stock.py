"""Standard surfaced lumber and sheet-good stock rules for carpentry DFA."""

from dataclasses import dataclass


class StockValidationError(ValueError):
    """Raised when a part thickness violates standard stock conventions."""


@dataclass(frozen=True)
class StockProfile:
    """Nominal stock designation with surfaced and rough thicknesses."""

    code: str
    surfaced_in: float
    rough_in: float
    is_sheet_good: bool = False


STANDARD_STOCK: dict[str, StockProfile] = {
    "1/4_ply": StockProfile("1/4_ply", 0.25, 0.25, is_sheet_good=True),
    "1/2_ply": StockProfile("1/2_ply", 0.50, 0.50, is_sheet_good=True),
    "3/4_ply": StockProfile("3/4_ply", 0.75, 0.75, is_sheet_good=True),
    "3/8": StockProfile("3/8", 0.375, 0.75, is_sheet_good=False),
    "1/2": StockProfile("1/2", 0.50, 0.75, is_sheet_good=False),
    "4/4": StockProfile("4/4", 0.75, 1.00, is_sheet_good=False),
    "5/4": StockProfile("5/4", 1.00, 1.25, is_sheet_good=False),
    "6/4": StockProfile("6/4", 1.25, 1.50, is_sheet_good=False),
    "8/4": StockProfile("8/4", 1.75, 2.00, is_sheet_good=False),
    "12/4": StockProfile("12/4", 2.75, 3.00, is_sheet_good=False),
}


def get_surfaced_thickness(nominal_stock: str) -> float:
    """Return finished S4S / sheet thickness in inches for nominal stock."""
    profile = STANDARD_STOCK.get(nominal_stock)
    if profile is None:
        valid = ", ".join(sorted(STANDARD_STOCK))
        raise StockValidationError(
            f"Unknown nominal stock '{nominal_stock}'. Expected: {valid}"
        )
    return profile.surfaced_in


def validate_stock_thickness(
    nominal_stock: str,
    thickness_in: float,
    custom_milled: bool = False,
    tolerance_in: float = 0.005,
) -> None:
    """Verify part thickness matches surfaced stock unless custom-milled."""
    expected = get_surfaced_thickness(nominal_stock)
    if custom_milled:
        if thickness_in <= 0.0 or thickness_in > expected + tolerance_in:
            raise StockValidationError(
                f"Custom-milled thickness {thickness_in:.3f}\" cannot exceed "
                f"surfaced {nominal_stock} ({expected:.3f}\") or be <= 0."
            )
        return

    if abs(thickness_in - expected) > tolerance_in:
        raise StockValidationError(
            f"Thickness {thickness_in:.3f}\" does not match standard "
            f"surfaced {nominal_stock} ({expected:.3f}\"). Set "
            f"custom_milled=True if re-sawing/planing thinner stock."
        )


def compute_board_feet(
    length_in: float,
    width_in: float,
    nominal_stock: str,
    quantity: int = 1,
    waste_factor: float = 0.15,
) -> float:
    """Compute hardwood board-feet using rough thickness and waste factor."""
    profile = STANDARD_STOCK.get(nominal_stock)
    if profile is None:
        raise StockValidationError(
            f"Unknown nominal stock '{nominal_stock}'."
        )
    if profile.is_sheet_good:
        return 0.0
    net_bf = (
        (length_in * width_in * profile.rough_in) / 144.0 * float(quantity)
    )
    return net_bf * (1.0 + waste_factor)
