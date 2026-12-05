"""CLI utility to validate furniture specs and export cut lists & BOMs."""

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from core.joinery import validate_assembly_dfa
from core.spec import catalog_reference_photos, load_piece_spec
from tools.bom_exporter import write_shop_plan_bundle


def _process_spec(spec_path: Path, plans_dir: Path) -> bool:
    spec = load_piece_spec(spec_path)
    report = validate_assembly_dfa(spec)
    for warn in report.warnings:
        print(f"[WARN] {spec.slug}: {warn}")
    if not report.is_valid:
        for err in report.errors:
            print(f"[ERROR] {spec.slug}: {err}", file=sys.stderr)
        return False

    md_path, csv_path = write_shop_plan_bundle(spec, plans_dir)
    print(
        f"[OK] {spec.slug}: DFA validated -> "
        f"{md_path.relative_to(ROOT_DIR)}, {csv_path.relative_to(ROOT_DIR)}"
    )
    return True


def main() -> int:
    """Parse CLI arguments and run catalog or BOM export."""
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
    elif args.all:
        targets.extend(sorted(models_dir.glob("*/spec.yaml")))

    if not targets and not args.catalog:
        parser.print_help()
        return 1

    ok = True
    for spec_file in targets:
        if not spec_file.exists():
            print(f"[ERROR] Missing spec: {spec_file}", file=sys.stderr)
            ok = False
            continue
        if not _process_spec(spec_file, plans_dir):
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
