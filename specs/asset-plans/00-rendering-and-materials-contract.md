# 00 — Rendering, `MAT5` Materials, Texel Density & Budget Contract (`0.0.41.8`)

This contract replaces untextured flat-RGBA box-lofts with physically based, content-addressed **Holographic `.10d` v2 (`HOLO 0x0306` + `SKL2` + `AREF`/`INST` + `MAT5`)** rendering on the **`0.0.41.8` `webizen_world_bg.wasm`** (`15.07 MiB`) runtime, authored with **`Webizen AI Synth v0.0.41.37`** (1,300 morphisms).

---

## 1. Runtime Capabilities Targeted (`webizen_world_bg.wasm` `0.0.41.8`)

| Feature | Exact `webizen_world.d.ts` API | How `transport-cassettes` Uses It |
| --- | --- | --- |
| **Anvil Quality Ladder (`H0`–`H6`)** | `apply_anvil_runtime_tier(tier_u8)` | Desktop WebGPU defaults to **`H4` (High: CSM shadows, SSAO, SSR, IBL)**; integrated/WebGL2 scales gracefully to **`H2`**; low-memory devices drop to **`H0`/`H1`** without losing geometry correctness. |
| **Encoded PBR Textures (`<= 2K`)** | `load_texture_encoded(digest, mime, role, cutoff, encoded)` & `set_max_texture_dimension(2048)` | Streams shared albedo (`sRGB`), OpenGL tangent-space normal, ORM (`R=AO, G=Roughness, B=Metallic`), and alpha-cutout decals/grilles. |
| **Sparse Virtual Texturing (SVT)** | `register_svt_texture_slot(slot_id, w, h, mips)` & `evict_texture(sha256_hex)` | Keeps resident GPU VRAM bounded when browsing all 218 SKUs inside `catalogue.html` and `play.html`. |
| **Resident GPU Skinning (`SKL2`)** | `load_hmc_mesh(...)` + `bind_hmc_hydraulic_motion(...)` + `present_scene_activity(...)` | Removes the old Dec 4 `0x110` (`SKL2`) block — cranes, gullwings, outriggers, hinged doors, and drop-gates articulate directly from sealed `.hmc` bundles. |
| **Clustered Multi-Lights** | `cluster_light.wgsl` light setter API | Headlights, amber work beacons, bay floodlights, studio key/rim lights, and diegetic IP67 Tri-State LEDs (`Green`/`Amber`/`Red`). |
| **Ambient Occlusion & Shadows** | `set_shadows_enabled(true)`, SSAO radius/strength/samples | Grounds tyres, plinth feet, recessed ZIF docks, and crash-cage tubing so parts never look "pasted on". |
| **Section Cutaways** | `load_hmc_section_cutaway(...)` & `set_section_plane(...)` | Enables authentic Slide 5 ICD cutaway inspection (external frame vs. builder internal payload) inside `catalogue.html` and `workbench.html`. |

> **Background IP Note:** `webizen_world_bg.wasm`, `webizen_gis_bg.wasm`, `webizen_worker_bg.wasm`, and `qualia_webcivics_bg.wasm` are excluded Platform Background IP and must retain separate notices inside `site/pkg/`.

---

## 2. Synth `v0.0.41.37` Authoring Pipeline (Mandatory Morphisms)

Every production asset (replacing the old 2-section `loft` script) follows this pipeline:

1. **Exact CAD / Profile Geometry (`hypermedia.manifold.*`):**
   - `bevel` / `chamfer` (`2–6 mm` structural edges so specular highlights catch real corners)
   - `inset` & `solidify` (recessed door panels, louver vents, bulkhead bays, sheet-metal returns)
   - `revolve` (`interpolation="nurbs"`, `segs=24..32`) for tyres, hubs, pressure vessels, tank heads, hose reels, gauges, bollards
   - `extrude` along curved 3D paths for roll-cages, grab rails, hoses, exhaust stacks, and bumper bull-bars
   - `compile_structural_frame`, `drill_hole_stack_and_thread`, `synthesize_enclosure_features` for racks, plinths, and bolt flanges
   - `subdivide_catmull_clark` (1–2 levels, bounded) for smooth stamped truck cab panels, wheel arches, and aerodynamic crowns
2. **UV & Tangent Frame (`hypermedia.surface.*`):**
   - `unwrap_slim` (`mode="atlas"` for hard-surface industrial assemblies with crisp seams; `mode="slim"` where 1:1 UV01 is required)
   - `compute_mikktspace` for artifact-free tangent-space normal maps across mirrored panels
