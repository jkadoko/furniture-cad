# FurniCAD: Turning Furniture Photos into Shop-Ready Parametric CAD

*December 5, 2026*

FurniCAD is an open-source computational woodworking and 3D CAD pipeline that transforms reference photographs of inspiring furniture pieces into discrete, easy-to-assemble Blender 5.3 models, exploded joinery diagrams, saw-kerf cut layouts, and studio Cycles renders.

---

## Why

When building custom hardwood furniture in the workshop, two friction points repeatedly slow down going from an inspiring photograph to milling rough lumber:

1. **Perspective Ambiguity vs. Real Lumber Stock**: Single photos distort depth and hide internal structure, while off-the-shelf image-to-3D generators output unstructured triangle meshes that cannot be cut on a table saw or router table.
2. **Showroom Joinery vs. Solo-Shop Assembly**: Commercial pieces often rely on factory fixtures or fragile butt miters. Redesigning every joint around **Design for Assembly (DFA)**—standard surfaced stock, symmetry-reduced cut groups, self-registering dadoes and splines, and seasonal wood-movement hardware—makes glue-ups predictable and stress-free.

---

## What

FurniCAD produces complete digital-to-shop build packages across three distinct woodworking archetypes:

### Whitewashed Cerused Ash Mitered 4-Door Credenza (`68" × 18" × 34"`)

Contemporary 4-door buffet and media credenza inspired by showroom reference PXL_20250208_190808982.jpg. Features a beveled 5/4 Whitewashed Cerused Ash picture-frame mitered front with integrated corner post legs (3.25" floor clearance), recessed-panel top and ends, four vertical-grain flush-inset doors with uniform 3/32" reveals, and four tall brushed-nickel open-frame rectangular pulls that frame the cerused ash grain underneath. Designed for solo-shop assembly by squaring an internal dadoed 3/4" ash plywood carcass via a rabbeted 1/4" back panel first, clamping the splined mitered face frame flat on the bench, and hanging the doors on 6-way adjustable 35mm concealed Euro inset hinges.

- **Discrete Solid Parts**: `25`  |  **DFA Joints**: `7`
- **Studio Hero**: `renders/mitered_4door_credenza/studio_hero.png`
- **Exploded DFA Diagram**: `renders/mitered_4door_credenza/exploded_dfa.png`
- **Orthographic Blueprint & Cut Layout**: `plans/mitered_4door_credenza/ortho_views.svg` · `plans/mitered_4door_credenza/cut_layout.svg`
- **Cut List & CSV BOM**: `plans/mitered_4door_credenza/cut_list.md` · `plans/mitered_4door_credenza/bom.csv`

### Smoked Walnut Stacked-Slat Pedestal Dining Table (`84" × 40" × 30"`)

Architectural 6-to-8-person plank dining table inspired by showroom reference PXL_20240518_193327996.jpg. Combines an edge-glued 5/4 Smoked Walnut 6-plank top and 6/4 mitered build-down perimeter rim (delivering a bold 2.25" slab profile at half the weight of solid 10/4 stock) over twin 14-tier horizontal louvered pedestals. Pre-cutting all 14 horizontal 1/4"-deep indexing dadoes across a single 3/4" ebonized plywood sheet before ripping the column walls guarantees dead-parallel louver spacing with zero spacer blocks, while 1/4"-20 knockdown flanges and elongated cross-grain movement slots let the entire table break down into 3 doorway-friendly components in 5 minutes.

- **Discrete Solid Parts**: `136`  |  **DFA Joints**: `7`
- **Studio Hero**: `renders/slatted_pedestal_dining_table/studio_hero.png`
- **Exploded DFA Diagram**: `renders/slatted_pedestal_dining_table/exploded_dfa.png`
- **Orthographic Blueprint & Cut Layout**: `plans/slatted_pedestal_dining_table/ortho_views.svg` · `plans/slatted_pedestal_dining_table/cut_layout.svg`
- **Cut List & CSV BOM**: `plans/slatted_pedestal_dining_table/cut_list.md` · `plans/slatted_pedestal_dining_table/bom.csv`

### Walnut & Hard Maple Splayed-Slat Side Table (`20" × 18" × 25"`)

Contemporary hardwood side table inspired by reference photo FB_IMG_1721656265402.jpg. Features a rounded-corner 5/4 Black Walnut top supported by ten fanned 1/2" Hard Maple vertical slats (reduced by symmetry to just 3 unique slat patterns) that self-register into stepped top spline notches and angled stopped mortises in twin arched 8/4 Black Walnut runner feet bridged by twin 4/4 Hard Maple dowel-joined stretchers.

- **Discrete Solid Parts**: `25`  |  **DFA Joints**: `6`
- **Studio Hero**: `renders/splayed_c_table/studio_hero.png`
- **Exploded DFA Diagram**: `renders/splayed_c_table/exploded_dfa.png`
- **Orthographic Blueprint & Cut Layout**: `plans/splayed_c_table/ortho_views.svg` · `plans/splayed_c_table/cut_layout.svg`
- **Cut List & CSV BOM**: `plans/splayed_c_table/cut_list.md` · `plans/splayed_c_table/bom.csv`

---

## How

### System Architecture

*Tip: Pinch to zoom or scroll vertically on mobile.*

```mermaid
flowchart TD
    A["Reference Photo Intake (Local Only)"] --> B["Ergonomic Scaling & DFA Decomposition"]
    B --> C["Declarative PieceSpec YAML"]
    C --> D["Pure-Python Stock & Clearance Validator (pytest)"]
    D --> E["Headless Blender 5.3 bmesh + Grain-Axis Shaders"]
    E --> F["Visual Self-Correction & Studio Cycles Renders"]
    D --> G["Guillotine Saw-Kerf Nesting & Ortho Blueprints"]
```

### Technical Highlights & Lessons Learned

- **Local-Space Grain-Axis Procedural Shaders**: Evaluating 3D shader coordinates in local board space prior to world rotation ensures wood fibers run strictly along compound-angled slats and mitered rails rather than shearing diagonally.
- **Visual Self-Correction Loop**: Inspecting early Cycles drafts caught an angled runner mortise breaking through an outer walnut face and a multi-minute SYCL kernel-compile stall on integrated GPU drivers—resolved via coaxial vector pockets and multi-core CPU + OpenImageDenoise (OIDN) studio rendering.
- **Guillotine Saw-Kerf Nesting**: Unlike irregular polygon packers, `nesting.py` enforces grain-locked guillotine rip and crosscut splits with a `0.125"` blade kerf and automatic edge-glue strip splitting for wide solid-wood tabletops.

---

## Conclusion & Future Outlook

Pairing declarative engineering constraints (`PieceSpec` + DFA validators) with programmatic Blender `bmesh` modeling bridges the gap between visual inspiration and accurate shop execution. Next iterations expand the catalog to modular 32mm cabinetry and frame-and-chevron bedroom pieces.
