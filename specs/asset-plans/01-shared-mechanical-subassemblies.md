# 01 — Shared Mechanical Sub-Assembly Library (`26` Canonical `AREF`/`INST` Parts)

All mechanical dimensions below are taken directly from:
- `OEM-Agnostic Modular Rear-Tray Rack, Backplane & Cartridge System Specification.docx` (**Tables `T03`, `T04`, `T05`, `T07`, `T08`, `T09`, `T40`, `T42`, `T43`**)
- `Universal Modular Cartridge Developer & Manufacturer Onboarding Kit Specification.docx` (**Tables `T00`, `T01`**)
- `Universal_Modular_Truck_Architecture.pdf` (**Slides 3, 4, 5, 6, 9, 10**)

**Coordinate Convention:** Cartridge local frame `(x_c, y_c, z_c)` in **mm**: `x_c` longitudinal `0..1,000`, `y_c` transverse `0..920` (`y_c = 0` inboard spine face, `y_c = 920` outboard access face), `z_c` vertical `0..50n` (`1U = 50 mm`). Convert to QualiaDB/Synth metric metres (`+Y up`) during assembly export.

---

## 1. Cartridge Base & Interface Datum Sub-Assemblies (`SUB-01` to `SUB-16`)

| ID | Part / SKU | Exact Datum & Envelope (mm) | Materials (`MAT5`) | Modelling Detail Requirements | Target Tris |
| --- | --- | --- | --- | --- | ---: |
| `SUB-01` | `PLINTH-STD-1X1` Base Plinth | `1,000 × 920 × 100 mm` (`2U`), `+0.0/-3.0 mm` perimeter | `MAT-02-AL5083`, `MAT-05-DIAMOND-PLATE`, `MAT-06-EPDM-SEAL` | Welded perimeter channel with bevelled corners, recessed cross-bearers, top `100 mm`-pitch `M12` bolt flange, continuous T-slot gasket groove, `25 kN` outboard recovery eyes, `4×` corner crush bumpers. | `2,800` |
| `SUB-02` | `BLK-PRI-IP68` Inner Bulkhead | `y_c = +75 mm` inboard recessed plane | `MAT-02-AL5083`, `MAT-06-EPDM-SEAL`, `MAT-12-U1-COBALT-DATA` | Deep-drawn IP68 plate, keyed Anderson/Deutsch `48 V DC` bulkhead socket, `U2`/`U3` knockouts, flanged gasket bezel, flexible `120 mm` umbilical service loop. | `1,100` |
| `SUB-03` | `INT-SAC-ELC` Electrical ZIF Plate | `x_c = 420..580, y_c = +15, z_c = 110..210` | `MAT-11-BRASS-COUPLE`, `MAT-08-U2-AMBER-THERM`, `MAT-12-U1-COBALT-DATA` | PEEK/anodised carrier on `4×` grooved breakaway shear studs, `5–6 mm` silver-plated hyperboloid `48V_POS`/`48V_RET` (`75 A`) pins, oversized first-mate `PE` earth pin, short Make-Last/Break-First pilot pin, `CAN-FD` + `10BASE-T1S`. | `1,400` |
| `SUB-04` | `INT-SAC-FLD` Fluid/Glycol/Air Plate | Upper sanitary `x_c=180..320, z_c=260..340`; Mid glycol/air `x_c=640..820, z_c=95..185`; Lower scupper `x_c=500, z_c=0..20` | `MAT-03-SS316L`, `MAT-11-BRASS-COUPLE`, `MAT-06-EPDM-SEAL` | Colour-keyed flat-face zero-spill dry-break nipples (`<1–2 mL`), hex union nuts, RPZD sanitary elevation boss, bottom trapped scupper drain. | `1,600` |
| `SUB-05` | `Ø24 mm` Hardened Shear-Pin Bush (×4) | `(100,60,0), (900,60,0), (100,860,0), (900,860,0)`; bore `Ø24.00 +0.15/-0.00` | `MAT-03-SS316L`, `MAT-06-EPDM-SEAL` | Chamfered flanged 17-4PH/4140 bush pressed into corner casting with G10 dielectric isolation ring. | `320` ea |
| `SUB-06` | Active `25 mm` Worm-Drive Cam Clamp | Travel `25 mm` stroke + gather cones `(120,0,45)` & `(880,0,45)` (`±12 mm` flare) | `MAT-01-HT540-POWDER`, `MAT-11-BRASS-COUPLE`, `MAT-08-U2-AMBER-THERM` | Slide 6 exact 3-stage assembly: flared gather pin, over-centre cam lever, worm housing, `24 mm` hardened lock pawl. Animated `unlatched → gather → locked`. | `1,450` |
| `SUB-07` | `19 mm` Eccentric Cam-Jacking Bolt | Inboard/access side relief housing | `MAT-11-BRASS-COUPLE`, `MAT-13-CHEVRON-REFLECT` | Machined hex head stamped `19mm`, eccentric lobe, anti-tamper yellow witness ring for bogged twisted-chassis recovery. | `280` |
| `SUB-08` | Corner AprilTag + UHF/NFC Plate (×4) | `(75, y_face, 125)` & `(925, y_face, 125)` | `MAT-15-APRILTAG-FIDUCIAL`, `MAT-03-SS316L` | Riveted bevelled stainless plate (`80 × 80 mm`) UV-mapped to crisp `36h11` fiducial atlas. | `120` ea |
| `SUB-09` | Bottom-Plinth AMR / Puzzle Datum | `(500, 460, 0)`, recessed `+12 mm` into belly | `MAT-15-APRILTAG-FIDUCIAL`, `MAT-03-SS316L`, `MAT-06-EPDM-SEAL` | Recessed square pocket (`700 mm` clear under-straddle zone `y_c=110..810`), spring-capped IP68 keep-alive ZIF pad. | `420` |
| `SUB-10` | Rotary-Wing Static-Discharge Strike Pad | Outboard face `(500, 920, 220)` | `MAT-11-BRASS-COUPLE`, `MAT-13-CHEVRON-REFLECT` | Raised copper/brass bullseye disc bonded `<0.1 Ω` to chassis frame with high-vis black/yellow ring + earthing icon. | `260` |
| `SUB-11` | IP67 Tri-State Bay LED Bezel | Outboard upper corner near `y_c = 920` | `MAT-14-LED-TRISTATE`, `MAT-01-HT540-POWDER` | Knurled hooded collar protecting domed Fresnel lens; swaps emissive tint dynamically for `Green` / `Amber` / `Red`. | `220` |
| `SUB-12` | 4-Way Forklift Tunnel Pair (×2 pairs) | Long. `y_c=210, 710`; Trans. `x_c=225, 775` (`z_c=0..85`); `160×75 mm` clear | `MAT-01-HT540-POWDER`, `MAT-13-CHEVRON-REFLECT` | Flared lead-in mouths, `4–5 mm` box tube interior, `Ø16.5 mm` heel-pin retention bores. | `480` |
| `SUB-13` | Retractable ULD Roller-Bed Runners (×2) | `y_c = 95 & 825`, `x_c = 30..970`; `8 mm` deploy | `MAT-03-SS316L`, `MAT-01-HT540-POWDER` | Multi-roller needle strip with detent housing; articulated `retracted (0 mm) ↔ rolled (8 mm)`. | `960` |
| `SUB-14` | Extruded Alloy Enclosure Frame (`50 mm` 1U) | Parametric `10U/14U/20U/28U` corner posts & top rails | `MAT-02-AL5083`, `MAT-06-EPDM-SEAL` | Rounded extruded ribs, `50 mm` pitch fastener channels, flush twist-lock corner lugs at all 8 outer corners (`x_c=45/955, y_c=45/875`). | `1,600` |
| `SUB-15` | Recessed Flush Cam-Latch Door Handle | Standard access doors & hatches | `MAT-03-SS316L`, `MAT-06-EPDM-SEAL` | Dished stainless cup, T-handle with fold-flat pivot, padlock eye, perimeter gasket lip. | `480` |
| `SUB-16` | Tubular Corner Casting / Crush Skid | Heavy crash-cage & heli-sling corners (`RPR-BMP-SKD`) | `MAT-01-HT540-POWDER`, `MAT-06-EPDM-SEAL` | Gusseted padeye (`INT-SPR-01` / `INT-HEL-BRD`), sacrificial elastomer foot pad. | `560` |