3. **Procedural Material Graphs & Cage Baking (`hypermedia.surface.*` + `synth_hero_materials`):**
   - `cook_material_graph` / `project_3d_pattern` (seamless brushed alloy, diamond-plate, powder-coat orange peel, tyre tread, corrugated steel)
   - `bake_mesh_maps_cage` (AO, curvature, world normal, thickness)
   - `generate_mesh_mask` (`edge_wear`, `dirt`, `dripping_rust`, `ao`, `curvature`) — subtle industrial patina, never sterile plastic
   - `height_to_normal` (`convention="opengl"`) & `validate_pbr_albedo` (physically plausible sRGB/metal reflectance bounds)
   - `export_packed_texture_set` (`preset="orm"`, `bit_depth=8`, `pad_uv_seams` dilation)
4. **Look-Dev Polish (`synth_auto_realism`):**
   - Apply surface PBR realism defaults (microfacet roughness variation, micro-AO, AgX tone mapping over ACES, Fresnel/clearcoat on painted cabs and laminated glass).
5. **Dual-Target Export & Verification:**
   - **Digital Twin / Web:** Seal `HOLO 0x0306` + `SKL2` + `MAT5` + `CBLD` provenance into `.10d` v2 / `.hmc`.
   - **1:24 Printable DFM:** Separate watertight solid branch (`minimum_wall_mm=1.2`, `max_overhang_deg=50`, `build_envelope_mm=[220,220,250]`, `0.25 mm` snap-fit clearance) → `.3mf` Core + `.q42` receipt.

---

## 3. Canonical 18-Material `MAT5` Shared PBR Library (`<= 2K` Maps)

All Transport Cassettes assets and shared sub-assemblies pull from **one compact 18-material library** (matching System Spec `.docx` finishes and Slide 4 utility-spine colour coding). Each material ships as a shared tiled PBR set (`1024 px` standard, `2048 px` hero trim/decal atlases) — **zero duplicated texture blobs per SKU**.

| Material ID | Display Name & Spec Basis | Base Albedo (sRGB) | Roughness | Metallic | Relief / Microstructure |
| --- | --- | --- | --- | --- | --- |
| `MAT-01-HT540-POWDER` | HT540 High-Tensile Steel (Powder-Coat Charcoal) | `#2F3740` | `0.48–0.62` | `0.70` | Fine orange-peel powder coat + edge-wear steel mask |
| `MAT-02-AL5083` | 5083-H116 / 6061-T6 Marine Alloy (Mill / Brushed) | `#B6BFC8` | `0.30–0.44` | `0.90` | Linear brushed grain, subtle anodized mottling |
| `MAT-03-SS316L` | 316L Sanitary Stainless Steel | `#CFD5DB` | `0.18–0.30` | `0.96` | Hairline #4 sanitary polish, weld heat-tint near seams |
| `MAT-04-SAFETY-RED` | Emergency / RFS Painted Alloy (Clearcoat) | `#B3261E` | `0.24–0.36` | `0.18` | Clearcoat automotive lacquer (`clearcoat=0.75`) |
| `MAT-05-DIAMOND-PLATE` | 5-Bar Alloy Checker / Tread Plate | `#9AA4AE` | `0.38–0.58` | `0.86` | Raised 5-bar normal/height relief + scuffed crests |
| `MAT-06-EPDM-SEAL` | EPDM / Platinum-Cured Silicone T-Slot Gasket | `#1B1F24` | `0.78–0.90` | `0.00` | Matte rubber extrusion ribs |
| `MAT-07-SANITARY-WHITE` | Food/Medical Gelcoat / White FRP Sandwich Panel | `#E4E8EC` | `0.26–0.38` | `0.04` | Subtle panel seams, low-gloss sanitary clearcoat |
| `MAT-08-U2-AMBER-THERM` | Tier U2 48 V DC / Thermal Bus Accent (Slide 4) | `#D98218` | `0.36–0.48` | `0.35` | Anodized/enamel copper-amber coding |
| `MAT-09-LAM-GLASS` | Laminated Cab / Lab Safety Glass | `#1C3042` | `0.04–0.08` | `0.05` | `transmission/IOR 1.52`, subtle dark tint & wiper sweep |
| `MAT-10-HOSE-RUBBER` | Braided Hydraulic Hose & Heavy Off-Road Tyre | `#1A1C1F` | `0.82–0.94` | `0.00` | Deep lugged tread (`225/90R17.5`) / woven hose sleeve |
| `MAT-11-BRASS-COUPLE` | Dry-Break Brass / Hard-Bronze Coupler & Shear Stud | `#C49B45` | `0.26–0.42` | `0.94` | Turned lathe rings + hex flats |
| `MAT-12-U1-COBALT-DATA` | Tier U1 Data/CAN-FD Spine Coding (Slide 4) | `#1F6BB8` | `0.34–0.46` | `0.25` | Satin anodized / jacketed conduit coding |
| `MAT-13-CHEVRON-REFLECT` | AS/NZS High-Vis Yellow/Black Hazard Chevron | `#E6B31E` | `0.22–0.34` | `0.10` | Prismatic retroreflective micro-grid |
| `MAT-14-LED-TRISTATE` | IP67 Tri-State Bay LED Lens (`G`/`A`/`R`) | State-driven | `0.10` | `0.00` | Emissive Fresnel diffuser dome (`Green`/`Amber`/`Red`) |
| `MAT-15-APRILTAG-FIDUCIAL` | Laser-Etched 316L AprilTag + UHF/NFC Plate | Atlas B&W | `0.32–0.45` | `0.55` | Crisp `36h11` fiducial atlas (`1024 px` sheet) |
| `MAT-16-ADG-PLACARD` | ADG Class 3 / Bio / Radiation / Static-Pad Atlas | Atlas | `0.30` | `0.05` | `2048 px` shared safety placard & stencil trim sheet |
| `MAT-17-SOLAR-NTYPE` | Walkable N-Type Monocrystalline Solar Skin | `#122338` | `0.14–0.22` | `0.40` | Crisp cell grid, busbar fingers, anti-slip ETFE texture |
| `MAT-18-CIVICS-TEAL` | UN SDG / Public Health / EV-800 Trim Accent | `#16798C` | `0.28–0.40` | `0.20` | Satin civic livery clearcoat |

