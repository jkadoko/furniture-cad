# Decision Log

| Date | Topic | Decision | Context |
|------|-------|----------|---------|
| 2026-12-05 | Project Identity | Name project **FurniCAD** (`furnicad`) | Reflects parametric CAD rigor applied to custom furniture builds showcased on `jonahkadoko.com`. |
| 2026-12-05 | Public Repo Privacy (`data/`) | Keep `data/*` excluded via `.gitignore` (except `data/.keep`) and never delete user photos | Raw reference photos (`PXL_*.jpg`, `IMG_*.jpg`) may contain personal GPS/EXIF metadata or showroom imagery; public repo tracks code, parametric specs, clean renders, and build plans. |
| 2026-12-05 | Modeling Paradigm | Parametric discrete solid parts (`bpy` + Blender MCP) with DFA carpentry joinery instead of monolithic mesh reconstruction | Ensures every piece has true grain orientation, standard lumber thicknesses, self-aligning assembly joints, and automated BOM/cut-list extraction. |
