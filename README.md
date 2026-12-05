# FurniCAD

**Agentic Photo-to-Parametric Blender Furniture Design & Carpentry Pipeline**

FurniCAD turns reference photographs of furniture pieces into **manufacturable, easy-to-assemble 3D CAD models** in Blender (`bpy` + Blender MCP), applying **Design for Assembly (DFA)** woodworking principles to generate discrete parts, self-aligning joinery, exploded assembly diagrams, cut lists / Bills of Materials (BOMs), and photorealistic Cycles renders.

Built to power real workshop builds featured on **[jonahkadoko.com](https://jonahkadoko.com)**.

---

## Key Capabilities
- **Photo-to-Parametric Decomposition**: Estimate realistic proportions anchored to ergonomic furniture standards and decompose reference images into discrete boards, panels, slats, and hardware.
- **Design for Assembly (DFA) Carpentry**:
  - Standard surfaced hardwood & sheet-goods stock thicknesses (`1/2"`, `3/4"`, `4/4`, `5/4`, `8/4`).
  - Self-registering joinery: dowels, through/blind splines, dadoes & rabbets, half-laps, floating tenons, pocket holes, figure-8 seasonal movement fasteners, and threaded knockdown inserts.
- **Single-Source-of-Truth Shop Plans**: Export deterministic **Cut Lists**, **BOMs**, and **Exploded Assembly Views** directly from Blender scene metadata.
- **Portfolio-Grade Cycles Rendering**: Grain-axis-aware procedural PBR wood & hardware shaders with studio and room lighting rigs.

---

## Featured Builds

### 1. Walnut & Hard Maple Splayed-Slat Side Table (`splayed_c_table`)

| Studio Hero Render (Cycles) | Exploded DFA Joinery View |
|---|---|
| ![Studio Hero Render](renders/splayed_c_table/studio_hero.png) | ![Exploded DFA View](renders/splayed_c_table/exploded_dfa.png) |

- **Parametric Spec & Blender 5.3 Generator**: [`models/splayed_c_table/spec.yaml`](models/splayed_c_table/spec.yaml) · [`models/splayed_c_table/build.py`](models/splayed_c_table/build.py)
- **3D CAD Assembly (`.blend`)**: [`models/splayed_c_table/splayed_c_table.blend`](models/splayed_c_table/splayed_c_table.blend)
- **Shop Cut List, BOM & Assembly Sequence**: [`plans/splayed_c_table/cut_list.md`](plans/splayed_c_table/cut_list.md) · [`plans/splayed_c_table/bom.csv`](plans/splayed_c_table/bom.csv)

### 2. Smoked Walnut Stacked-Slat Pedestal Dining Table (`slatted_pedestal_dining_table`)

| Studio Hero Render (Cycles) | Exploded DFA Joinery View |
|---|---|
| ![Dining Table Studio Render](renders/slatted_pedestal_dining_table/studio_hero.png) | ![Dining Table Exploded DFA View](renders/slatted_pedestal_dining_table/exploded_dfa.png) |

- **Parametric Spec & Blender 5.3 Generator**: [`models/slatted_pedestal_dining_table/spec.yaml`](models/slatted_pedestal_dining_table/spec.yaml) · [`models/slatted_pedestal_dining_table/build.py`](models/slatted_pedestal_dining_table/build.py)
- **3D CAD Assembly (`.blend`)**: [`models/slatted_pedestal_dining_table/slatted_pedestal_dining_table.blend`](models/slatted_pedestal_dining_table/slatted_pedestal_dining_table.blend)
- **Shop Cut List, BOM & Assembly Sequence**: [`plans/slatted_pedestal_dining_table/cut_list.md`](plans/slatted_pedestal_dining_table/cut_list.md) · [`plans/slatted_pedestal_dining_table/bom.csv`](plans/slatted_pedestal_dining_table/bom.csv)

---

## Repository Structure

```text
furniture-cad/
├── data/          # Local reference photographs (git-ignored for EXIF/privacy protection)
├── docs/          # Product Requirements Document (docs/PRD.md) & engineering notes
├── models/        # Parametric piece specs, Blender scripts, and .blend / CAD exports
├── plans/         # Generated BOMs, cut lists, and step-by-step assembly guides
├── renders/       # Studio hero shots & exploded DFA joinery renders (Cycles)
├── scripts/       # CLI & operational helper scripts
├── src/           # Core Python modules (core/, tools/, agents/)
├── tests/         # Geometry, stock-sizing, and joinery unit tests
├── AGENT.md       # Agent operational manual & architectural guardrails
└── SECURITY.md    # Public repository data & EXIF privacy policy
```

---

## Getting Started

1. **Activate the Python Virtual Environment** (all packages are installed strictly inside `.venv`):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. **Configure Local Environment Variables**:
   ```powershell
   Copy-Item .env.example .env
   # Edit .env locally (never committed to git)
   ```
3. **Install Dependencies into `.venv`**:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
   ```
4. **Documentation**:
   - Read the full Product Requirements Document in [`docs/PRD.md`](docs/PRD.md).
   - Review public-repo privacy policies in [`SECURITY.md`](SECURITY.md).

---

## License

Released under the [MIT License](LICENSE).
