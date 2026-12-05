# Furniture Cad — Project Plan

Project tracking and status have been migrated to GitHub infrastructure to provide a live, conflict-free view of project progress and metrics.

- **Project Board**: [Furniture Cad Board](https://github.com/users/jkadoko/projects/3) (visualizes issues across Backlog, Ready (Unblocked), TDD In Progress, In Review, and Done columns).
- **Phases / Milestones**: [GitHub Milestones](https://github.com/jkadoko/furniture-cad/milestones) (shows completion status of Phase 1 through Phase 4).
- **What's Unblocked**: [Ready Issues](https://github.com/jkadoko/furniture-cad/issues?q=is%3Aopen+is%3Aissue+label%3Aready) (live view of issues that have all dependencies resolved and are ready for TDD).

---

## Document map

| Document | Purpose | When to consult |
|---|---|---|
| [`docs/PRD.md`](docs/PRD.md) | Product requirements, `US-XXX` user stories, `FR-XXX` specs | Before implementing any feature |
| [`.agent/memory/decisions.md`](../.agent/memory/decisions.md) | Architectural decision log | Before making structural or CAD trade-offs |
| [`AGENT.md`](../AGENT.md) | Operational rules, DFA carpentry standards, environment rules | Every session |
| [`SECURITY.md`](../SECURITY.md) | Public repository privacy & EXIF protection rules | Before committing or publishing assets |
| [GitHub Issues](https://github.com/jkadoko/furniture-cad/issues) | Vertical-slice work items with TDD acceptance criteria | Source of truth for active tasks |

---

## TDD workflow

Every slice follows this loop — no exceptions:

1. **Read** the GitHub issue acceptance criteria before writing implementation code
2. **Write failing tests first** in `tests/` — verify red state
3. **Implement** clean PEP 8 modules in `src/` until tests pass
4. **Run the full suite & linter** — zero regressions
5. **Verify visual/CAD artifacts** in headless Blender 5.3 (`renders/` and `plans/`)

### Branch naming
```text
feat/issue-N-short-description
```

### Local test run
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check src tests
```

---

## Milestone acceptance tests

Run these commands to confirm a phase is complete before moving to the next.

### Phase 1 — Core Parametric & DFA Foundation
```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python models/splayed_c_table/build.py -- --mode model
```

### Phase 2 — Blender Cycles Material & Render Rig
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python models/splayed_c_table/build.py -- --mode render-hero
```

### Phase 3 — BOM, Cut List & Exploded Views
```powershell
.\.venv\Scripts\python.exe scripts/export_plans.py --piece splayed_c_table
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python models/splayed_c_table/build.py -- --mode render-exploded
```

### Phase 4 — Multi-Piece Catalog & Showcase Pack
```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe scripts/export_plans.py --all
```

---

## Architecture quick-reference

```text
data/ (local-only reference photos, git-ignored)
  └──► models/<slug>/spec.yaml (parametric dimensions, parts, grain_axis, DFA joints)
         ├──► src/core/ (stock.py, spec.py, joinery.py) ──► tests/
         ├──► src/tools/bom_exporter.py ──► plans/<slug>/cut_list.md & bom.csv
         └──► src/tools/ (materials.py, blender_builder.py)
                └──► Blender 5.3 (--background)
                       ├──► models/<slug>/<slug>.blend
                       └──► renders/<slug>/studio_hero.png & exploded_dfa.png
```

**Architectural seams:**
- `PieceSpec` (`src/core/spec.py`) — Pure-Python declarative model decoupling furniture geometry, stock sizing, and BOM math from Blender's `bpy` runtime so unit tests run instantaneously in `.venv`.
- `blender_builder` (`src/tools/blender_builder.py`) — Consumes validated `PieceSpec` instances inside headless Blender 5.3 (`--background`) so open user Blender sessions are never disrupted.

---

## Constraints and gotchas

| Constraint | Detail |
|---|---|
| **Virtual environment only** | Always install and run Python packages via `.venv\Scripts\python.exe`; never install globally. |
| **Protect `data/` photos** | Never delete, modify, or commit raw photos in `data/` (preserves originals and prevents GPS/EXIF leakage). |
| **Isolated Blender runs** | Run CAD generation/renders via `blender.exe --background` unless explicitly asked to modify an active viewport scene. |
| **Blender 5.3 shader nodes** | Look up shader nodes by `node.type` (e.g., `BSDF_PRINCIPLED`), never localized node names. |

---

## Changelog

| Date | Change |
|---|---|
| 2026-12-05 | `docs/PROJECT_PLAN.md` created and linked to GitHub Project Board & Milestones |