*Note on Ecosystem Reuse:* For any generic building/site assets in `C:\github\poiesis` or open-world biomes in `C:\github\webizen-website`, reuse the existing 32-material catalog in `C:\github\ecopunk\materials` (`cotter_granodiorite_weathered`, `columnar_basalt_dark`, `eucalyptus_viminalis_ribbed_bark`, etc.).

---

## 4. Uniform Competition-Grade Texel Density, Triangle & Hosting Budgets

No "hero vs filler" downgrade: **every cartridge SKU, vehicle, host, and sub-assembly ships at uniform `512 px/m` texel density** (with `1024 px/m` inside Cab 1P cockpits and decal plates).

| Asset Class | LOD0 Tris | LOD1 Tris | LOD2 Tris | Texel Density | Texture Cap |
| --- | ---: | ---: | ---: | ---: | --- |
| **Shared Mechanical Sub-Assemblies (26)** | `600 – 4,500` | `250 – 1,500` | `80 – 400` | `512 px/m` | Shared `MAT5` + trim |
| **Truck Cab-Chassis + Interior (6)** | `40,000 – 65,000` | `14,000 – 22,000` | `4,000 – 6,500` | `512 px/m` (exterior), `1024 px/m` (dash) | `2048 px` max |
| **Intermodal Hosts (8)** | `18,000 – 55,000` | `6,000 – 16,000` | `2,000 – 4,500` | `512 px/m` | `2048 px` max |
| **All 218 Cartridges — Open Skids / Tanks / Clinical / Structural / Intermodal** | `26,000` | `8,600` | `2,200` | `512 px/m` | Shared `MAT5` + `2048 px` decals |
| **All 218 Cartridges — Reefers / Hazmat / Masts / Robotics** | `20,000` | `6,800` | `1,800` | `512 px/m` | Shared `MAT5` + `2048 px` decals |
| **All 218 Cartridges — Compact Enclosed Utility / Energy / Workshop** | `16,000` | `5,500` | `1,600` | `512 px/m` | Shared `MAT5` + `2048 px` decals |

- **GitHub Pages Hosting Hard Caps:** Every single published file `< 25 MiB`; total `_site/` `< 250 MiB`. Shared `MAT5` KTX2/WebP/PNG atlases + `AREF`/`INST` sub-assembly instancing keep all 218 competition-grade cartridges + 6 trucks + 8 hosts streaming cleanly inside budget (SVT evicts inactive textures automatically via `evict_texture`).
- **No Unreferenced Bloat:** Verify with `tooling/build_site.py` (zero `.glb`, all SHA-256 receipts recorded, link check `PASS`).
