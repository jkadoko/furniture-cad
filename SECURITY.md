# Security & Privacy Policy

## Public Repository Scope
**FurniCAD** is a public engineering and woodworking repository showcasing agentic photo-to-parametric Blender CAD workflows, Design for Assembly (DFA) carpentry models, cut lists, and Cycles renders.

## Sensitive & Private Data Protections
To keep this repository safe for public hosting:
1. **Raw Reference Photos (`data/`)**: Raw camera/phone photos (`PXL_*.jpg`, `IMG_*.jpg`, etc.) often embed personal EXIF metadata (such as GPS coordinates, timestamps, and device identifiers) or depict private spaces/showrooms. All contents of `data/` (except `data/.keep`) are excluded via `.gitignore`. If any curated reference image is ever promoted to `docs/` for side-by-side comparison, all EXIF metadata must be stripped first.
2. **Environment Variables & API Keys**: Secrets and machine-specific paths live strictly in `.env` / `.env.local` and are never committed. Always document required environment variables in `.env.example` with blank or safe placeholder values.
3. **Logs & Scratch Outputs**: Agent tool logs, Blender autosave backups (`*.blend1`, `*.blend2`), and local scratch directories (`tests-local/`, `docs-local/`, `tool-results/`) are git-ignored.

## Data Classification
| Asset Type | Location | Committed to Public Git? |
|---|---|---|
| Raw reference photographs | `data/` (local only) | **Never** |
| API keys & local machine config | `.env` (local only) | **Never** |
| Blender backup / temp files | `*.blend1`, `renders/tmp/` | **Never** |
| Parametric Python / `bpy` CAD code | `src/`, `scripts/`, `tests/` | **Yes** |
| Curated `.blend` / STEP / OBJ models | `models/` | **Yes** |
| Studio / room Cycles renders (EXIF-clean) | `renders/` | **Yes** |
| Cut lists, BOMs, & assembly plans | `plans/`, `docs/` | **Yes** |

## Reporting a Security or Privacy Issue
If you notice unintended metadata, credentials, or a security issue in this repository, please open a GitHub issue prefixed with **`[SECURITY]`** without posting sensitive details directly.
