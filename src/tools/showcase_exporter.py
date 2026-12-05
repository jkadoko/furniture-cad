"""Showcase article and 1200x627 Open Graph preview card exporter."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from core.spec import PieceSpec

OG_WIDTH = 1200
OG_HEIGHT = 627


def generate_og_preview_card(
    specs: list[PieceSpec],
    renders_root: Path,
    output_path: Path,
) -> Path:
    """Composite Cycles studio hero renders into a 1200x627 OG card."""
    canvas = Image.new("RGB", (OG_WIDTH, OG_HEIGHT), color=(24, 24, 27))
    banner_h = 84
    panel_h = OG_HEIGHT - banner_h
    count = max(1, len(specs))
    panel_w = OG_WIDTH // count

    for idx, spec in enumerate(specs):
        hero_file = renders_root / spec.slug / "studio_hero.png"
        x0 = idx * panel_w
        target_w = (
            OG_WIDTH - x0 if idx == count - 1 else panel_w - 3
        )
        if hero_file.exists():
            with Image.open(hero_file) as src:
                tile = ImageOps.fit(
                    src.convert("RGB"),
                    (target_w, panel_h),
                    method=Image.Resampling.LANCZOS,
                )
                canvas.paste(tile, (x0, 0))

    draw = ImageDraw.Draw(canvas)
    draw.rectangle(
        [(0, panel_h), (OG_WIDTH, OG_HEIGHT)],
        fill=(15, 23, 42),
    )
    font_bold_path = Path("C:/Windows/Fonts/segoeuib.ttf")
    font_reg_path = Path("C:/Windows/Fonts/segoeui.ttf")
    title_font = (
        ImageFont.truetype(str(font_bold_path), 22)
        if font_bold_path.exists()
        else ImageFont.load_default()
    )
    sub_font = (
        ImageFont.truetype(str(font_reg_path), 14)
        if font_reg_path.exists()
        else ImageFont.load_default()
    )
    draw.text(
        (28, panel_h + 16),
        "FurniCAD - Photo-to-Parametric Blender CAD & DFA Carpentry Pipeline",
        fill=(248, 250, 252),
        font=title_font,
    )
    draw.text(
        (28, panel_h + 48),
        "Discrete Solid Parts  |  Self-Registering Joinery  |  Cycles Studio "
        "& Exploded Renders  |  2D Ortho & Saw-Kerf Layouts",
        fill=(148, 163, 184),
        font=sub_font,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path


def render_showcase_article(specs: list[PieceSpec]) -> str:
    """Render a Why/What/How web showcase article for jonahkadoko.com."""
    lines: list[str] = [
        "# FurniCAD: Turning Furniture Photos into Shop-Ready Parametric CAD",
        "",
        "*December 5, 2026*",
        "",
        ("FurniCAD is an open-source computational woodworking and 3D CAD "
        "pipeline that transforms reference photographs of inspiring "
        "furniture pieces into discrete, easy-to-assemble Blender 5.3 models, "
        "exploded joinery diagrams, saw-kerf cut layouts, and studio Cycles "
        "renders."),
        "",
        "---",
        "",
        "## Why",
        "",
        ("When building custom hardwood furniture in the workshop, two friction "
        "points repeatedly slow down going from an inspiring photograph to "
        "milling rough lumber:"),
        "",
        ("1. **Perspective Ambiguity vs. Real Lumber Stock**: Single photos "
        "distort depth and hide internal structure, while off-the-shelf "
        "image-to-3D generators output unstructured triangle meshes that "
        "cannot be cut on a table saw or router table."),
        ("2. **Showroom Joinery vs. Solo-Shop Assembly**: Commercial pieces "
        "often rely on factory fixtures or fragile butt miters. Redesigning "
        "every joint around **Design for Assembly (DFA)**—standard surfaced "
        "stock, symmetry-reduced cut groups, self-registering dadoes and "
        "splines, and seasonal wood-movement hardware—makes glue-ups "
        "predictable and stress-free."),
        "",
        "---",
        "",
        "## What",
        "",
        ("FurniCAD produces complete digital-to-shop build packages across "
        "three distinct woodworking archetypes:"),
        "",
    ]

    for spec in specs:
        ox, oy, oz = spec.overall_in
        total_parts = sum(p.quantity for p in spec.parts)
        lines.extend(
            [
                f"### {spec.title} (`{ox:.0f}\" × {oy:.0f}\" × {oz:.0f}\"`)",
                "",
                f"{spec.description}",
                "",
                (f"- **Discrete Solid Parts**: `{total_parts}`  |  "
                f"**DFA Joints**: `{len(spec.joints)}`"),
                (f"- **Studio Hero**: "
                f"`renders/{spec.slug}/studio_hero.png`"),
                (f"- **Exploded DFA Diagram**: "
                f"`renders/{spec.slug}/exploded_dfa.png`"),
                (f"- **Orthographic Blueprint & Cut Layout**: "
                f"`plans/{spec.slug}/ortho_views.svg` · "
                f"`plans/{spec.slug}/cut_layout.svg`"),
                (f"- **Cut List & CSV BOM**: "
                f"`plans/{spec.slug}/cut_list.md` · "
                f"`plans/{spec.slug}/bom.csv`"),
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## How",
            "",
            "### System Architecture",
            "",
            "*Tip: Pinch to zoom or scroll vertically on mobile.*",
            "",
            "```mermaid",
            "flowchart TD",
            ('    A["Reference Photo Intake (Local Only)"] --> '
            'B["Ergonomic Scaling & DFA Decomposition"]'),
            '    B --> C["Declarative PieceSpec YAML"]',
            '    C --> D["Pure-Python Stock & Clearance Validator (pytest)"]',
            '    D --> E["Headless Blender 5.3 bmesh + Grain-Axis Shaders"]',
            '    E --> F["Visual Self-Correction & Studio Cycles Renders"]',
            '    D --> G["Guillotine Saw-Kerf Nesting & Ortho Blueprints"]',
            "```",
            "",
            "### Technical Highlights & Lessons Learned",
            "",
            ("- **Local-Space Grain-Axis Procedural Shaders**: Evaluating 3D "
            "shader coordinates in local board space prior to world rotation "
            "ensures wood fibers run strictly along compound-angled slats and "
            "mitered rails rather than shearing diagonally."),
            ("- **Visual Self-Correction Loop**: Inspecting early Cycles "
            "drafts caught an angled runner mortise breaking through an outer "
            "walnut face and a multi-minute SYCL kernel-compile stall on "
            "integrated GPU drivers—resolved via coaxial vector pockets and "
            "multi-core CPU + OpenImageDenoise (OIDN) studio rendering."),
            ("- **Guillotine Saw-Kerf Nesting**: Unlike irregular polygon "
            "packers, `nesting.py` enforces grain-locked guillotine rip and "
            'crosscut splits with a `0.125"` blade kerf and automatic '
            "edge-glue strip splitting for wide solid-wood tabletops."),
            "",
            "---",
            "",
            "## Conclusion & Future Outlook",
            "",
            ("Pairing declarative engineering constraints (`PieceSpec` + DFA "
            "validators) with programmatic Blender `bmesh` modeling bridges "
            "the gap between visual inspiration and accurate shop execution. "
            "Next iterations expand the catalog to modular 32mm cabinetry and "
            "frame-and-chevron bedroom pieces."),
            "",
        ]
    )
    return "\n".join(lines)


def build_showcase_bundle(
    specs: list[PieceSpec],
    renders_root: Path,
    output_dir: Path,
) -> tuple[Path, Path]:
    """Write furnicad_article.md and 1200x627 og_preview.png."""
    output_dir.mkdir(parents=True, exist_ok=True)
    article_path = output_dir / "furnicad_article.md"
    og_path = output_dir / "og_preview.png"
    article_path.write_text(render_showcase_article(specs), encoding="utf-8")
    generate_og_preview_card(specs, renders_root, og_path)
    return article_path, og_path
