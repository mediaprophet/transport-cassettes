# 04 — Showcase Studio Stage & `webizen-world` Boundary Contract

This document draws a **hard scope fence** between what belongs inside `mediaprophet/transport-cassettes` versus what belongs in the broader `webizen-world` open-world environment (`C:\github\webizen-website` + `C:\github\eco-intent`).

---

## 1. In-Scope for `transport-cassettes`: The Modular Studio & Depot Test-Apron

For a parliamentary staffer, fleet engineer, OEM body builder, or manufacturer evaluating the Transport Cassettes system, **full open-world biomes hurt clarity and bloat the repo**. What belongs inside `transport-cassettes` is a crisp, photoreal, hardware-focused **Studio & Depot Test-Apron**:

1. **Neutral Engineering Studio Stage (`catalogue.html` & `workbench.html`):**
   - Seamless matte concrete/cyclorama studio floor (`#D8DDE3` light mode / `#161E29` inspection mode) with crisp `1,000 × 920 mm` metric floor grid, soft directional key + cool rim lights, calibrated `H4` SSAO + CSM contact shadows, and an optional **Slide 5 ICD Cutaway Section Plane** (`load_hmc_section_cutaway`).
   - Dedicated **`JIG-PLN-1X1` Virtual Inspection Bench** inside `workbench.html` showing the `4× Ø24 mm` locating pins, corner load-cell readouts, and `±85 mm` CG target ring.
2. **Compact Depot Test-Apron (`play.html`):**
   - Clean, realistic industrial concrete apron (`~40 × 40 m`) with painted yellow bay markings, one **2-bay `DEP-ASR-CELL` showcase rack**, an overhead test **bridge gantry**, a `DEP-LVL-01` laser wheel-guide pad, and a `DEP-CIP-01` washdown bay stub — giving instant mechanical context for loading, swapping, crane-hoisting, A\* puzzle cycling, and testing Rules `A`–`AJ`.
   - Single-focus **Intermodal Transfer Dock Strip** adjacent to the apron displaying the active `HST-*` carrier (trawler deck cradle, ISO liner, air PMC pallet, helicopter hover sling, rail flatwagon, passive dolly, or AMR/UGV) for inspecting physical couplings without building a giant ocean or alpine mountain range inside the product site.
3. **What We Retire from `transport-cassettes`:**
   - Stop authoring fake low-poly biome props (`env-biome-alpine`, `env-biome-outback`, `env-biome-archipelago` pyramid mesas) inside `transport-cassettes`. Remove or archive them once `webizen-world` takes over full biome duties.

---

## 2. Out-of-Scope (Separate Repo): `webizen-world` Open-World Integration

The 5 regional biomes (**Victorian Alpine**, **Outback Red-Centre**, **Coastal Hinterland & Port**, **Metro Infrastructure**, **Indo-Pacific Archipelago**), eroded GIS heightfields (`webizen_gis_bg.wasm`), native flora/fauna (`C:\github\eco-intent`), weather/volumetric fog, and multi-kilometre logistics routes belong exclusively in **`C:\github\webizen-website`** (`webizen-world`).

### Zero-Coupling External Mount Contract

`webizen-world` consumes `transport-cassettes` purely as an **optional, content-addressed external guest pack** — zero commercial IP copied into `webizen-world`, zero open-world terrain code bloated into `transport-cassettes`:

```yaml
schema: webizen.external-equipment-pack/v1
packId: au.civics.transport-cassettes
manifestUrl: https://mediaprophet.github.io/transport-cassettes/data/game-catalog.json
q42VaultUrl: https://mediaprophet.github.io/transport-cassettes/data/game-catalog.q42
licence: CC-BY-NC-ND-4.0 OR Commercial NPV Licence (non-commercial evaluation only unless licensed)
requiresPoiesisHosts:
  - cab-chassis-n80-4x4-crew
  - cab-chassis-n45-urban
  - cab-chassis-f140-vocational
  - cab-chassis-f240-heavy-6x4
  - cab-chassis-fy320-twin-steer
  - cab-chassis-ev800-bev
  - commercial-fishing-trawler-workboat
  - coastal-roro-landing-barge
  - narrow-row-orchard-tractor
  - abattoir-cleanroom-dock-bay
  - iso-668-20ft-40ft-reefer-container
  - iata-pmc-air-cargo-pallet
  - utility-cargo-helicopter-sling
  - rail-skeletal-flatwagon-20ft
cartridgeBundles:
  rack_handling: assets/hmc/tc-rack-handling.hmc
  depot_robotics: assets/hmc/tc-depot-robotics.hmc
  campground_cds: assets/hmc/tc-campground-cds.hmc
  emergency_forestry: assets/hmc/tc-emergency-forestry.hmc
  coldchain_intermodal: assets/hmc/tc-coldchain-intermodal.hmc
  utility_power: assets/hmc/tc-utility-power.hmc
  clinical_comms: assets/hmc/tc-clinical-comms.hmc
  civil_grid_mining: assets/hmc/tc-civil-grid-mining.hmc
  un_sdg: assets/hmc/tc-un-sdg.hmc
materialsAtlas: assets/materials/tc-mat5-library.hmc
physicsEngineRef: pkg/sim/spine_slice_sim_bg.wasm
```

**Why this separation works:**
- `transport-cassettes` stays fast, credible, tightly scoped, and cleanly licensable (`< 250 MiB`).
- `poiesis` stays a clean library of real-world reusable vehicles/vessels/buildings (`CC BY-NC-ND 4.0`).
- `webizen-world` stays 100% general-purpose — and gains a rich, physically authentic modular truck & logistics simulation pack the moment it mounts that manifest.
