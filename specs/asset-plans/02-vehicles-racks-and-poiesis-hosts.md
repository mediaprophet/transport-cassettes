# 02 — Vehicles, Scalable Racks & Generic `poiesis` Host Platforms

This plan enforces the **3-way repository separation**:
- **Generic real-world vehicles & intermodal carriers** belong in **`C:\github\poiesis`** (`qualia-poiesis`, `CC BY-NC-ND 4.0`, zero Transport Cassettes commercial licensing).
- **Transport Cassettes modular racks (`RACK-*`)** belong in **`C:\github\transport-cassettes`** (dual `CC BY-NC-ND 4.0` / Commercial NPV Licence), composed by instancing Plan [`01`](01-shared-mechanical-subassemblies.md) `SUB-17` (`1,070 mm` bay slice) + `SUB-18` (Layer-2 spine) + `SUB-19` (`ADP-CH-UNI`) + `SUB-20` (ADR tailframe).

---

## 1. Generic Cab-Chassis Truck Backlog (`C:\github\poiesis`, `CC BY-NC-ND 4.0`)

OEM-agnostic Australian cab-chassis references — **stamped sheet-metal cabs (`subdivide_catmull_clark`), recessed glass & grilles, LED headlamp clusters, side mirrors, snorkels/intakes, ladder-frame rails (`HT540`), fuel/AdBlue tanks, mudguards, `SUB-21` wheels/tyres, `SUB-22` leaf/air axles, and driveable Cab 1P interiors** (steering wheel, dash cluster, gear lever, seats, mirror views, interactive tablet screen).

| `poiesis` Slug (Proposed) | Ref Class & Key Dimensions (mm) | Exterior & Underbody Detail | Cab 1P Interior Detail | Target LOD0 Tris | Status |
| --- | --- | --- | --- | ---: | --- |
| `cab-chassis-n80-4x4-crew` *(Wave 1 Calibration Proof)* | `VEH-N80-4X4` (`REF-PLT-01`: 8.0 t 4×4 Crew, `T03`): WB `3,395`, OAL `5,990`, FOH `1,085`, ROH `1,510`, rails `230×70×5` (`850 mm` outer), front width `2,040`, DRW rear `2,110` (`1,650` track), frame H `904–1,012`, `140 L` diesel RHS / `14 L` AdBlue LHS | 4-door crew cab, twin-step grab bars, bull-bar option, 4×4 locking front hubs, `225/90R17.5` DRW rear tyres, raised air intake snorkel, LHS PTO opening, `2× 80D26L` battery box | Dual bench/bucket seats, RHD dash pod, tach/speed/air/diff-lock gauges, 9-speed AMT shifter, `IOT-RCK-CORD` cab tablet | `58,000` | `unassessed` |
| `cab-chassis-n45-urban` | `VEH-N45-URB` (4.5–6.5 t narrow 4×2/AWD): width `1,900–1,950`, rail span `700–750`, turn circle `10.5 m` | Compact tilt day cab, single low entry step, low-profile urban bumper, `16"` tyres | Narrow RHD day-cab dash, compact console, high-vis windscreen view | `40,000` | `unassessed` |
| `cab-chassis-f140-vocational` | `VEH-F140-VOC` (11–17 t medium 4×4/4×2): width `2,450`, rail span `840` | Tall vocational cab, air-tank manifold on rail, front/rear bogie hi-rail mount brackets (`RAL-HIR-01`), fold-down side catwalks | Air-ride seats, PTO/air-pressure gauges, hi-rail catenary mode toggle switch | `50,000` | `unassessed` |
| `cab-chassis-f240-heavy-6x4` | `VEH-F240-ISO` (17–26 t heavy 6×4): width `2,480`, rail span `840`, `400 L` fuel | Heavy sleeper/day cab, roof aero deflector, tandem drive bogie (`6×4`), heavy air-dryer & dual fuel tanks | Wide heavy-duty dash, trailer EBS/brake valve controls, air-suspension dump switch | `56,000` | `unassessed` |
| `cab-chassis-fy320-twin-steer` | `VEH-FY320-8X4` (26–32 t twin-steer 8×4): width `2,480`, WB `5,100–6,700`, `450 L` fuel | Twin-steer front axles (`4×` steer wheels + tandem rear), dual air/fuel tanks, twin exhaust stack option | Wide flagship cab interior, twin-axle steering & load-share screen | `64,000` | `unassessed` |
| `cab-chassis-ev800-bev` | `VEH-EV800-NXT` (800 V BEV / H2 Fuel-Cell, 9–16 t): rail span `850` | Aerodynamic flush-grille cab, camera side-mirrors option, under-frame orange HV battery enclosures (`800 V`), CCS2 charge port flap, teal/white livery | Digital glass cockpit, kW regen gauge, `PWR-GWY-2448` bidirectional bus panel | `48,000` | `unassessed` |

