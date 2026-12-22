# Maxwell's Hoard

Local physical engineering for plate-like parts: steady heat conduction and plane-stress elasticity with finite elements. [Español](README.es.md)

![Maxwell's Hoard](app-icon.png)

## What it is

Maxwell's Hoard solves **steady heat conduction** and **plane-stress linear elasticity** for plate-like parts locally with quadratic finite elements. It reports the energy or force balance for each solve and provides analytical reference cases to check the solver.

Maxwell records the problem definition and assumptions with each saved calculation. Missing supports, heat paths or material properties needed for the calculation can produce questions.

## What it does

- **Problem model** (JSON, SI units, °C): rectangular profile with uniform thickness and rectangular regions for different materials, openings, heat sources (`power` W or `q` W/m³) or face convection. Face convection can also cover the whole plate. Thermal edges support fixed temperature, convection (`h`, `t_inf`), flux and insulation. Elastic edges support clamps, rollers (`fixed` with `dofs` set to `x` or `y`), total forces, pressure and free edges. The model also accepts gravity, probes and minimum or maximum requirements for quantities such as `max_temperature`, `region_avg_temperature:<id>`, `max_displacement`, `max_von_mises`, `safety_factor`, `mass` and probe values.
- **Solver** uses six-node triangles (T6) on a grid aligned to region edges and boundary segments, degree-4 integration and a sparse direct solve. Thermal results include temperature extremes and positions, region means and an **energy balance**. The balance compares heat sources and prescribed edge flux into the part with net heat leaving through edge and face convection and fixed-temperature edges. Elastic results include peak displacement and von Mises stress with positions, **force equilibrium**, and mass and a yield safety factor when defined. The equilibrium check sums applied forces and support reactions along each axis. Both include probe values. Field maps are available for solves with up to 30,000 elements.
- **Missing data become questions**: a part (or a separate piece of it) that can still move as a rigid body, a body with no heat path, a material without the property the physics needs → `needs-input` with the question to ask.
- **Analytical references** cover a cantilever beam (bending plus Timoshenko shear, mid-span bending stress), a uniformly heated square plate (double Fourier series) and a wall with fixed temperature and convection (thermal resistances). The beam and plate also test the response to a doubled load or heat source.
- **Mesh refinement study** uses ×1, ×2 and ×4 by default and reports changes between meshes. When the last three levels use the same refinement ratio, it reports convergence status and, for monotonically converging results, observed order, Richardson extrapolation and estimated error. Non-convergence can indicate a singular point or a mesh that is still too coarse. Stress peaks at re-entrant corners and at the ends of clamped edges are singular and can grow as the mesh is refined. Their magnitude depends on the mesh, which rules out using it to predict material failure at those points.
- **Variant comparison**: `{name, changes: {dotted.path: value}}`; list items are addressed by id or label (`regions.vent.x0`, `boundary.equipment.fy`). Verdicts against the requirements.
- **Design search (inverse design)** takes 1–3 parameters, an objective and requirements. It evaluates each combination on a grid of discrete parameter values and ranks feasible candidates on the search mesh. It rechecks finalists on a finer mesh by default, including any supplied held-out load cases. A recommendation is available when a finalist passes all checks. The trade-off frontier, when a second quantity is available, uses candidates that meet the requirements on the search mesh.
- **Geometry from Vulcan's Hoard** or an STL upload can replace a problem's profile while retaining its physics, materials, conditions and non-void regions. The importer converts openings into void regions at a reported sampling resolution and reports volume difference and through-thickness consistency.
- **Input checks** ask where heat leaves an unanchored body and request missing yield strengths when a safety-factor requirement is present. Refinement levels must increase and produce finer meshes. STL import checks for straight extrusion and rejects blind pockets, floors and tapered walls.
- **Records** save completed solves, mesh studies, variant comparisons, design searches and reference runs as JSON under `data/records` by default. They store the calculation input and compact output with the assumptions where applicable. Solve records omit field arrays.

Worked examples include vent layouts for a board with two heat sources and an 85 °C maximum temperature requirement (the right-hand vent fails), and a bracket compared in steel and aluminium at three thicknesses. The bracket search rejects its lightest finalist in the held-out checks, which include a 25 % heavier load.

## The page

Saved studies on the left, the part with its map in the middle, and its sizes, material, areas, edges and limits on the right. Every change is solved at once without saving it. **Save this calculation** keeps it as a study. Picking an area in the list or in the drawing marks it in both. **Variants** tries several values of a size, a material or a load, and finds the best design between two bounds. The whole problem is still there as JSON.

## Questions from other apps

- **Does it stand the heat?** With an STL and the watts it gives off, it works out the temperature in still air and how many watts it stands (`maxwell_stands_heat`).
- **Does it hold the weight?** With an STL and the kilos, it fixes one side, hangs the weight from the opposite one, and says how much it bends and how much it holds with a margin of 2 (`maxwell_holds_weight`).

Both are for parts of constant thickness; for other shapes they answer that it cannot be said. Plastic is taken as solid. The limit of each material is a first figure that can be changed in the question. Each answer is kept as a study linked to its part.

Press Space on a study to see it with its colour map. Studies come out as a Markdown report, a PNG image, JSON or CSV.

## Run

Requires Python 3.11 or later.

Windows:

```powershell
git clone https://github.com/Luissalet/MaxwellsHoard.git
cd MaxwellsHoard
python -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python -m maxwell   # http://127.0.0.1:5243
```

Linux and macOS:

```sh
git clone https://github.com/Luissalet/MaxwellsHoard.git
cd MaxwellsHoard
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m maxwell   # http://127.0.0.1:5243
```

For the tests, install `".[test]"` in the virtual environment and run `python -m pytest`. Pass `--port <port>` to `python -m maxwell` to change the loopback port.

Set `MAXWELL_DATA` to change the data directory used by the web app and the study tools. Set `VULCAN_URL` to point model imports at another base URL (default `http://127.0.0.1:5186`).

The web workbench uses the browser language for its Spanish and English controls. Open **Compare saved studies** to filter by name, select two solves with the same physics, and compare their values, units and signed differences without running the solver. The comparison puts the differences first, links each geometry revision, and downloads as CSV. A saved solve can recompute its field using the original input and refinement without creating another record. From a thermal solve, **Try another heat load** adds power across the plate or to a rectangular region and compares the new case with its base. The picker suggests the base solve and shows candidates with the same physics. From an elastic solve, **Try another force** adds a force in newtons to an edge or segment and compares the new case with its base. A comparison or design search can solve a saved variant using its recorded changes and refinement, with a link back to its source study. A heat load sweep tries several additional power levels across the plate and records the peak temperature and requirements verdict for each. The comparison shows input changes and can be saved with a family address that opens the results and links to both solves. From a saved solve, use the original refinement as the starting point for a convergence study, choose levels and quantities, and inspect results per mesh. Download the measurements as CSV or send them as a dataset.

## HTTP API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Service name (`maxwell-hoard`) and version |
| GET | `/api/materials` | nominal material library |
| GET | `/api/examples`, `/api/examples/{id}` | worked commissions |
| POST | `/api/check` | Validate a raw problem or `{problem}` with a coarse solve that is never saved |
| POST | `/api/solve` | `{problem, refine, field, save}`; `save: false` stores no study |
| GET | `/api/records/{id}/field.png` | colour map of a saved solve |
| POST | `/api/refinement` | `{problem, quantities, levels}` |
| POST | `/api/compare` | `{problem, variants, refine}` |
| POST | `/api/search` | `{problem, parameters, objective}` with optional `holdout`, `search_refine`, `check_refine`, `finalists` and `tradeoff` |
| POST | `/api/import` | Give one of `model_id` (Vulcan) or `stl_base64`. Optional `problem`, `resolution_mm` and `thin_axis`, plus `units` (`mm`, `cm`, `m`, `in`) and `name` for uploads |
| GET | `/api/references` | List analytical reference cases |
| POST | `/api/references/{case}` | Run a reference with optional `refine` query parameter |
| GET | `/api/records`, `/api/records/{id}` | saved studies |
| GET | `/api/studies/compare`, `/api/studies/compare.csv` | saved comparison or CSV |
| POST | `/api/records/{id}/mesh-study` | refine a saved solve with selected levels and quantities |
| GET | `/api/records/{id}/refinement.csv` | download mesh measurements as CSV |
| GET | `/api/studies/projects` | find Atlas projects by name |
| POST | `/api/records/{id}/power-sweep` | sweep additional whole-plate heat loads |
| POST | `/api/studies/compare/save` | save a comparison with a family address |
| POST | `/api/records/{id}/variant-solve` | solve and save a variant from its study |
| POST | `/api/records/{id}/elastic-case` | save a case with an additional edge force |
| GET | `/api/records/{id}/report.md` | download a Markdown study report |
| POST | `/api/records/{id}/thermal-case` | save a case with additional heat load and link its base |
| POST | `/api/studies/comparison/dataset` | send a comparison as a dataset |
| POST | `/api/records/{id}/replay` | recompute the field of a saved solve |
| GET | `/api/records/{id}/geometry.stl` | download the recorded STL revision |
| POST | `/api/family/from-variant` | receive a project geometry revision |
| POST | `/api/studies/{id}/publish`, `/api/studies/{id}/send/{action}` | publish or send a saved study |

`/api/check` returns its diagnosis in the response body with HTTP 200. For computation and import endpoints, problem errors return HTTP 422 with `{status, error, questions}` under `detail`. Schema errors use the framework’s validation detail.

For STL uploads with `units` other than `mm`, the importer interprets the `resolution_mm` value in the STL coordinate units.

## Limits

- Two-dimensional: plane stress for elasticity, in-plane conduction for heat (with optional face convection for boards and plates). No 3D solids, fluids, radiation (other than inside a convection coefficient), contact, buckling, plasticity, fatigue, transient or temperature-dependent properties.
- Geometry is rectangles (exact) or a stepped approximation of an imported profile; curved openings raise local peak stresses.
- Material values are nominal datasheet figures; confirm them for real parts. A convergent solver can still solve the wrong problem: the conditions are the engineer's responsibility, which is why they are always shown.

## Connection with Faustus and Hoard Hub

`faustus-plugin.json` registers Maxwell as a Faustus plugin. It declares an explicit web launch with an adaptable port. The Faustus button opens the shared panel with the current problem, variants and search draft (including incomplete JSON), plus the last operation, its exact request body and compact result. The conversation, model and tools stay in Faustus.

The manifest's `x-knowledge` block tells the family's central memory what this app knows: the kinds it writes (`record`); it emits no event. See the Hub's docs/KNOWLEDGE.md.

The panel uses `/api/copilot/info`, `/api/copilot/panel.js`, `/api/copilot/proxy` and `/api/copilot/launcher.js`. Use `MAXWELL_FAUSTUS_URL` or the shared `HOARD_FAUSTUS_URL` to select the preferred Faustus address. Use `HOARD_FAUSTUS_TOKEN` when the Faustus connection requires a token, and `HOARD_HUB_URL` to set the Hub address for fallback discovery.

A record, example or analytical reference can be opened by its family address. Comparing two solves links the model and revision of each geometry and the electronics design each study was attached to. A record detail can copy its address, show related family items, publish its result summary to central memory and retain confirmed destination links after sending measurements, turning a comparison into a dataset or attaching a studied enclosure to an electronic design. Comparison datasets carry both study addresses, their geometry revisions, the measured values and their differences. A study can download its Markdown report with the measurements, geometry and exact input and output, or save the same report as an Atlas project file. When sending a study, the project picker searches Atlas by name and fills its address, revision and scope. Manual entry remains available.

Import accepts a model ID or family address. The profile keeps the geometry reference and its revision. If a variant came from a project file revision, the study can retrieve the exact STL bytes. The project and scope carry over when editing the problem and saving another solve, so its measurements can be sent from the new record. An incoming project STL revision creates a saved thermal baseline with the supplied ambient temperature fixed on the outer edges and no applied heat sources.

MCP (stdio, `python -m maxwell.mcp_server`) exposes Maxwell tools independently of the web application. Tool discovery only returns the catalogue. A call goes to the app when it is open and is answered in place when it is closed; what an agent does is in the history of the app either way.

| Group | Tools |
| --- | --- |
| Pure reads (read-only hint, usable in Faustus Plan mode) | `maxwell_examples`, `maxwell_materials`, `maxwell_check` |
| Solving and studies | `maxwell_solve`, `maxwell_solve_variant`, `maxwell_power_sweep`, `maxwell_thermal_case`, `maxwell_elastic_case`, `maxwell_refinement`, `maxwell_refine_saved`, `maxwell_compare`, `maxwell_design_search` |
| References and geometry | `maxwell_verify_reference`, `maxwell_import_geometry` |
| Records | `maxwell_records`, `maxwell_compare_saved`, `maxwell_save_comparison`, `maxwell_replay_solve`, `maxwell_study_report`, `maxwell_refinement_csv` |
| Family handoffs | `maxwell_from_variant`, `family_delivery_get`, `maxwell_publish_study`, `maxwell_send_study`, `maxwell_send_comparison`, `maxwell_project_choices` |

`maxwell_solve` returns a compact result and record ID for a completed solve. `maxwell_import_geometry` accepts a model ID or a local `stl_path`. `maxwell_records` lists studies or reads a record by ID.

The manifest requests `plate-thermal-stress-check`, `measured-improvement` and `verification-loop` from the family's skill library. When a local shelf is available to the MCP server, it exposes `skills_list`, `skill_read`, `skills_library`, `skills_assign` and `skill-<slug>` prompts. The bridge reads the shelf under `MAXWELL_DATA_DIR` if set (default `data` next to the manifest) and can be disabled with `HOARD_SKILLS=0`. Manage the selection in the Hub's Skills tab.

## Project layout

| Path | Contents |
| --- | --- |
| `maxwell/fem.py`, `maxwell/model.py` | Finite-element solver and problem model |
| `maxwell/studies.py`, `maxwell/service.py` | Refinement, comparison, design search and records |
| `maxwell/geometry_import.py` | STL profile import |
| `maxwell/app.py`, `maxwell/static/` | HTTP API and web page |
| `maxwell/mcp_server.py` | MCP server |
| `maxwell/hoard_link/` | Shared Hoard family code |
| `tests/` | Test suite |
| `data/records/` | Default directory for saved studies |
| `docs/` | Research notes (Spanish) |

## Credits

The solver uses NumPy and SciPy (BSD licences). Maxwell runs without separate meshing or solver programs.
