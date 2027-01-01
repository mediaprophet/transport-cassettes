#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the complete 218-SKU Visual & Material Implementation Specification
for the Transport Cassettes ecosystem:
  - specs/asset-plans/catalog-218-visual-specs.json
  - specs/asset-plans/03-cartridge-218-implementation-plan.md

Grounded strictly in specs/catalog-218-specs.json (extracted from the 11 source
documents), System Spec .docx tables, Onboarding Kit .docx, UN SDG Expansion
.docx, and Universal_Modular_Truck_Architecture.pdf Slides 3–13.

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_JSON = ROOT / "specs" / "catalog-218-specs.json"
OUT_DIR = ROOT / "specs" / "asset-plans"
OUT_JSON = OUT_DIR / "catalog-218-visual-specs.json"
OUT_MD = OUT_DIR / "03-cartridge-218-implementation-plan.md"

BENCHMARK_SKUS = {"FIR-PMP-01", "CLD-HRT-01"}

FAMILY_ORDER = [
    "Rack, Crown & Handling",
    "Depot, Robotics & Dev Kits",
    "Campground & CDS",
    "Emergency & Forestry",
    "Cold-Chain & Intermodal",
    "Utility & Power",
    "Clinical, Comms & Edge",
    "Civil, Grid & Mining",
    "UN SDG Open Federation",
]


def classify_visual_archetype(c: dict) -> tuple[str, str]:
    sku = c["sku"].upper()
    text = f"{c.get('name','')} {c.get('hardwareSummary','')}".lower()
    if sku.startswith(("RACK-", "CYC-", "CRN-", "RPR-", "ADP-", "PLINTH-", "BLK-", "DEV-")):
        return "structural_hardware", "Structural Rack / Cycler / Crane / Repair Component"
    if sku.startswith(("INT-", "DEP-", "AIR-")) and not sku.startswith("AIR-HEL-FIR"):
        return "intermodal_hardware", "Intermodal Cradle / Transfer Bridge / Depot Cell"
    if sku.startswith(("MOB-", "CMP-MOW")):
        return "robotic_carrier", "Robotic / Mobile Ground Carrier"
    if sku.startswith(("COM-SAT", "COM-UAV", "REL-COM", "ROF-")):
        return "mast_crown", "Telescopic Mast / Radome / Comms / Solar Crown"
    if sku.startswith(("MIN-EXP", "VOL-", "SEC-CBR", "TNK-WST-BIO")):
        return "hazmat_vault", "Class D-EX Heavy Ribbed Hazmat / Explosive Vault"
    if sku.startswith(("FIR-PMP", "FIR-FOM", "UTIL-HYD", "REL-PIP", "MAR-FLD")):
        return "open_crash_cage", "Open Tubular Crash-Cage Skid"
    if sku.startswith(("TNK-", "PIP-VAC", "CMP-VAC", "WEL-WTR", "WEL-DSL", "SDG-WTR", "SDG-WST", "MAR-DIV")):
        return "open_tank_vessel", "Open Industrial Tank / Vessel Frame"
    if sku.startswith("CLD-") or "reefer" in text or "chiller" in text or "cold-chain" in text:
        return "insulated_reefer", "Insulated Sanitary Cold-Chain / Reefer"
    if sku.startswith(("MED-", "AGR-LAB", "SDG-MED", "MIN-GEO", "SEC-FOR", "SEC-WLD", "CIV-EDU", "CIV-SVC", "CIV-BRD", "SDG-EDU")):
        return "clinical_lab", "Class A+ Clinical / Lab Enclosure (Window + Roof HVAC)"
    return "enclosed_utility", "Enclosed Ribbed Alloy Utility / Workshop / Energy Pod"


