# Transport Cassettes — Master Model & Asset Implementation Plans (`0.0.41.8`)

**Status:** Specification Baseline (all models `unassessed` — awaiting review and Golden 3-Piece Benchmark approval before any batch production)  
**Target Toolchain:** `Webizen AI Synth v0.0.41.37` (1,300 morphisms, RTX 5070 Vulkan, `synth-audit 0.1.0`) + `QualiaDB` / `Etalon` / `Hypermedia-Production` **`0.0.41.8`**  
**Web Viewer Runtime:** `webizen_world_bg.wasm` (`0.0.41.8`, `15.07 MiB`, WebGPU primary + WebGL2 fallback, **pure `.10d` v2 / `.hmc` / `.q42`, zero `.glb`, max 2K textures**)  
**Licensing & Vocabulary:** Dual licence (`CC BY-NC-ND 4.0` or Transport Cassettes Commercial NPV Licence). QualiaDB, Webizen, VibeScript, Etalon, Synth, Aether, Poet, Hypermedia-Production, and QAP Compiler remain **explicitly excluded Background IP**. Australian English (`en-AU`). Human-rights vocabulary only (**human rights**, **human dignity**, **human agency**, **natural person**, **moral and material interests of the author**, **Permissive Commons**).

---

## 1. Three-Way Architectural Separation (Scope & IP Fence)

To avoid conflating three distinct products — and to keep commercial IP boundaries clean — asset authoring and runtime hosting are split into three strict layers:

| Layer | Repository | Owns (In Scope) | Does NOT Own (Out of Scope) | Licence |
| --- | --- | --- | --- | --- |
| **1. Generic Made-World Library** | `C:\github\poiesis` (`qualia-poiesis`) | Real-world reusable objects independent of this system: 6 generic cab-chassis trucks, 8 generic maritime/air/rail/agri carriers, existing sheds/wharves/campgrounds/rail precincts. | Transport Cassettes proprietary rack/plinth/cartridge commercial licensing, NPV case, or 218-SKU catalogue. | `CC BY-NC-ND 4.0` |
| **2. Transport Cassettes System** | `C:\github\transport-cassettes` (`mediaprophet/transport-cassettes`) | The 11 source docs, NPV/SDG models, `RACK-*`, `PLINTH-STD-1X1`, `BLK-PRI-IP68`, `INT-SAC-*`, Layer-4 crowns/cranes/cyclers/drop-gate, **218 modular cartridges**, `1:24` `.3mf` print kits, 4-gate workbench, and a **focused Studio / Depot Test-Apron Configurator & Engineering Simulator**. | Full open-world Australian/Indo-Pacific biomes, GIS heightfields, native flora/fauna, weather worlds. | `CC BY-NC-ND 4.0` or Commercial NPV Licence |
| **3. Broader Open-World Host** | `C:\github\webizen-website` + `C:\github\eco-intent` | The 5 biomes (Alpine, Outback, Coastal, Metro, Archipelago), `webizen_gis_bg.wasm` terrain, `eco-intent` flora/fauna, towns, water, volumetric fog, and open-world play. | Transport Cassettes source specs or commercial licensing; mounts Layer 2 externally as an optional guest pack. | Separate Webizen / IntentEco licences |

---

## 2. Document Index

| Plan | File | Scope |
| --- | --- | --- |
| **00** | [`00-rendering-and-materials-contract.md`](00-rendering-and-materials-contract.md) | `0.0.41.8` `webizen_world_bg.wasm` rendering ladder (`H0`–`H6`), **18-material `MAT5` PBR library**, decal/placard/AprilTag atlas, texel density, triangle & MiB budgets, and `1:24` printable DFM contract. |
| **01** | [`01-shared-mechanical-subassemblies.md`](01-shared-mechanical-subassemblies.md) | **26 canonical `AREF`/`INST` mechanical sub-assemblies** with exact `(x_c, y_c, z_c)` mm coordinates from System Spec `T03`/`T07`/`T08`/`T40`/`T42`/`T43`, Onboarding Kit `T00`–`T01`, and Slides 3–6 & 9–10. |
| **02** | [`02-vehicles-racks-and-poiesis-hosts.md`](02-vehicles-racks-and-poiesis-hosts.md) | Generic platforms backlog for `C:\github\poiesis` (6 trucks + Cab 1P interiors, 8 intermodal hosts), **reuse audit of existing `poiesis` assets**, and the 5 Transport Cassettes racks (`RACK-N45`–`RACK-FY320-XL`). |
| **03** | [`03-cartridge-218-implementation-plan.md`](03-cartridge-218-implementation-plan.md) | Complete **218-SKU** uniform Competition-Grade visual, material, `AREF`, exterior hardware, `SKL2` rig, triangle-budget, and wave-order specification (plus machine-readable [`catalog-218-visual-specs.json`](catalog-218-visual-specs.json)). |
| **04** | [`04-studio-stage-and-webizen-world-boundary.md`](04-studio-stage-and-webizen-world-boundary.md) | In-scope **Studio & Depot Test-Apron** for `transport-cassettes` vs. the **out-of-scope / decoupled external mount contract** for `webizen-world`. |
| **05** | [`05-quality-gates-and-dossier-acceptance.md`](05-quality-gates-and-dossier-acceptance.md) | Ecopunk-aligned **193-row dossier adaptation**, hard **Anti-Box-Loft rejection rules**, `synth-audit 0.1.0` verification, and the **Golden 3-Piece Visual Benchmark Gate**. |

---

## 3. Uniform Competition-Grade Execution Order (No Hero/Filler Split)

Every single one of the **218 SKUs, 6 trucks, 8 intermodal hosts, 5 racks, and 26 shared mechanical sub-assemblies** is built to the **same Competition-Grade Standard** (`512 px/m` texel density, `16k–26k` LOD0 complexity-matched geometry, full `MAT5` PBR + cage-baked AO/curvature/edge-wear/normal/ORM, `SKL2` articulation, cutaway interior detail where applicable, and watertight `1:24` `.3mf`).

1. **Wave 0 — Runtime Upgrade Proof & Shared Foundation:** Swap the old Dec 4 `qualia_bg.wasm` (`20.12 MiB`) for `0.0.41.8` `webizen_world_bg.wasm` (`15.07 MiB`), verify **UV01 + `load_texture_encoded` + `SKL2` + SSAO + CSM shadows + clustered lights**, and author the **18-material `MAT5` library** + **26 shared `AREF` sub-assemblies** (Plan `01`).
2. **Wave 1 — 3-Piece Calibration Proof (Quality Checkpoint Only — Not a Higher Tier):** Build and visually verify 3 representative pieces (`REF-PLT-01` + `RACK-N80-S`, `FIR-PMP-01`, `CLD-HRT-01`) purely to prove our pipeline hits competition-winning visual fidelity before executing the exact same pipeline across every remaining wave.
3. **Waves 2–10 — Complete Family Rollout (Identical Quality Bar Across All 218 SKUs + Remaining 5 Cabs & 8 `poiesis` Hosts):** Execute every family wave (`Rack/Crown`, `Depot/Robotics`, `Campground/CDS`, `Emergency/Forestry`, `Cold-Chain/Intermodal`, `Utility/Power`, `Clinical/Comms`, `Civil/Grid/Mining`, `UN SDG`) at full Competition-Grade quality with `synth-audit 0.1.0` pure-CDP renders and dossier evidence.
4. **Separate Repo — `webizen-world` External Mount:** Only inside `C:\github\webizen-website` + `C:\github\eco-intent`, mount the sealed Transport Cassettes `.hmc`/`.q42` family bundles into the broader open-world biomes.