---

## 2. Transport Cassettes Scalable Racks (`C:\github\transport-cassettes`)

Zero duplicated geometry — every rack is an `AREF`/`INST` assembly built from Plan [`01`](01-shared-mechanical-subassemblies.md) (`SUB-17` slices + `SUB-18` spine + `SUB-19` flex/web-shear brackets + `SUB-20` ADR tailframe):

| Rack ID | Target Vehicle | Grid & Bays | Envelope (`T04`, mm) | Composition (`AREF` Instances) | Compatible Layer-4 & Cyclers |
| --- | --- | --- | --- | --- | --- |
| `RACK-N45` | `VEH-N45-URB` | `2×2` or compact `3×2` (`4–6` bays) | `2,200–3,200 L × 1,900–1,950 W` | `2–3× SUB-17` (narrow variant `820 mm` bay) + `2× SUB-18` + `CA-750` `SUB-19` + `SUB-20` | `ROF-SOL-01`, `CYC-FIF-01`, passive dolly |
| `RACK-N80-S` *(Wave 1 Calibration Proof)* | `VEH-N80-4X4`, `VEH-EV800-NXT` | `3×2` (`6` bays + Tier-0 belly) | `3,200 L × 2,150 W` | `3× SUB-17` + `3× SUB-18` + `CA-850` `SUB-19` + `SUB-20` | `ROF-SOL-01`, `ROF-SPR-01`, `CRN-GNT-01`, `CYC-ELV-1X1`, `CYC-GAT-AFT` |
| `RACK-F140-M` | `VEH-F140-VOC` | `4×2` (`8` bays) | `4,250 L × 2,450–2,480 W` | `4× SUB-17` + `4× SUB-18` + `CA-850+5mm` `SUB-19` + `SUB-20` + side catwalks | `CRN-GAP-01`, `CYC-GRD-XY`, `CYC-LOP-XZ`, `RAL-HIR-01` |
| `RACK-F240-L` | `VEH-F240-ISO` | `6×2` (`12` bays, ISO 20-ft) | `6,058–6,250 L × 2,480 W` | `6× SUB-17` + `6× SUB-18` + ISO 1161 corner castings + dual distribution hubs | `CYC-MAT-XYZ`, `CRN-GAP-01`, hook-lift whole-rack drop |
| `RACK-FY320-XL` | `VEH-FY320-8X4` | `7×2` or `8×2` (`14–16` bays) | `7,300–8,400 L × 2,480 W` | `7–8× SUB-17` + dual articulated subframe joints + `7–8× SUB-18` | `2×2` surgical suites, `NRG-ORC-01`, `CYC-MAT-XYZ` |

---

## 3. Generic Intermodal Host Backlog (`C:\github\poiesis`, `CC BY-NC-ND 4.0`)

Generic real-world vessels, rail wagons, aircraft pallets, and farm equipment — modelled with real hull curves, wheelhouses, bogies, glazing, railings, and `MAT5` PBR materials (NO flat rectangles):