---

## 2. Shared Rack, Spine, Chassis & Layer-4 Handling Sub-Assemblies (`SUB-17` to `SUB-26`)

| ID | Part / SKU | Exact Datum & Envelope (mm) | Materials (`MAT5`) | Modelling Detail Requirements | Target Tris |
| --- | --- | --- | --- | --- | ---: |
| `SUB-17` | **1-Bay Modular Structural Slice** | `1,070 mm` longitudinal pitch; `1,020 × 940 mm` clear bay pocket (`10 mm` anti-bind gap) | `MAT-01-HT540-POWDER`, `MAT-02-AL5083`, `MAT-05-DIAMOND-PLATE` | Slide 3 core building block: extruded cross-bearer, slotted `50 mm` upright posts (`RPR-UPR-01`), UHMW-PE low-friction runner strips (`RPR-SLD-KIT`), bolted gusset plates, `M12` flanges. Every `RACK-*` is assembled by instancing `N` slices! | `3,200` |
| `SUB-18` | **Layer-2 Spine Segment (`RPR-SPN-SEG`)** | `1,020 mm` longitudinal central bus | `MAT-12-U1-COBALT-DATA`, `MAT-08-U2-AMBER-THERM`, `MAT-01-HT540-POWDER` | Slide 4 exact 3-tier busbar stack: **Tier U1 (top, Cobalt)** `CAN-FD` & `10BASE-T1S` looms; **Tier U2 (mid, Amber)** laminated `48 V DC` copper busbars + `65–90 °C` glycol headers; **Tier U3 (bottom, Deep Slate)** heavy fluid sumps + `210–250 bar` PTO hydraulics. | `2,900` |
| `SUB-19` | `ADP-CH-UNI` Web-Shear Bracket + Flex Mount | `CA-750/840/850/900/ISO` rail adapters | `MAT-01-HT540-POWDER`, `MAT-06-EPDM-SEAL`, `MAT-11-BRASS-COUPLE` | No-weld VSB6 Code J1 slotted shear plate, Class 10.9 flange bolts, front elastomer flex-mount (`±5°` twist). | `950` |
| `SUB-20` | **ADR Homologated Tailframe** | Rear overhang end-of-frame (`Section 3.18`) | `MAT-01-HT540-POWDER`, `MAT-13-CHEVRON-REFLECT`, `MAT-04-SAFETY-RED` | Rear underrun protection bar, split recessed LED tail/stop/indicator/reverse clusters, dual rear/hitch cameras, tow hitch bar & `50 mm`/`70 mm` ball/pintle receiver. | `2,100` |
| `SUB-21` | **Commercial Wheel, Tyre & Hub (`225/90R17.5`)** | DRW rear & single steer variants (`T03`) | `MAT-10-HOSE-RUBBER`, `MAT-02-AL5083`, `MAT-01-HT540-POWDER` | Revolved tyre carcass with deep sculpted tread lugs, 6/8-stud steel rim, ventilated brake drum/disc, locking front hub (4×4), dual rear spacer ring. | `2,600` |
| `SUB-22` | **Leaf-Spring / Parabolic Axle & Diff** | Front `4×4` steer axle & rear dual banjo diff | `MAT-01-HT540-POWDER`, `MAT-10-HOSE-RUBBER` | Multi-leaf spring packs, U-bolts, tubular shock absorbers, differential pumpkin, propshaft stub. | `1,800` |
| `SUB-23` | `ROF-SOL-01` Bifurcated Solar Gullwing Crown | `~180 mm` profile height, modular per bay length | `MAT-17-SOLAR-NTYPE`, `MAT-02-AL5083`, `MAT-06-EPDM-SEAL` | Twin motorized gullwing leaves (`SKL2` hinge `0° → 95°` for vertical crane access), gas struts, `60 mm` convective air-gap ribs, walkable ETFE cell texture. | `3,100` |
| `SUB-24` | `CRN-GNT-01` Overhead Bridge Gantry Hoist | Twin crown rails + `1,250 mm` outboard reach (`1,000 kg` SWL) | `MAT-08-U2-AMBER-THERM`, `MAT-01-HT540-POWDER`, `MAT-03-SS316L` | Slide 10 exact design: linear rails, travelling bridge beam, lateral telescoping trolley, electric hoist drum, braided wire rope, 4-point spreader bar & twist-lock latch. | `4,200` |
| `SUB-25` | `ROF-SPR-01` Ember-Deluge & Spray Crown | Full perimeter 316L header ring | `MAT-03-SS316L`, `MAT-04-SAFETY-RED`, `MAT-11-BRASS-COUPLE` | Bent perimeter stainless manifold pipe, zone-control solenoids, brass flat-fan deluge nozzles aimed at cab windscreen, side panels & rear tyres. | `2,200` |
| `SUB-26` | `CYC-GAT-AFT` Aft Straddle Drop-Gate | `~700 mm` open U-slot, `1,200 kg` SWL | `MAT-01-HT540-POWDER`, `MAT-08-U2-AMBER-THERM`, `MAT-13-CHEVRON-REFLECT` | Slide 10 exact design: twin vertical lift columns, pantograph/ball-screw forks, AS/NZS 4024 optical light-curtain bars, fold-down ramp toe-plates, hazard chevrons. | `3,800` |
