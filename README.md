# FurniCAD

**Agentic Photo-to-Parametric Blender Furniture CAD & Design-for-Assembly (DFA) Carpentry Pipeline**

FurniCAD converts reference photographs of furniture into **manufacturable, shop-ready 3D CAD assemblies** in Blender 5.3 (`bpy` / `bmesh`), enforcing **Design for Assembly (DFA)** woodworking principles to generate discrete solid boards, self-registering joinery, exploded assembly diagrams, single-source-of-truth Cut Lists / Bills of Materials (BOMs), and studio Cycles renders.

Built to complement physical custom furniture builds featured on **[jonahkadoko.com](https://jonahkadoko.com)**.

---

## Rendered Output Showcase

### 1. Smoked Walnut Stacked-Slat Pedestal Dining Table (`84" × 40" × 30"`)

| Studio Cycles Hero Render | Exploded DFA Joinery & Knockdown View |
|---|---|
| ![Dining Table Studio Render](renders/slatted_pedestal_dining_table/studio_hero.png) | ![Dining Table Exploded DFA View](renders/slatted_pedestal_dining_table/exploded_dfa.png) |

- **DFA Engineering**: Gang-cutting all **14 horizontal `1/4"` indexing dadoes** across one `3/4"` ebonized plywood sheet *before* ripping the column walls guarantees dead-parallel louver spacing across `112` mitered `5/4` Smoked Walnut slats with zero spacer blocks. A `5/4` 6-plank top + `6/4` mitered build-down rim delivers a `2.25"` slab profile at half the weight of `10/4` stock, while `1/4"-20` slotted knockdown flanges and figure-8 clips allow `±3/16"` seasonal cross-grain movement and 5-minute doorway disassembly.
- **Materials Estimate**: `74.25 bd ft` Smoked Walnut (`4/4`, `5/4`, `6/4` w/ `15%` waste) + `2 sheets` `3/4"` Ebonized Walnut Ply (`136` discrete solid parts).
- **Artifacts**: [`spec.yaml`](models/slatted_pedestal_dining_table/spec.yaml) · [`build.py`](models/slatted_pedestal_dining_table/build.py) · [`.blend` CAD](models/slatted_pedestal_dining_table/slatted_pedestal_dining_table.blend) · [`cut_list.md`](plans/slatted_pedestal_dining_table/cut_list.md) · [`bom.csv`](plans/slatted_pedestal_dining_table/bom.csv) · [`ortho_views.svg`](plans/slatted_pedestal_dining_table/ortho_views.svg) · [`cut_layout.svg`](plans/slatted_pedestal_dining_table/cut_layout.svg)

### 2. Walnut & Hard Maple Splayed-Slat Side Table (`20" × 18" × 25"`)

| Studio Cycles Hero Render | Exploded DFA Joinery & Spline View |
|---|---|
| ![Side Table Studio Render](renders/splayed_c_table/studio_hero.png) | ![Side Table Exploded DFA View](renders/splayed_c_table/exploded_dfa.png) |

- **DFA Engineering**: Mirror symmetry collapses **10 compound-angled `1/2"` Hard Maple slats** into just **3 stop-block cut patterns** (Pattern A ×2, Pattern B ×4, Pattern C ×4). Coaxial stopped mortises in the `8/4` Black Walnut arched runner feet and stepped edge spline notches in the `5/4` rounded-corner top self-register every slat to its exact splay angle during glue-up without angled clamping cauls.
- **Materials Estimate**: `4.91 bd ft` Black Walnut (`5/4`, `8/4` w/ `15%` waste) + `1.82 bd ft` Hard Maple (`1/2"`, `4/4`) (`25` discrete solid parts).
- **Artifacts**: [`spec.yaml`](models/splayed_c_table/spec.yaml) · [`build.py`](models/splayed_c_table/build.py) · [`.blend` CAD](models/splayed_c_table/splayed_c_table.blend) · [`cut_list.md`](plans/splayed_c_table/cut_list.md) · [`bom.csv`](plans/splayed_c_table/bom.csv) · [`ortho_views.svg`](plans/splayed_c_table/ortho_views.svg) · [`cut_layout.svg`](plans/splayed_c_table/cut_layout.svg)

### 3. Whitewashed Cerused Ash Mitered 4-Door Credenza (`68" × 18" × 34"`)

| Studio Cycles Hero Render | Exploded DFA Carcass, Spline & Hardware View |
|---|---|
| ![Credenza Studio Render](renders/mitered_4door_credenza/studio_hero.png) | ![Credenza Exploded DFA View](renders/mitered_4door_credenza/exploded_dfa.png) |

- **DFA Engineering**: Eliminates awkward 3D miter glue-ups by squaring an internal stopped-dado `3/4"` ash plywood carcass with a rabbeted `1/4"` back panel first, clamping the `14°`-beveled `5/4` front picture frame flat on the bench with `1/4"` miter splines and `3/8"` dowels, and hanging all 4 grain-matched flush-inset doors (`3/32"` reveals) on 6-way screwdriver-adjustable `35mm` concealed Euro hinges with open-frame brushed-nickel pulls.
- **Materials Estimate**: `9.54 bd ft` Whitewashed Ash (`5/4`, `8/4` w/ `15%` waste) + `2 sheets` `3/4"` Ash Ply + `1 sheet` `1/4"` Ash Ply (`65` discrete solid parts).
- **Artifacts**: [`spec.yaml`](models/mitered_4door_credenza/spec.yaml) · [`build.py`](models/mitered_4door_credenza/build.py) · [`.blend` CAD](models/mitered_4door_credenza/mitered_4door_credenza.blend) · [`cut_list.md`](plans/mitered_4door_credenza/cut_list.md) · [`bom.csv`](plans/mitered_4door_credenza/bom.csv) · [`ortho_views.svg`](plans/mitered_4door_credenza/ortho_views.svg) · [`cut_layout.svg`](plans/mitered_4door_credenza/cut_layout.svg)

---

## How the Modeling Pipeline Works

Each piece progresses from a raw reference photograph to verified 3D CAD, photorealistic renders, and shop documentation through a 5-stage human-in-the-loop engineering workflow:

```mermaid
flowchart TD
    P["1. Reference Photo Intake (data/ - Local Only)"] --> D["2. Ergonomic Scaling & Part Decomposition (Human-Approved Plan)"]
    D --> S["3. Declarative PieceSpec & DFA Validation (src/core + pytest)"]
    S --> B["4. Parametric Solid CAD & Grain-Axis Shaders (Blender 5.3 bmesh / bpy)"]
    B --> V{"5. Visual & Clearance Self-Correction"}
    V -- "Refine joint / grain / framing" --> B
    V -- "Verified" --> O1["models/<slug>/<slug>.blend (Manifold Discrete Parts)"]
    V -- "Verified" --> O2["renders/<slug>/ (Studio Hero + Exploded DFA Views)"]
    S --> O3["plans/<slug>/ (Cut List, Board-Feet, Sheet Goods & BOM)"]
```

### Stage-by-Stage Breakdown

1. **Non-Destructive Photo Intake & Ergonomic Scaling (`data/`)**
   Reference photos stay local (git-ignored to protect camera EXIF/GPS metadata). Perspective foreshortening is resolved by anchoring overall envelopes to standard ergonomic heights (`25"` lounge side table, `30"` dining table) and decomposing visual features into discrete boards, panels, and hardware for human plan approval.
2. **Declarative Spec & Pure-Python DFA Validation (`src/core/`)**
   Before launching Blender, each piece is defined in `models/<slug>/spec.yaml` and validated via `pytest` against woodworking constraints:
   - **Standard Surfaced Stock Snapping** (`src/core/stock.py`): Enforces real milled thicknesses (`1/2"`, `4/4` → `0.75"`, `5/4` → `1.00"`, `6/4` → `1.25"`, `8/4` → `1.75"`, `3/4_ply`) unless explicitly flagged `custom_milled`.
   - **Joinery Clearance & Wood Movement** (`src/core/joinery.py`): Verifies glue clearances (`0.003"`–`0.030"`), flags unregistered 3D solid bounding-box collisions, and checks cross-grain movement allowances on wide solid-wood panels (`> 10"`).
3. **Parametric Solid CAD & Local-Space Grain Shaders (`models/<slug>/build.py`)**
   Isolated headless Blender 5.3 (`--factory-startup --background`) constructs every component as an independent manifold solid (`bmesh` extrusions, coaxial boolean mortises/notches, router edge bevels) tagged with custom BOM properties. Procedural Cycles node graphs (`src/tools/materials.py`) evaluate 3D coordinates in **local object space** along each board's `grain_axis` (`X`, `Y`, or `Z`), ensuring wood fibers flow faithfully along compound-angled slats and mitered rails.
4. **Visual & Geometric Self-Correction Loop**
   Assembled and radially exploded scenes are rendered on an auto-oriented curved studio cyclorama (`src/tools/blender_builder.py`) with 3-point softbox lighting and OpenImageDenoise (OIDN). Renders are inspected alongside the reference photo to catch boolean breakthroughs, grain mismatches, or framing issues before sign-off.
5. **Single-Source-of-Truth Shop Plans (`src/tools/bom_exporter.py`)**
   `scripts/export_plans.py` generates grouped finished Cut Lists, rough lumber board-foot totals (`+15%` waste), `4' × 8'` sheet-good counts, hardware BOMs, joinery schedules, and step-by-step sub-assembly sequences directly from the validated `PieceSpec`.

> [!TIP]
> Running CAD generation via `blender.exe --factory-startup --background` keeps builds deterministic and prevents interference with any interactive Blender scene you already have open.

---

## Workspace Architecture

```text
furniture-cad/
├── data/          # Local reference photos (git-ignored; never modified or committed)
├── docs/          # Product Requirements (PRD.md) & live Project Plan (PROJECT_PLAN.md)
├── models/        # Per-piece spec.yaml, parametric build.py, and .blend CAD assemblies
├── plans/         # Generated Markdown cut lists, assembly guides, and CSV BOMs
├── renders/       # Cycles studio_hero.png and exploded_dfa.png outputs
├── scripts/       # CLI tools (export_plans.py, migrate_to_github.py)
├── src/
│   ├── core/      # stock.py, spec.py, joinery.py (pure-Python DFA & stock rules)
│   └── tools/     # blender_builder.py, materials.py, bom_exporter.py
└── tests/         # Automated pytest suite for stock, joinery, and piece validation
```

---

## Quickstart & Reproducible Commands

> [!NOTE]
> All Python packages are installed strictly inside `.venv/`. Headless CAD & Cycles rendering uses Blender 5.3+.

```powershell
# 1. Activate virtual environment & install dependencies into .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Run DFA validation tests & linter
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check src tests scripts models

# 3. Export Cut Lists, CSV BOMs, 2D Ortho SVGs, Kerf Nesting SVGs & Showcase Pack
.\.venv\Scripts\python.exe scripts\export_plans.py --catalog --all --showcase

# 4. Rebuild .blend CAD & re-render Cycles Studio + Exploded DFA views
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup --background --python models\splayed_c_table\build.py -- --mode all --samples 48
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup --background --python models\slatted_pedestal_dining_table\build.py -- --mode all --samples 48
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup --background --python models\mitered_4door_credenza\build.py -- --mode all --samples 48
```

### Project Tracking & Documentation
- **Web Showcase Article (`jonahkadoko.com` Format)**: [`docs/showcase/furnicad_article.md`](docs/showcase/furnicad_article.md) · [`docs/showcase/og_preview.png`](docs/showcase/og_preview.png)
- **Product Requirements Document**: [`docs/PRD.md`](docs/PRD.md)
- **Live Roadmap & GitHub Project Board**: [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) · [Furniture Cad Board](https://github.com/users/jkadoko/projects/3)
- **Public Repository Privacy Policy**: [`SECURITY.md`](SECURITY.md)
