# 05 — Quality Gates, Anti-Box-Loft Rules & Dossier Acceptance

Adapted directly from Ecopunk's reusable per-model standard (`C:\github\ecopunk\docs\planning\tech\assets\model-production-template\README.md`, **version `2026-10-24.2`**, pinned catalogue SHA-256 `c0cb76151bf5d0776afaae4d59d7427efb65633bf359d3f4c2bda83c361c91cb`), streamlined for made-world industrial CAD/PBR assets.

**Core Principle:** A file existing, passing compilation, or passing JSON schema validation is **never** proof of visual quality. Every model remains `unassessed` until actual rendered WebGPU/WebGL2 screenshots and engineering evidence pass review.

---

## 1. Hard Anti-Box-Loft Rejection Criteria

Any model exhibiting **even one** of the following defects is automatically **REJECTED** at visual review:

- **Flat untextured RGBA fills** on primary visible panels (must bind Plan `00` `MAT5` PBR maps with spatially varying roughness & micro-AO).
- **Knife-sharp `90°` box corners** with zero bevel/chamfer (`2–6 mm` bevels required on structural frames, enclosures, bumpers, and cabs so specular highlights read as solid metal/composite).
- **Floating / detached wheels, doors, latches, or hoses** (must anchor against exact mm datums in Plan `01` with contact AO).
- **Missing silhouette detail** — e.g., truck cabs without recessed glass/grille/mirrors/steps/lights, tanks without saddles/manways/valves/gauges, fire pumps without tubular frame/reel/manifold, reefer pods without evaporator/louvres/cam-door hardware.
- **Missing ICD fidelity** — no `PLINTH-STD-1X1` corner castings, no forklift tunnels, no `INT-SAC-ELC` recessed ZIF window, no IP67 Tri-State LED bezel, no AprilTag fiducials.
- **Stretched, mirrored-broken, or unpadded UVs** (must run `unwrap_slim` + `compute_mikktspace` + `pad_uv_seams`).
- **Over-saturated / unphysical albedo** (must pass `hypermedia.surface.validate_pbr_albedo`).
- **Oversized web files** (`> 25 MiB` single file or pushing `_site/` over `250 MiB`), any `.glb` file, or any `> 2048 px` texture.

---

## 2. Adapted Dossier Gate Rows (Mapped to Ecopunk `model-production-template`)

| Domain | Required Gate Evidence per Asset | Automated Tool / Check | Human Review |
| --- | --- | --- | --- |
| **ID (`ID-01..08`)** | Canonical SKU, `poiesis` vs `transport-cassettes` repo owner, dual-licence notice, exact source `.docx` table citation, whole/part inventory. | `.q42` SHACL validation | Technical |
| **KN (`KN-01..12`)** | Metric dimensions (`mm`), mass (`dry`/`wet kg`), `U` height, `48 V` watts, coupler tier, env class (`A+`..`D-EX`), `L0`–`L6` strata. | `query_sparql` over `game-catalog.q42` | Domain |
| **SRC (`SRC-01..08`)** | Editable native `.vibe` / CAD recipe, Synth `v0.0.41.37` SHA-256 build identity, reproducible output digest, zero JS/Playwright build steps. | `synth produce` determinism check | Technical |
| **GEO (`GEO-01..10`)** | Exact `(x_c, y_c, z_c)` mm datum fit on `JIG-PLN-1X1`, bevels/recesses, finite manifold normals, UV01 + MikkTSpace, clearance/equilibrium proofs. | `synth verify-outputs`, `audit_deadload_structural_equilibrium`, `audit_assembly_clearance` | Visual + Domain |
| **MAT (`MAT-01..08`)** | Shared `MAT5` PBR binding, cage-baked AO/curvature/edge-wear/normal/ORM (`<= 2K`), crisp decals/AprilTags/ADG placards, AgX tone mapping. | `validate_pbr_albedo` + `synth-audit 0.1.0` render | Visual |
| **RIG / ANIM** | `SKL2` articulated joint hierarchy, joint limits (`revolute`/`prismatic`/`telescopic`), named NLA clips (`stow`/`deploy`/`operate`/`service`). | `fit_and_verify_articulation_sweep` | Visual + Domain |
| **PRINT (1:24)** | Separate watertight DFM solid, `>= 1.2 mm` wall, `<= 50°` overhang, `0.25 mm` snap-fit plinth tolerance, `.3mf` Core + `.q42` receipt. | `certify_dfm_manifold` | Technical |
| **PERF / PKG** | LOD0/LOD1/LOD2 budgets (Plan `00`), WebGPU + WebGL2 dual-backend screenshot at `1280×800`, `0` console errors, `0` failed requests, `< 25 MiB`/file. | `synth-audit 0.1.0` pure-CDP + `build_site.py` | Visual Sign-Off |

---

## 3. Wave 1 — 3-Piece Pipeline Calibration Proof (Not a "Hero Tier")

Every asset across the entire 218-SKU catalogue, 6 trucks, 8 intermodal hosts, and 5 racks shares the **exact same Competition-Grade Standard** (`512 px/m` texel density, `16k–26k` LOD0 complexity-matched geometry, full `MAT5` PBR, `SKL2`, cutaway detail, `1:24` `.3mf`).

Before committing compute to Waves 2–10, build and present **3 representative calibration pieces** inside the `0.0.41.8` `webizen_world_bg.wasm` Studio/Apron stage (`H4` WebGPU + `H2` WebGL2) purely to prove the production pipeline genuinely wins on visual craft:

1. **`REF-PLT-01` (`cab-chassis-n80-4x4-crew` + `RACK-N80-S`):** Full exterior + Cab 1P interior + `225/90R17.5` DRW wheels/suspension + 3× `SUB-17` bay slices + Slide 4 colour-coded `SUB-18` spine + `SUB-20` ADR tailframe + `ROF-SOL-01` / `CRN-GNT-01`.
2. **`FIR-PMP-01` (Open Tubular Crash-Cage Skid on `PLINTH-STD-1X1`):** Real tubular frame, engine/pump block, twin hose reels, brass manifold & gauges, `INT-SAC-ELC`/`FLD`, AprilTags, Tri-State LED, subtle wear/edge patina.
3. **`CLD-HRT-01` (Insulated Sanitary Cold-Chain Reefer on `PLINTH-STD-1X1`):** White FRP sandwich panels, stainless corner guards, recessed cam-latch doors w/ EPDM gasket, front evaporator plenum & louvres, sanitary dry-break couplers, crisp food-grade decals.

**Required Deliverable at Wave 1:** 4 rendered shots per piece (front 3/4, rear 3/4 showing spine/ZIF bulkhead, close-up macro of `INT-SAC-ELC` / hardware detail, and Slide 5 cutaway view) + WebGPU/WebGL2 `synth-audit` receipt. **Once approved, run the identical Competition-Grade pipeline across ALL remaining Waves 2–10 with zero quality drop.**
