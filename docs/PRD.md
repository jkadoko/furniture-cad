# One-pager: FurniCAD

## 1. TL;DR
**FurniCAD** is an open-source, agentic furniture design and manufacturing pipeline that converts reference photographs (`data/`) of existing furniture pieces into shop-ready, parametric 3D CAD assemblies in Blender via Python (`bpy`) and the Blender MCP server. Built at the intersection of mechanical engineering, computational CAD, and fine woodworking—complementing the physical furniture builds showcased on [jonahkadoko.com](https://jonahkadoko.com)—FurniCAD enforces **Design for Assembly (DFA)** carpentry principles (standard lumber sizing, self-aligning joinery, repeatable fasteners, and knockdown hardware) while producing exploded assembly diagrams, bills of materials (BOMs) / cut lists, and portfolio-grade Blender Cycles renders for makers, engineering colleagues, and site visitors.

---

## 2. Goals

### Business & Portfolio Goals
- **Showcase End-to-End Engineering + AI Execution**: Demonstrate to `jonahkadoko.com` visitors, makers, and engineering colleagues how mechanical engineering rigor (tolerance stack-ups, DFA/DFM, parametric modeling) combines with multimodal AI agents and MCP tool orchestration to produce physical, buildable products.
- **Publish a Clean, Reusable Open-Source Pipeline**: Maintain a public-ready repository where parametric joinery libraries, Blender rendering rigs, cut-list generators, and final piece showcases are reproducible and safe to share publicly without leaking raw photo EXIF/GPS data.
- **Bridge Digital Design to Physical Shop Builds**: Directly feed real workshop builds featured in the `jonahkadoko.com` furniture gallery, closing the loop from reference photo → parametric CAD → cut list → finished hardwood furniture.

### User Goals
- **Builder / Creator (Jonah)**: Drop one or more reference photos of an inspiring furniture piece into `data/`, collaborate with an AI agent to infer proportions and decompose parts, automatically synthesize DFA-compliant carpentry joinery in Blender, inspect visual quality via Cycles renders, and walk into the shop with an accurate cut list and assembly sequence.
- **Site Visitors & Engineering Colleagues**: Explore clear visual progressions (studio render → exploded DFA joinery view → BOM/cut list → physical build), inspect clean modular Python/`bpy` code, and verify engineering trade-offs behind each joint and part dimension.

### Non-Goals
- **Monolithic Mesh Photogrammetry / Sculpting**: FurniCAD does *not* generate unstructured 3D triangle soups (e.g., raw NeRF/Gaussian splat meshes that cannot be cut on table saws, routers, or track saws). Every component must be a discrete, dimensionally accurate solid body representing real stock.
- **Full Structural FEA Solver Inside Blender**: Basic span, grain-direction, and joint sanity checks are in scope, but full finite-element stress analysis remains external to this v1 pipeline.
- **Hosted Multi-Tenant SaaS Web App**: FurniCAD v1 operates as a local, reproducible CLI + agentic MCP workflow publishing static renders, CAD files, and Markdown/PDF build plans to the repository and `jonahkadoko.com`.

---

## 3. User stories
- **[US-001]** As the **Furniture Builder & Mechanical Engineer**, I want to drop new reference photos into `data/` (single or multi-angle) and have the pipeline catalog and group them by furniture piece without modifying or exposing my original camera files, so that I can continuously expand my design backlog safely.
- **[US-002]** As the **Furniture Builder**, I want an agentic workflow to estimate overall envelope dimensions (height, width, depth) anchored by ergonomic furniture standards and decompose the photo into discrete wooden and hardware components, so that I don't spend hours manually reverse-engineering proportions from perspective images.
- **[US-003]** As the **Furniture Builder**, I want every part modeled parametrically using standard surfaced lumber and sheet-good thicknesses with **Design for Assembly (DFA)** joinery (dowels, splines, dadoes/rabbets, pocket holes, floating tenons, and threaded knockdown inserts), so that glue-ups are self-aligning, clamping is straightforward, and large pieces can move through doorways.
- **[US-004]** As the **Furniture Builder**, I want automated generation of a **Cut List, Bill of Materials (BOM), and Exploded Assembly Guide** directly from the Blender scene metadata, so that shop dimensions never drift out of sync with the 3D model.
- **[US-005]** As a **Site Visitor or Engineering Colleague** coming from `jonahkadoko.com`, I want to view photorealistic Blender Cycles renders alongside exploded joinery callouts and clean parametric Python architecture, so that I can quickly evaluate both aesthetic craftsmanship and engineering depth.
- **[US-006]** As an **Open-Source Contributor / Maker**, I want to adjust high-level parameters (e.g., table length, top thickness, wood species, slat count) in a piece's configuration and regenerate the 3D assembly, renders, and cut list in one command, so that I can adapt a piece to my own room dimensions.

---

## 4. Functional requirements

### P0 — Core Pipeline & DFA Modeling (MVP)
- **[FR-001]** **Non-Destructive Photo Ingestion & Piece Manifest**: Scan `data/` to inventory reference images, group multi-view photos belonging to the same furniture piece into a structured manifest (without deleting, moving, or committing raw photos), and support incremental additions as new photos are dropped into `data/`.
  - **Notes**: Raw phone images (`PXL_*.jpg`, `IMG_*.jpg`) remain strictly local via `.gitignore` to protect GPS/EXIF privacy and third-party showroom copyrights. A tracked piece specification (`models/<piece_slug>/spec.yaml` or `.json`) stores only derived dimensions, part hierarchies, and non-sensitive metadata.
- **[FR-002]** **Multimodal Proportion & Part Decomposition**: Analyze reference images alongside ergonomic furniture priors (e.g., 18" seat/bench height, 24"–26" C-table/side-table height, 30" dining table height, 32"–36" credenza height) to propose a structured part tree with bounding dimensions, grain direction, wood species, and candidate joinery for human-in-the-loop review.
  - **Notes**: Perspective foreshortening in single photos makes pure pixel scaling ambiguous; anchoring against standard ergonomic heights and nominal stock thicknesses turns an under-constrained vision problem into an accurate engineering estimate that the user can approve or tweak before CAD generation.
- **[FR-003]** **Parametric Blender (`bpy` + MCP) Component Engine**: Generate clean, manifold 3D solid geometry for each discrete furniture part inside Blender using Python scripts and interactive Blender MCP inspection (`get_scene_info`, `execute_blender_code`, `look`).
  - **Notes**: Each board, slat, panel, leg, or hardware pull must be a named Blender object carrying custom properties (`part_id`, `material`, `grain_axis`, `nominal_stock`, `cut_length`, `cut_width`, `cut_thickness`, `quantity`) with bevel/chamfer edge modifiers reflecting real router/sandpaper edge breaks (e.g., 1/16"–1/8" roundover).
- **[FR-004]** **Design for Assembly (DFA) Carpentry Joinery Library**: Provide reusable parametric Python builders for shop-friendly, self-aligning woodworking joints and standard stock constraints:
  1. *Standard Stock Snap*: Map thicknesses to real surfaced hardwood/plywood dimensions (e.g., 1/2", 3/4", 4/4 S4S -> 0.75", 5/4 -> 1.0", 8/4 -> 1.75").
  2. *Self-Aligning Wood Joints*: Dowel pin arrays, through/blind splines (e.g., contrasting maple/walnut splines), dadoes, rabbets, half-laps, bridles, and floating/mortise-and-tenon joints with configurable glue clearance (`0.005"`–`0.015"`).
  3. *Fastener & Knockdown DFA*: Pocket-hole recesses, figure-8 / Z-clip tabletop movement fasteners (allowing seasonal cross-grain wood expansion), and threaded inserts with machine bolts for heavy bases/pedestals.
  - **Notes**: Traditional showroom furniture often hides factory-only CNC/festool fixtures or fragile miter-only glue joints. Enforcing DFA rules (minimizing unique part counts, adding positive registration features so parts cannot shift during clamping, and designing sub-assemblies that clamp flat) ensures every modeled piece is genuinely enjoyable and reliable to build in a solo workshop.
- **[FR-005]** **Photorealistic Studio & Room Cycles Renderer**: Configure reusable Blender Cycles lighting, camera, and procedural PBR wood/metal shader rigs (realistic walnut, white oak, hard maple, whitewashed ash, brushed steel/brass with proper UV alignment along each board's `grain_axis`) to output high-resolution hero and three-quarter renders to `renders/<piece_slug>/`.
  - **Notes**: Incorrect grain direction (e.g., end-grain texture mapped onto a long edge) immediately breaks realism and misleads builders. Tying UV projection directly to the part's parametric `grain_axis` guarantees both visual photorealism and structural accuracy.

### P1 — Shop Documentation & Visual Assembly Verification
- **[FR-006]** **Automated Cut List & Bill of Materials (BOM) Generator**: Traverse the Blender scene's custom part properties to export a deterministic Markdown/CSV BOM and grouped cut list (`plans/<piece_slug>/cut_list.md`) listing part labels, quantities, rough vs. final dimensions, wood species, board-foot / sheet-good totals, and hardware counts.
  - **Notes**: Generating the BOM directly from the 3D CAD scene establishes a single source of truth—eliminating manual transcription errors between CAD and the table saw.
- **[FR-007]** **Exploded Assembly View & Sequence Renderer**: Programmatically offset sub-assemblies along their assembly vectors (with optional dashed alignment axes and part callout labels) to render clear exploded views (`renders/<piece_slug>/exploded.png`) paired with step-by-step sub-assembly instructions.
  - **Notes**: Following classic DFA methodology (sub-assembly modularization, bottom-up or flat-reference assembly order), exploded views let both the builder and portfolio reviewers immediately verify how joints register and lock together without internal collisions.
- **[FR-008]** **Agentic Visual Self-Correction Loop**: Use Blender MCP viewport/render captures (`look`) compared against the original `data/` reference photo and geometric interference checks (bounding-box / boolean overlap tests between mating solids) to iteratively refine proportions, joint clearances, and camera framing.
  - **Notes**: Closing the visual + geometric feedback loop prevents floating boards, intersecting non-mating parts, or awkward aspect ratios before presenting outputs to the user.

### P2 — Portfolio Publishing & Ecosystem Extensions
- **[FR-009]** **Sheet-Goods & Board Nesting Optimizer**: Calculate 2D cut-layout diagrams for plywood panels (4'x8') and rough lumber boards accounting for saw kerf (`0.125"`) and grain orientation.
  - **Notes**: Minimizes material waste and provides an immediate shopping list before heading to the hardwood dealer.
- **[FR-010]** **2D Orthographic Shop Drawings & Portfolio Export Pack**: Export dimensioned front/side/top orthographic SVG/PDF drawings alongside a structured showcase bundle (hero render, exploded render, DFA engineering highlights, BOM summary) ready for publishing articles on `jonahkadoko.com`.
  - **Notes**: Directly supports technical storytelling for site visitors, makers, and engineering colleagues by packaging design rationale and visual artifacts cleanly.

---

## 5. User experience
- **Step 1 — Capture & Drop**: User photographs an interesting furniture piece (e.g., splayed walnut/maple C-table, stacked-slat dining table, or mitered 4-door credenza) and places the `.jpg` file(s) into `data/`.
- **Step 2 — Intake & Decomposition Review**: User invokes the FurniCAD workflow on a selected piece. The agent inspects the photo(s), proposes overall dimensions, wood species, part breakdown, and a DFA joinery strategy (e.g., *"Replace fragile butt miters on the credenza carcass with rabbeted spline miters + internal pocket-screw cleats; attach dining tabletop to slatted pedestals via figure-8 fasteners and threaded knockdown inserts"*). User approves or tweaks key dimensions.
- **Step 3 — Parametric Modeling & Verification**: The agent writes modular parametric Python/`bpy` code, builds the multi-part assembly in Blender via MCP, runs interference/clearance checks, inspects viewport angles, and refines proportions.
- **Step 4 — Render & Plan Generation**: The pipeline renders high-resolution Cycles studio + exploded views into `renders/<piece_slug>/` and exports `plans/<piece_slug>/cut_list.md` + assembly steps.
- **Step 5 — Build & Showcase**: User builds the piece in the workshop using the generated plans and publishes the CAD story, exploded joinery visuals, and finished build photos to GitHub and `jonahkadoko.com`.

---

## 6. Narrative
On Saturday afternoon, Jonah spots a striking walnut-and-maple cantilevered side table with splayed vertical slats bridged into the tabletop. He snaps a photo on his phone and drops it into `furniture-cad/data/`. Opening his workspace, he points FurniCAD at the new photo. Within moments, the agent identifies the piece's visual signature—a rounded-corner dark walnut top, ten fanned hard-maple vertical slats per side locked into through-splines along the top edges, and twin walnut runner feet tied together by maple stretchers—and proposes a DFA-optimized build plan: standard 4/4 walnut for the top and feet, rip-cut 1/2" maple slats, angled stopped dadoes in the bottom runners for foolproof slat spacing during glue-up, and stepped through-notches in the walnut top so every slat self-registers to the exact splay angle without complex clamping cauls.

Once Jonah approves the spec, FurniCAD drives Blender via Python and MCP, constructing every individual board with true grain alignment, realistic edge roundovers, and zero unintended part collisions. Minutes later, `renders/splayed_c_table/` holds a crisp studio Cycles hero shot and an exploded joinery diagram that looks straight out of an industrial design monograph, while `plans/splayed_c_table/cut_list.md` lists exact board-foot requirements and milling dimensions. Whether a fellow woodworker clones the repo to build the table, or an engineering colleague visiting `jonahkadoko.com` inspects how multimodal AI + DFA principles turned a casual smartphone photo into manufacturing-ready CAD, the craftsmanship and systems thinking speak for themselves.

---

## 7. Success metrics
- **Zero-Drift Manufacturability**: 100% of modeled furniture pieces consist exclusively of discrete, manifold solid parts mapped to real stock thicknesses with explicit, collision-free DFA joinery (zero unbuildable floating or intersecting geometry).
- **DFA Efficiency Score**: Every piece design minimizes unique part types where symmetry allows, includes self-registering alignment features for glue-ups, and accounts for seasonal wood movement on solid-wood panels wider than 10".
- **Catalog Throughput**: Successfully model, render, and generate shop-ready cut lists + assembly plans for at least **3 reference pieces** from `data/` in initial milestones, with adding a new piece taking **< 30 minutes** of active human review time.
- **Visual & Portfolio Quality**: Studio and exploded Cycles renders achieve clean lighting, accurate grain orientation on 100% of wooden parts, and 1080p+/4K portfolio resolution suitable for `jonahkadoko.com` feature articles.
- **Public Repo Safety**: 0 raw `data/` photos, EXIF GPS coordinates, or credentials ever committed to Git history (`100%` pass rate on `data-security` / `maintain-repo` checks).

---

## 8. Milestones & sequencing

```mermaid
flowchart LR
    M1["Phase 1: Core Parametric & DFA Foundation"] --> M2["Phase 2: Blender Cycles Material & Render Rig"]
    M2 --> M3["Phase 3: BOM, Cut List & Exploded Views"]
    M3 --> M4["Phase 4: Multi-Piece Catalog & Portfolio Pack"]
```

- **Phase 1 — Foundation & Core DFA CAD Engine (MVP Core)**
  - Finalize repo structure, `.venv` Python package configuration (`pyproject.toml`), and piece manifest schema (`FR-001`).
  - Implement core parametric lumber primitives and initial DFA joinery generators (dowels, splines, dadoes/rabbets, pocket holes, threaded knockdown inserts) with unit tests (`FR-003`, `FR-004`).
  - Complete end-to-end Pilot Piece #1 from `data/` (e.g., Walnut & Maple Splayed-Slat C-Table) via photo decomposition + Blender MCP (`FR-002`, `FR-008`).
- **Phase 2 — Studio Cycles Rendering & Material Library**
  - Build procedural grain-aligned PBR wood shaders (walnut, maple, oak, painted/whitewashed ash) + metal hardware shaders and reusable 3-point studio / warm room lighting rigs (`FR-005`).
- **Phase 3 — Shop Outputs: Cut Lists, BOMs & Exploded Assembly Views**
  - Build automated scene-to-BOM/cut-list exporter (`FR-006`) and programmatic exploded-assembly camera/offset rig with assembly steps (`FR-007`).
- **Phase 4 — Catalog Expansion & `jonahkadoko.com` Showcase Bundles**
  - Model additional pieces from `data/` (e.g., Stacked-Slat Pedestal Dining Table, Mitered 4-Door Credenza), add cut nesting (`FR-009`) and 2D orthographic drawings / portfolio showcase exports (`FR-010`).