| `poiesis` Slug (Proposed) | Host ID | Key Silhouette & Mechanical Detail | Target LOD0 Tris | Status |
| --- | --- | --- | ---: | --- |
| `commercial-fishing-trawler-workboat` | `HST-MAR-TRW` | Curved chined hull (`5083` navy/red antifoul), non-skid deck, forward wheelhouse w/ raked glazing, A-frame mast, radar dome, scuppers, gunwale bollards (deck `INT-MAR-DCK` cradle mounts as separate Transport Cassettes `AREF`). | `48,000` | `unassessed` |
| `coastal-roro-landing-barge` | `HST-MAR-BRG` | Flat-bottomed steel barge hull, hinged bow loading ramp w/ hydraulic rams & cables, aft offset bridge, wave-breaker coamings, twin outboard/rudder pods. | `42,000` | `unassessed` |
| `narrow-row-orchard-tractor` | `HST-AGR-SLD` | Sculpted diesel bonnet, glazed ROPS cab, large cleated rear tyres & steerable fronts, 3-point hitch & PTO shaft (towed `INT-ORC-SLD` slave sled is a separate Transport Cassettes `AREF`). | `38,000` | `unassessed` |
| `abattoir-cleanroom-dock-bay` | `HST-CLN-ABT` | Sanitary stainless wall portal, positive-pressure airlock strip curtain, overhead tubular meat-rail gantry (`INT-ABT-SW1` switch mounts as `AREF`). | `22,000` | `unassessed` |
| `iso-668-20ft-40ft-reefer-container` | `HST-SEA-ISO` | Corrugated walls, ISO 1161 corner castings, hinged double rear doors w/ cam locking bars, front recessed Thermo-style reefer evaporator unit, T-floor extrusion. | `26,000` | `unassessed` |
| `iata-pmc-air-cargo-pallet` | `HST-AIR-ULD` | Tapered brushed alloy `PMC/P6P` sheet (`3,175 × 2,438 mm`), red/black NAS 3610 seat-track edge rail, cargo tie-down net rings & corner straps. | `12,000` | `unassessed` |
| `utility-cargo-helicopter-sling` | `HST-AIR-HEL` | Streamlined fuselage, curved bubble canopy, twin turbine cowlings, tail boom w/ anti-torque rotor, articulated 4-blade main rotor, tubular skids, belly cargo hook (`INT-HEL-BRD` bridle as `AREF`). | `52,000` | `unassessed` |
| `rail-skeletal-flatwagon-20ft` | `HST-RAL-FLR` | Steel skeletal frame, two articulated 2-axle rail bogies w/ flanged steel wheels, helical springs, air brake cylinder, knuckle couplers, end stanchions. | `36,000` | `unassessed` |

*(Note: `HST-MOB-DLY` [`MOB-DLY-01`], `HST-MOB-DRN` [`MOB-AMR-UND` / `MOB-UGV-4X4`], and `HST-DEP-ASR` [`DEP-ASR-CELL` / `DEP-CIP-01` / `DEP-LVL-01`] are Transport-Cassettes-specific hardware already tracked in Plan [`03`](03-cartridge-218-implementation-plan.md).)*

---

## 4. Reuse Audit of Existing `C:\github\poiesis` Assets

Inspected `223` existing directories under `C:\github\poiesis` (for reference by `webizen-world` and selected test-stage reuse):

| Existing `poiesis` Slug | Reuse Role | Notes |
| --- | --- | --- |
| `melbourne-goods-shed-docklands` | Depot / Warehouse context | Already in `assets/game/landmarks/`; upgrade via `0.0.41.8` `MAT5` pass in `poiesis`. |
| `cairns-reef-fleet-terminal-wharf` | Port / Wharf (`webizen-world`) | Reusable coastal wharf landmark. |
| `campground-talbingo-jounama` | Campground (`webizen-world`) | Matches Slide 13 National Park single-pass mission. |
| `cfs-rfs-rural-fire-shed` | Rural Fire Shed (`webizen-world`) | Matches bushfire 5-min re-role scenario. |
| `pomona-majestic-rail-precinct` | Rail Siding (`webizen-world`) | Reusable rail corridor context for `HST-RAL-FLR`. |
| `portable-folding-solar-array` | Reference `yaml-ld-q42/v2` dossier | Already demonstrates `0.0.41.8` `MAT5`, `dossier/claims.json`, and `L0`–`L6` strata. |
| `portable-leo-field-terminal` | Visual reference for `COM-SAT-01` | Inspect geometry/materials before building the cassette-mounted version. |
| `skid-iso-20-materials` | Reference for `ISO 20-ft` skid framing | Inspect corner castings & rail details. |
| `cotter-camp-bbq-shelter` / `camp-route-marker` | Campground props (`webizen-world`) | Reusable out-of-scope open-world dressing. |