def choose_materials(arch_key: str, c: dict) -> list[str]:
    sku = c["sku"].upper()
    env = (c.get("envClass") or "B").upper()
    base = ["MAT-02-AL5083", "MAT-06-EPDM-SEAL", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "open_crash_cage":
        return ["MAT-04-SAFETY-RED" if sku.startswith(("FIR-", "REL-")) else "MAT-01-HT540-POWDER", "MAT-03-SS316L", "MAT-05-DIAMOND-PLATE", "MAT-10-HOSE-RUBBER", "MAT-13-CHEVRON-REFLECT", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "open_tank_vessel":
        if "SEW" in sku or "VAC" in sku or "WST" in sku:
            return ["MAT-01-HT540-POWDER", "MAT-03-SS316L", "MAT-05-DIAMOND-PLATE", "MAT-10-HOSE-RUBBER", "MAT-11-BRASS-COUPLE", "MAT-16-ADG-PLACARD", "MAT-14-LED-TRISTATE"]
        return ["MAT-02-AL5083", "MAT-03-SS316L", "MAT-05-DIAMOND-PLATE", "MAT-08-U2-AMBER-THERM", "MAT-11-BRASS-COUPLE", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "insulated_reefer":
        return ["MAT-07-SANITARY-WHITE", "MAT-03-SS316L", "MAT-06-EPDM-SEAL", "MAT-08-U2-AMBER-THERM", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "clinical_lab":
        return ["MAT-07-SANITARY-WHITE", "MAT-03-SS316L", "MAT-09-LAM-GLASS", "MAT-06-EPDM-SEAL", "MAT-18-CIVICS-TEAL", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "hazmat_vault":
        return ["MAT-01-HT540-POWDER", "MAT-05-DIAMOND-PLATE", "MAT-13-CHEVRON-REFLECT", "MAT-16-ADG-PLACARD", "MAT-11-BRASS-COUPLE", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "mast_crown":
        if "SOL" in sku:
            return ["MAT-02-AL5083", "MAT-17-SOLAR-NTYPE", "MAT-08-U2-AMBER-THERM", "MAT-12-U1-COBALT-DATA", "MAT-14-LED-TRISTATE"]
        return ["MAT-02-AL5083", "MAT-03-SS316L", "MAT-12-U1-COBALT-DATA", "MAT-09-LAM-GLASS", "MAT-13-CHEVRON-REFLECT", "MAT-14-LED-TRISTATE"]
    if arch_key == "robotic_carrier":
        return ["MAT-01-HT540-POWDER", "MAT-02-AL5083", "MAT-10-HOSE-RUBBER", "MAT-13-CHEVRON-REFLECT", "MAT-14-LED-TRISTATE", "MAT-15-APRILTAG-FIDUCIAL"]
    if arch_key == "structural_hardware":
        return ["MAT-01-HT540-POWDER", "MAT-02-AL5083", "MAT-05-DIAMOND-PLATE", "MAT-11-BRASS-COUPLE", "MAT-12-U1-COBALT-DATA", "MAT-08-U2-AMBER-THERM", "MAT-13-CHEVRON-REFLECT"]
    if arch_key == "intermodal_hardware":
        return ["MAT-01-HT540-POWDER", "MAT-03-SS316L", "MAT-05-DIAMOND-PLATE", "MAT-11-BRASS-COUPLE", "MAT-13-CHEVRON-REFLECT", "MAT-15-APRILTAG-FIDUCIAL"]
    # enclosed_utility
    mats = list(base)
    if "D" in env or "PWR" in sku or "GRD" in sku:
        mats.append("MAT-08-U2-AMBER-THERM")
    if "COM" in sku or "CIV" in sku:
        mats.append("MAT-12-U1-COBALT-DATA")
    if "SDG" in sku:
        mats.append("MAT-18-CIVICS-TEAL")
    return list(dict.fromkeys(mats + ["MAT-05-DIAMOND-PLATE", "MAT-13-CHEVRON-REFLECT"]))


def choose_arefs(arch_key: str, c: dict) -> list[str]:
    sku = c["sku"].upper()
    if sku.startswith(("RACK-", "ADP-", "RPR-", "ROF-", "CRN-", "DEP-")):
        return ["SUB-06-WORM-CLAMP-25", "SUB-07-CAM-BOLT-19", "SUB-11-LED-TRISTATE-IP67"]
    if sku.startswith(("PLINTH-", "BLK-", "DEV-")):
        return ["SUB-01-PLINTH-1X1", "SUB-02-BLK-PRI-IP68", "SUB-03-INT-SAC-ELC", "SUB-05-SHEAR-BUSH-24"]
    coupler = (c.get("coupler") or "U1").upper()
    refs = [
        "SUB-01-PLINTH-1X1",
        "SUB-02-BLK-PRI-IP68",
        "SUB-03-INT-SAC-ELC",
        "SUB-05-SHEAR-BUSH-24",
        "SUB-08-APRILTAG-CORNER",
        "SUB-09-APRILTAG-BOTTOM",
        "SUB-10-STATIC-STRIKE-PAD",
        "SUB-11-LED-TRISTATE-IP67",
        "SUB-12-FORKLIFT-TUNNELS",
        "SUB-13-ULD-ROLLER-RUNNERS",
    ]
    if "U2" in coupler or "U3" in coupler or arch_key in ("open_tank_vessel", "open_crash_cage", "insulated_reefer"):
        refs.append("SUB-04-INT-SAC-FLD")
    if arch_key in ("enclosed_utility", "insulated_reefer", "clinical_lab", "hazmat_vault"):
        refs.extend(["SUB-14-ENCL-EXTRUSION-FRAME", "SUB-15-RECESSED-LATCH-HANDLE"])
    if arch_key in ("open_crash_cage", "open_tank_vessel"):
        refs.append("SUB-16-TUBULAR-CORNER-CASTING")
    return list(dict.fromkeys(refs))


def extract_exterior_features(c: dict, arch_key: str) -> list[str]:
    hw = (c.get("hardwareSummary") or "").lower()
    nm = (c.get("name") or "").lower()
    blob = f"{nm} {hw}"
    feats = []
    checks = [
        (("hose reel", "layflat", "whip", "reel"), "Twin hose reel + brass discharge nozzle"),
        (("pump", "hydro", "vacuum", "ro ", "reverse osmosis"), "Manifold pump skid, pressure gauges & ball valves"),
        (("solar", "pv", "mppt"), "Bifurcated walkable N-type solar wing + tilt struts"),
        (("battery", "lfp", "lithium", "kwh", "second-life", "2nd"), "Cooling louvres, HV busbar isolator & SoC sight bar"),
        (("inverter", "charger", "ev", "dc fast", "pcs"), "Finned heatsink louvres, CCS2/Type-2 holsters & emergency stop"),
        (("tank", "water", "brine", "slurry", "septic", "blackwater", "fuel", "biodiesel"), "Baffled cylindrical/D-section vessel, sight-glass & manway hatch"),
        (("reefer", "chiller", "cooling", "freezer", "eutectic", "pcm", "precool", "forced-air"), "Front-mounted evaporator plenum, air-curtain louvres & MKT probe port"),
        (("carcass", "abattoir", "meat"), "Internal tubular overhead meat rail + reinforced top rail-locks"),
        (("clinic", "dental", "surgical", "dialysis", "obstetric", "optometry", "pathology", "lab"), "Flush laminated window, HEPA roof HVAC shroud & fold-down entry step"),
        (("mast", "antenna", "satcom", "starlink", "leo", "radar", "doppler", "lidar"), "Pneumatic telescopic mast, fold-flat radome & guy-wire anchors"),
        (("crane", "gantry", "hoist", "winch", "knuckle"), "Telescopic boom, steel wire drum, snatch block & rated lifting hook"),
        (("door", "hatch", "gullwing", "locker", "cabinet"), "Cam-lock flush doors with T-slot EPDM gasket & gas struts"),
        (("explosive", "magazine", "hazmat", "cbr", "quarantine", "bsl"), "Double-wall ribbed vault, dual-lock hasp, blast relief vent & ADG placards"),
        (("printer", "3d", "cnc", "workshop", "saw", "shredder", "mill"), "Fold-out workbench awning, fume extractor cowl & task LED bar"),
        (("mower", "amr", "ugv", "drone", "rover", "dolly"), "Low-profile bumper skirt, RTK/LiDAR puck, castors/tracks & beacon"),
        (("oxygen", "cascade", "300 bar", "cylinder", "hydrogen", "pem", "h2"), "Secured cylinder cradle rack, regulator manifold & blowout roof vent"),
        (("kitchen", "catering", "dehydrat", "dryer"), "Stainless serving hatch, fold-down counter & extraction flue"),
        (("cds", "can", "compact", "recycling"), "Colour-coded deposit aperture chutes, bin sight-window & NFC kiosk screen"),
    ]
    for keys, label in checks:
        if any(k in blob for k in keys):
            feats.append(label)
    if not feats:
        feats.append({
            "open_crash_cage": "Tubular roll-frame cage, control fascia, manifold valves & drip pan",
            "open_tank_vessel": "Skid-mounted vessel saddles, level gauge, dry-break ports & bund tray",
            "insulated_reefer": "Insulated sandwich panels, stainless corner guards & thermometer dial",
            "clinical_lab": "Flush composite shell, sanitary door seal, HVAC unit & awning light",
            "hazmat_vault": "Ribbed steel containment doors, vent stack, earthing lug & warning placard",
            "mast_crown": "Composite equipment deck, antenna baseplate & weather seals",
            "robotic_carrier": "Bevelled chassis shell, lifting platen, AprilTag deck & bumper sensors",
            "structural_hardware": "Extruded gusseted frame, bolted flange plates & alignment dowels",
            "intermodal_hardware": "Corner twist-lock castings, guide flares & roller bed channels",
        }.get(arch_key, "Extruded alloy frame, recessed access door, vents & service plate"))
    feats.append("IP67 Tri-State LED indicator + 4× corner AprilTag fiducials")
    return feats


def choose_wave(c: dict) -> str:
    sku = c["sku"].upper()
    if sku in BENCHMARK_SKUS:
        return "Wave 1 — Calibration Proof (3 pieces)"
    fam_wave = {
        "Rack, Crown & Handling": "Wave 2 — Rack, Crown & Handling",
        "Depot, Robotics & Dev Kits": "Wave 3 — Depot, Robotics & Dev Kits",
        "Campground & CDS": "Wave 4 — Campground & CDS",
        "Emergency & Forestry": "Wave 5 — Emergency & Forestry",
        "Cold-Chain & Intermodal": "Wave 6 — Cold-Chain & Intermodal",
        "Utility & Power": "Wave 7 — Utility & Power",
        "Clinical, Comms & Edge": "Wave 8 — Clinical, Comms & Edge",
        "Civil, Grid & Mining": "Wave 9 — Civil, Grid & Mining",
        "UN SDG Open Federation": "Wave 10 — UN SDG Open Federation",
    }
    return fam_wave.get(c.get("family", ""), "Wave 9 — Civil, Grid & Mining")


def choose_tri_budget(arch_key: str) -> dict:
    # Uniform Competition-Grade Standard: scaled purely by physical complexity, NEVER "hero vs filler".
    if arch_key in ("open_crash_cage", "open_tank_vessel", "clinical_lab", "structural_hardware", "intermodal_hardware"):
        return {"lod0": 26000, "lod1": 8600, "lod2": 2200, "print_1to24": 18000}
    if arch_key in ("insulated_reefer", "hazmat_vault", "mast_crown", "robotic_carrier"):
        return {"lod0": 20000, "lod1": 6800, "lod2": 1800, "print_1to24": 15000}
    return {"lod0": 16000, "lod1": 5500, "lod2": 1600, "print_1to24": 12000}


def build_clips(rig_tpl: str) -> list[str]:
    return {
        "hinged_doors": ["stow", "deploy_doors", "service_access"],
        "telescopic_mast": ["stow", "extend_mast", "operate_sweep"],
        "gantry_crane": ["stow", "extend_outrigger", "hoist_cycle"],
        "fold_out_awning_step": ["stow", "deploy_awning_step", "operate"],
        "aft_drop_gate_rover": ["stow", "lower_gate", "deploy_rover"],
        "rotary_pump_reel": ["stow", "pay_out_reel", "operate_pump"],
        "clamp_latch": ["unlatched_25mm", "gather_align", "clamped_locked"],
    }.get(rig_tpl, ["stow", "operate"])


def main() -> None:
    raw = json.loads(SRC_JSON.read_text(encoding="utf-8"))
    carts = raw["cartridges"]
    assert len(carts) == 218, f"Expected 218 SKUs, found {len(carts)}"

    records = []
    for c in carts:
        arch_key, arch_label = classify_visual_archetype(c)
        wave = choose_wave(c)
        mats = choose_materials(arch_key, c)
        arefs = choose_arefs(arch_key, c)
        feats = extract_exterior_features(c, arch_key)
        tris = choose_tri_budget(arch_key)
        rig_tpl = (c.get("kinematics") or {}).get("rigTemplate") or "clamp_latch"
        clips = build_clips(rig_tpl)
        env_mm = c.get("envelopeMm") or {}
        print_spec = c.get("printSpec") or {}

        records.append({
            "sku": c["sku"],
            "name": c["name"],
            "family": c["family"],
            "authoringRepo": "transport-cassettes",
            "manifestFormat": "yaml-ld-q42/v2 (poiesis-compatible)",
            "licence": "CC-BY-NC-ND-4.0 OR Commercial NPV Licence (Background IP excluded)",
            "sourceTable": c.get("sourceTable") or "System Spec .docx",
            "qualityStandard": "Competition-Grade Uniform (No Hero/Filler Split)",
            "productionWave": wave,
            "visualArchetypeKey": arch_key,
            "visualArchetypeLabel": arch_label,
            "envelopeMm": {
                "length": env_mm.get("length", 1000),
                "width": env_mm.get("width", 920),
                "height": env_mm.get("height", c.get("uHeight", 14) * 50),
            },
            "uHeight": c.get("uHeight", 14),
            "bayFootprint": c.get("bayFootprint", "1x1"),
            "dryKg": c.get("dryKg", 0),
            "wetKg": c.get("wetKg", 0),
            "watts": c.get("watts", 0),
            "coupler": c.get("coupler", "U1"),
            "envClass": c.get("envClass", "B"),
            "mat5Slots": mats,
            "sharedAreRefs": arefs,
            "exteriorDetails": feats,
            "skl2RigTemplate": rig_tpl,
            "nlaClips": clips,
            "triangleBudget": tris,
            "texelDensityPxPerM": 512,
            "printable1to24": {
                "enabled": bool(print_spec.get("printable", True)),
                "scale": print_spec.get("scale", "1:24"),
                "snapInterface": "PLINTH-STD-1X1-SNAP-1TO24 (0.25 mm FDM clearance)",
            },
            "dossierStatus": "unassessed",
            "hardwareSummary": c.get("hardwareSummary", ""),
        })

    # Summary stats
    wave_counts = Counter(r["productionWave"] for r in records)
    arch_counts = Counter(r["visualArchetypeLabel"] for r in records)
    fam_counts = Counter(r["family"] for r in records)
    total_lod0_tris = sum(r["triangleBudget"]["lod0"] for r in records)

    payload = {
        "schema": "transport-cassettes.asset-visual-specs/v2-uniform-competition-grade",
        "generatedFrom": "specs/catalog-218-specs.json",
        "runtimeTarget": "webizen_world_bg.wasm (0.0.41.8) + Synth v0.0.41.37",
        "qualityStandard": "Competition-Grade Uniform (No Hero/Filler Split)",
        "uniformTexelDensityPxPerM": 512,
        "skuCount": len(records),
        "waveCounts": dict(sorted(wave_counts.items(), key=lambda kv: int(kv[0].split()[1]))),
        "archetypeCounts": dict(arch_counts.most_common()),
        "familyCounts": dict(fam_counts),
        "totalUniqueLod0BudgetTris": total_lod0_tris,
        "skus": records,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build Markdown plan 03
    lines = [
        "# 03 — Complete 218-SKU Cartridge Visual & Material Implementation Plan",
        "",
        "**Quality Standard:** **Competition-Grade Uniform (No Hero/Filler Split)** — every single one of the **218 SKUs** receives **`512 px/m` texel density**, bevelled structural geometry, `MAT5` PBR maps (`<= 2K`, cage-baked AO/curvature/edge-wear/normal/ORM), `SKL2` articulated joints, cutaway interior detail where applicable, and a watertight `1:24` `.3mf` print model.  ",
        "**Authoring Repository:** `C:\\github\\transport-cassettes` (`poiesis`-compatible `yaml-ld-q42/v2` manifests)  ",
        "**Licence:** `CC BY-NC-ND 4.0` or Transport Cassettes Commercial NPV Licence (**QualiaDB/Webizen/Synth/Etalon Background IP explicitly excluded**)  ",
        "**Machine-Readable Source:** [`catalog-218-visual-specs.json`](catalog-218-visual-specs.json) (218 SKUs, all `dossierStatus: unassessed`)  ",
        "**Anti-Box-Loft Rule:** Zero untextured flat-RGBA box-lofts. Every SKU composes over Plan [`01`](01-shared-mechanical-subassemblies.md) `AREF` sub-assemblies with Plan [`00`](00-rendering-and-materials-contract.md) `MAT5` PBR materials.",
        "",
        "## 1. Uniform Competition-Grade Production Waves (Ordering Only — Identical Quality Bar)",
        "",
        "> **Wave 1** is **not** a higher-quality \"hero\" tier — it is a 3-piece calibration checkpoint proving our pipeline wins on visual fidelity before running the **exact same quality bar** across Waves 2–10.",
        "",
        "| Production Wave | SKU Count | Texel Density | Quality Bar |",
        "| --- | ---: | --- | --- |",
    ]
    for w_name, cnt in sorted(wave_counts.items(), key=lambda kv: int(kv[0].split()[1])):
        lines.append(f"| **{w_name}** | {cnt} | `512 px/m` | Identical Competition-Grade PBR + `SKL2` + `1:24` DFM |")

    lines.extend([
        "",
        "## 2. Visual Construction Archetypes (10 Industrial Templates)",
        "",
        "Derived directly from `Universal_Modular_Truck_Architecture.pdf` (Slide 8) and System Spec `.docx` tables:",
        "",
        "| Visual Construction Archetype | SKU Count | Defining Industrial Form Language |",
        "| --- | ---: | --- |",
    ])
    form_notes = {
        "Open Tubular Crash-Cage Skid": "External RHS/tubular safety frame, corner gussets, visible engine/pump/hydraulic block, hoses, gauges, drip pan.",
        "Open Industrial Tank / Vessel Frame": "Baffled cylindrical or D-section 316L/HDPE vessel in structural saddles, manway hatch, sight glass, dry-break manifold.",
        "Insulated Sanitary Cold-Chain / Reefer": "White FRP/stainless insulated sandwich panels, chamfered corner guards, front evaporator/louvre plenum, dual-seal cam doors.",
        "Class A+ Clinical / Lab Enclosure (Window + Roof HVAC)": "Flush composite body, chamfered laminated viewport, roof HEPA shroud, antimicrobial grab rails, deployable step.",
        "Class D-EX Heavy Ribbed Hazmat / Explosive Vault": "Reinforced corrugated steel walls, blast relief roof vent, dual-lock steel hasps, grounding stud, ADG Class diamond placards.",
        "Enclosed Ribbed Alloy Utility / Workshop / Energy Pod": "Extruded 5083 frame ribs, recessed service doors, punched ventilation louvres, cable pass-throughs, warning chevrons.",
        "Telescopic Mast / Radome / Comms / Solar Crown": "Low-profile mounting deck, hinged/telescopic actuator linkages, flat-panel/dome array, weatherproof cable glands.",
        "Robotic / Mobile Ground Carrier": "Low-slung bevelled steel chassis, wheels/tracks/castors, optical AprilTag & LiDAR sensor puck, lift platen, amber beacon.",
        "Structural Rack / Cycler / Crane / Repair Component": "Bolted slotted 1U (50 mm) upright columns, gusset plates, shear dowels, linear rails, motors, hoist cable drum.",
        "Intermodal Cradle / Transfer Bridge / Depot Cell": "Twist-lock corner castings, flared 40–50 mm entry guides, roller-bed tracks, hydraulic scissoring/levelling legs.",
    }
    for label, cnt in arch_counts.most_common():
        lines.append(f"| **{label}** | {cnt} | {form_notes.get(label, '')} |")

    lines.extend([
        "",
        "## 3. Complete 218-SKU Implementation Specification by Family",
        "",
        "> Every row starts with `dossierStatus = unassessed`. Nothing moves to `verified` until geometry, UV01, `MAT5` PBR bakes, `SKL2` articulation checks, and rendered screenshots pass Plan [`05`](05-quality-gates-and-dossier-acceptance.md).",
        "",
    ])

    by_fam: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_fam[r["family"]].append(r)

    ordered_fams = [f for f in FAMILY_ORDER if f in by_fam] + sorted(f for f in by_fam if f not in FAMILY_ORDER)
    for fam in ordered_fams:
        rows = sorted(by_fam[fam], key=lambda x: (x["productionWave"], x["sku"]))
        lines.append(f"### 3.{ordered_fams.index(fam) + 1} {fam} ({len(rows)} SKUs)")
        lines.append("")
        lines.append("| SKU | Name | Wave | Archetype | Footprint / U / Mass | Primary Exterior Hardware | `SKL2` Rig & Clips | LOD0 Tris |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | ---: |")
        for r in rows:
            wave_short = r["productionWave"].split(" — ")[0]
            arch_short = r["visualArchetypeLabel"].split(" (")[0]
            spec_str = f"{r['bayFootprint']} · {r['uHeight']}U · {r['dryKg']}/{r['wetKg']} kg"
            hw = "; ".join(r["exteriorDetails"][:2]).replace("|", "/")
            nm = r["name"].replace("|", "/")
            rig = f"`{r['skl2RigTemplate']}` ({', '.join(r['nlaClips'][:2])})"
            lines.append(f"| `{r['sku']}` | {nm} | {wave_short} | {arch_short} | {spec_str} | {hw} | {rig} | {r['triangleBudget']['lod0']:,} |")
        lines.append("")

    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {OUT_JSON} ({len(records)} SKUs) and {OUT_MD} ({len(lines)} lines)")
    print(f"Waves: {dict(sorted(wave_counts.items(), key=lambda kv: int(kv[0].split()[1])))}")
    print(f"Uniform LOD0 triangle budget sum (before AREF instancing): {total_lod0_tris:,}")


if __name__ == "__main__":
    main()
