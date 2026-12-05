"""CLI utility to validate specs and export BOMs, nesting, ortho & showcase."""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from core.joinery import validate_assembly_dfa
from core.spec import PieceSpec, catalog_reference_photos, load_piece_spec
from tools.bom_exporter import write_shop_plan_bundle
from tools.nesting import KERF_DEFAULT_IN, pack_piece_stock, render_nesting_svg
from tools.ortho_svg import render_orthographic_svg
from tools.showcase_exporter import build_showcase_bundle


def _process_spec(
    spec_path: Path,
    plans_dir: Path,
    kerf_in: float,
    write_drawings: bool,
) -> PieceSpec | None:
    spec = load_piece_spec(spec_path)
    report = validate_assembly_dfa(spec)
    for warn in report.warnings:
        print(f"[WARN] {spec.slug}: {warn}")
    if not report.is_valid:
        for err in report.errors:
            print(f"[ERROR] {spec.slug}: {err}", file=sys.stderr)
        return None

    md_path, csv_path = write_shop_plan_bundle(spec, plans_dir)
    out_msgs = [
        str(md_path.relative_to(ROOT_DIR)),
        str(csv_path.relative_to(ROOT_DIR)),
    ]

    if write_drawings:
        piece_plan_dir = plans_dir / spec.slug
        units = pack_piece_stock(spec, kerf_in=kerf_in)
        nest_path = piece_plan_dir / "cut_layout.svg"
        nest_path.write_text(
            render_nesting_svg(spec, units), encoding="utf-8"
        )
        out_msgs.append(str(nest_path.relative_to(ROOT_DIR)))

        proj_file = spec_path.parent / "ortho_projections.json"
        projections = None
        if proj_file.exists():
            projections = json.loads(proj_file.read_text(encoding="utf-8"))
        ortho_path = piece_plan_dir / "ortho_views.svg"
        ortho_path.write_text(
            render_orthographic_svg(spec, projections=projections),
            encoding="utf-8",
        )
        out_msgs.append(str(ortho_path.relative_to(ROOT_DIR)))

    print(f"[OK] {spec.slug}: {', '.join(out_msgs)}")
    return spec


def main() -> int:
    """Parse CLI arguments and run catalog, BOM, SVG, or showcase export."""
    parser = argparse.ArgumentParser(
        description="Validate FurniCAD piece specs and export shop plans."
    )
    parser.add_argument(
        "--piece",
        help="Slug of piece under models/<slug>/spec.yaml",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Export plans for all pieces in models/*/spec.yaml",
    )
    parser.add_argument(
        "--catalog",
        action="store_true",
        help="List reference photos in data/ non-destructively",
    )
    parser.add_argument(
        "--kerf",
        type=float,
        default=KERF_DEFAULT_IN,
        help='Saw blade kerf in inches (default: 0.125")',
    )
    parser.add_argument(
        "--no-drawings",
        action="store_true",
        help="Skip cut_layout.svg and ortho_views.svg generation",
    )
    parser.add_argument(
        "--showcase",
        action="store_true",
        help="Export docs/showcase/ article and 1200x627 OG preview card",
    )
    args = parser.parse_args()

    if args.catalog:
        photos = catalog_reference_photos(ROOT_DIR / "data")
        print(f"Found {len(photos)} reference photo(s) in data/:")
        for item in photos:
            kb = item["size_bytes"] / 1024.0
            print(f"  - {item['filename']} ({kb:.1f} KB)")

    models_dir = ROOT_DIR / "models"
    plans_dir = ROOT_DIR / "plans"

    targets: list[Path] = []
    if args.piece:
        targets.append(models_dir / args.piece / "spec.yaml")
    elif args.all or args.showcase:
        targets.extend(sorted(models_dir.glob("*/spec.yaml")))

    if not targets and not args.catalog:
        parser.print_help()
        return 1

    loaded_specs: list[PieceSpec] = []
    ok = True
    for spec_file in targets:
        if not spec_file.exists():
            print(f"[ERROR] Missing spec: {spec_file}", file=sys.stderr)
            ok = False
            continue
        spec = _process_spec(
            spec_file,
            plans_dir,
            kerf_in=args.kerf,
            write_drawings=not args.no_drawings,
        )
        if spec is None:
            ok = False
        else:
            loaded_specs.append(spec)

    if ok and args.showcase and loaded_specs:
        article, og_img = build_showcase_bundle(
            specs=loaded_specs,
            renders_root=ROOT_DIR / "renders",
            output_dir=ROOT_DIR / "docs" / "showcase",
        )
        print(
            f"[OK] Showcase bundle -> {article.relative_to(ROOT_DIR)}, "
            f"{og_img.relative_to(ROOT_DIR)}"
        )

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
