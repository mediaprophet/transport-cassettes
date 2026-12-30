#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract all 5 rack form-factors, 194 catalogue SKUs, and 5 job contracts
from the Transport Cassettes System Specification .docx into:
  - ontology/catalog-194.n3
  - data/game-catalog.json

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
Background IP (QualiaDB, Webizen, VibeScript, Etalon, Synth, .q42/.10d/.hmc)
is explicitly excluded from Transport Cassettes commercial/NPV licensing.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCX_PATH = ROOT / (
    "OEM-Agnostic Modular Rear-Tray Rack, Backplane & Cartridge System Specification "
    "(Reference Implementation_ Isuzu NQS 80-175 4x4 Crew).docx"
)
OUT_N3 = ROOT / "ontology" / "catalog-194.n3"
OUT_JSON = ROOT / "data" / "game-catalog.json"

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

HERO_SKUS = {
    "SDG-WTR-ATM",
    "FIR-PMP-01",
    "CLD-HRT-01",
    "CLD-FSH-01",
    "CMP-CDS-STN",
    "CMP-VAC-01",
    "CMP-MOW-01",
    "PWR-BAT-01",
    "PWR-APU-01",
    "MED-POD-01",
    "WRK-TLS-01",
    "SDG-COM-MSH",
    "TNK-WTR-RAW",
    "TNK-FUE-DSL",
    "INT-ISO-20R",
    "INT-MAR-DCK",
    "INT-ULD-PMC",
    "VOL-FLM-01",
    "VOL-BAT-QRN",
    "WEL-WTR-01",
    "WEL-CAT-01",
    "COM-UAV-01",
    "PIP-VAC-01",
    "GRD-EVB-01",
}

# Supplementary SKUs from ontology/transport-cassettes.n3 if absent from Tables 12..45
EXTRA_ONTOLOGY_SKUS = [
    {
        "sku": "SDG-WTR-ATM",
        "name": "Solar & 48V Atmospheric Water Generation Pod",
        "classText": "20U / MOB-W2 / Tier U2",
        "hardwareSummary": "Atmospheric moisture condenser, UV/mineral stage, 345 L potable tank, 48 V DC smart draw control.",
        "sourceTable": "ontology:transport-cassettes.n3",
        "uHeight": 20,
        "dryKg": 215,
        "wetKg": 560,
        "watts": 1800,
        "coupler": "TierU2_SanitaryThermalWet",
        "envClass": "ClassB",
    },
    {
        "sku": "SDG-COM-MSH",
        "name": "Open-RAN & Wi-Fi HaLow Disaster Comms Mesh Pod",
        "classText": "14U / MOB-W1 / Tier U1",
        "hardwareSummary": "Telescopic RF mast, Wi-Fi HaLow & Open-RAN disaster mesh node, battery-buffered 48 V DC gateway.",
        "sourceTable": "ontology:transport-cassettes.n3",
        "uHeight": 14,
        "dryKg": 160,
        "wetKg": 160,
        "watts": 650,
        "coupler": "TierU1_DryPowerData",
        "envClass": "ClassAPlus",
    },
]

RACKS = [
    {
        "id": "RACK-N45",
        "label": "Urban Light (RACK-N45)",
        "adapterClass": "CA-750",
        "cols": 2,
        "rows": 2,
        "bays": 4,
        "gvmKg": 5500,
        "baseWetCabKg": 2750,
        "rackTareKg": 470,
        "netPayloadKg": 2280,
        "bayLengthM": 1.07,
        "rackLengthM": 2.24,
        "rackWidthM": 1.95,
        "cabArchetype": "truck-cab-n45",
        "rackArchetype": "rack-n45-2x2",
        "cabOffsetX": -1.14,
        "wheelBaseM": 2.8,
        "maxSpeedMs": 11.5,
        "accelMs2": 4.2,
        "turnRate": 1.65,
        "deckY": 0.72,
        "examples": "NLR / NMR / NMS AWD / NNR (4.5–6.5 t Narrow Light)",
        "optionRule": "Passive alloy rack only; excludes heavy CRN-GAP and 2D/3D puzzle decks.",
        "allowsHeavyCrown": False,
    },
    {
        "id": "RACK-N80-S",
        "label": "Tactical 4×4 Crew (RACK-N80-S)",
        "adapterClass": "CA-850",
        "cols": 3,
        "rows": 2,
        "bays": 6,
        "gvmKg": 8000,
        "baseWetCabKg": 3620,
        "rackTareKg": 1020,
        "netPayloadKg": 3360,
        "bayLengthM": 1.07,
        "rackLengthM": 3.31,
        "rackWidthM": 2.16,
        "cabArchetype": "truck-cab-n80",
        "rackArchetype": "rack-n80-3x2",
        "cabOffsetX": -1.68,
        "wheelBaseM": 3.8,
        "maxSpeedMs": 11.0,
        "accelMs2": 3.6,
        "turnRate": 1.35,
        "deckY": 0.80,
        "examples": "Isuzu NQS 80-175 4×4 Crew (REF-PLT-01), NPS 75-175, NQR 88-190",
        "optionRule": "Baseline 4×4 off-road profile; supports ROF-SOL-01, CRN-GNT-01, ROF-SPR-01 & CYC-GAT-AFT.",
        "allowsHeavyCrown": True,
    },
    {
        "id": "RACK-F140-M",
        "label": "Medium Vocational (RACK-F140-M)",
        "adapterClass": "CA-850",
        "cols": 4,
        "rows": 2,
        "bays": 8,
        "gvmKg": 14000,
        "baseWetCabKg": 5200,
        "rackTareKg": 1380,
        "netPayloadKg": 7420,
        "bayLengthM": 1.07,
        "rackLengthM": 4.38,
        "rackWidthM": 2.45,
        "cabArchetype": "truck-cab-f140",
        "rackArchetype": "rack-f140-4x2",
        "cabOffsetX": -2.22,
        "wheelBaseM": 4.5,
        "maxSpeedMs": 10.6,
        "accelMs2": 3.1,
        "turnRate": 1.15,
        "deckY": 0.84,
        "examples": "FRD/FRR 11 t, FSR/FSD 12–14 t, FSS 4×4, FTS 15 t",
        "optionRule": "Slotted outrigger brackets; supports catwalks, full Layer-4 suite & CYC-LOP-XZ.",
        "allowsHeavyCrown": True,
    },
    {
        "id": "RACK-F240-L",
        "label": "Heavy Intermodal ISO-20ft (RACK-F240-L)",
        "adapterClass": "CA-ISO",
        "cols": 6,
        "rows": 2,
        "bays": 12,
        "gvmKg": 24000,
        "baseWetCabKg": 7900,
        "rackTareKg": 2100,
        "netPayloadKg": 14000,
        "bayLengthM": 1.07,
        "rackLengthM": 6.52,
        "rackWidthM": 2.48,
        "cabArchetype": "truck-cab-f240",
        "rackArchetype": "rack-f240-6x2",
        "cabOffsetX": -3.29,
        "wheelBaseM": 5.6,
        "maxSpeedMs": 9.8,
        "accelMs2": 2.5,
        "turnRate": 0.90,
        "deckY": 0.86,
        "examples": "FVD/FVR 17 t, FVL/FVY/FVZ 6×4 26 t, FXD/FXZ",
        "optionRule": "ISO 1161 20-ft corner castings; dual utility distribution hubs & CYC-GRD-XY deck.",
        "allowsHeavyCrown": True,
    },
    {
        "id": "RACK-FY320-XL",
        "label": "Twin-Steer Flagship (RACK-FY320-XL)",
        "adapterClass": "CA-900",
        "cols": 8,
        "rows": 2,
        "bays": 16,
        "gvmKg": 32000,
        "baseWetCabKg": 10200,
        "rackTareKg": 2950,
        "netPayloadKg": 18850,
        "bayLengthM": 1.07,
        "rackLengthM": 8.66,
        "rackWidthM": 2.48,
        "cabArchetype": "truck-cab-fy320",
        "rackArchetype": "rack-fy320-8x2",
        "cabOffsetX": -4.36,
        "wheelBaseM": 6.8,
        "maxSpeedMs": 9.2,
        "accelMs2": 2.2,
        "turnRate": 0.78,
        "deckY": 0.86,
        "examples": "FYH / FYJ 320-355 8×4 Twin-Steer (32 t GVM / 45 t GCM)",
        "optionRule": "Dual subframe articulation joints; full 3D CYC-MAT-XYZ puzzle deck & surgical suites.",
        "allowsHeavyCrown": True,
    },
]

CROWN_OPTIONS = [
    {"id": "ROF-SOL-01", "name": "Gullwing Solar & Shade Canopy", "tareKg": 115, "powerSupplyW": 2000, "archetype": "crown-solar", "desc": "Walkable N-type solar array (+2.0 kW continuous 48 V DC charge in daylight)."},
    {"id": "CRN-GNT-01", "name": "Overhead Telescopic Gantry Crane", "tareKg": 210, "powerSupplyW": 0, "archetype": "crown-crane", "desc": "Self-loading vertical drop & swap gantry for bays B1..B8."},
    {"id": "ROF-SPR-01", "name": "Ember-Deluge & Biosecurity Spray Crown", "tareKg": 95, "powerSupplyW": 0, "archetype": "crown-spray", "desc": "Perimeter stainless deluge nozzles for bushfire protection & washdown."},
    {"id": "CYC-GAT-AFT", "name": "Aft U-Frame Straddle Drop-Gate", "tareKg": 180, "powerSupplyW": 0, "archetype": "gate-straddle", "desc": "Optical AprilTag handover gate for MOB-AMR-UND / CMP-MOW-01 rovers."},
]

FAMILY_COLORS = {
    "Campground & CDS": [0.16, 0.62, 0.44, 1.0],
    "Cold-Chain & Intermodal": [0.22, 0.58, 0.86, 1.0],
    "Utility & Power": [0.92, 0.64, 0.14, 1.0],
    "Emergency & Forestry": [0.84, 0.22, 0.18, 1.0],
    "Civil, Grid & Mining": [0.46, 0.50, 0.56, 1.0],
    "Clinical, Comms & Edge": [0.90, 0.92, 0.95, 1.0],
    "Rack, Crown & Handling": [0.30, 0.36, 0.44, 1.0],
    "Depot & Robotics": [0.54, 0.36, 0.78, 1.0],
}


def classify_sku(sku: str, name: str, class_text: str, hw: str):
    prefix = sku.split("-")[0]
    upper_all = f"{sku} {name} {hw}".upper()

    if prefix in {"CMP"}:
        family = "Campground & CDS"
    elif prefix in {"CLD", "INT", "COML"} or sku.startswith("AIR-"):
        family = "Cold-Chain & Intermodal"
    elif prefix in {"TNK", "PWR", "NRG", "THM", "UTIL", "PMP", "SDG"} and "COM" not in sku:
        family = "Utility & Power"
    elif prefix in {"FIR", "FOR", "MAR", "HAZ", "REC", "SEC", "VOL"}:
        family = "Emergency & Forestry"
    elif prefix in {"RD", "PIP", "GRD", "MIN", "WRK", "IND", "AGR", "REL"}:
        family = "Civil, Grid & Mining"
    elif prefix in {"MED", "COM", "CIV", "WEL", "IOT", "SDG"}:
        family = "Clinical, Comms & Edge"
    elif prefix in {"ROF", "CRN", "CYC", "RPR", "ADP", "CA", "RACK"}:
        family = "Rack, Crown & Handling"
    elif prefix in {"DEP", "MOB"}:
        family = "Depot & Robotics"
    else:
        family = "Utility & Power"

    # Archetype mapping (12 pure .10d physical archetypes)
    if sku in {"CMP-VAC-01", "PIP-VAC-01"} or ("VACUUM" in upper_all and "SEPTIC" in upper_all):
        archetype = "pod-vacuum-septic"
    elif sku in {"CMP-CDS-STN", "CMP-CDS-PRC", "CMP-WST-CMP"} or "CDS" in sku:
        archetype = "pod-cds-recycling"
    elif prefix == "VOL" or "HAZ" in prefix or "FLAMMABLE" in upper_all or "EXPLOSIV" in upper_all:
        archetype = "pod-volatile-vault"
    elif prefix in {"FIR", "MAR"} and ("PUMP" in upper_all or "FOAM" in upper_all or "ATK" in sku or "DEWATER" in upper_all):
        archetype = "pod-fire-pump"
    elif prefix == "PWR" and ("BAT" in sku or "INV" in sku or "GWY" in sku or "SHOR" in sku) or sku == "GRD-EVB-01":
        archetype = "pod-battery"
    elif prefix in {"COM", "SDG"} and ("COM" in sku or "SAT" in sku or "SNS" in sku or "RAN" in upper_all):
        archetype = "pod-comms-mast"
    elif prefix in {"MED", "WEL"} or sku == "AGR-VET-01":
        archetype = "pod-clinical"
    elif prefix in {"TNK"} or "WATER" in upper_all and prefix in {"SDG", "WEL", "PMP"}:
        archetype = "pod-tank"
    elif prefix in {"CLD", "COML"} and ("CLD" in sku or "REEF" in upper_all or "COLD" in upper_all or "CHILL" in upper_all):
        archetype = "pod-reefer"
    elif prefix in {"MOB"} or sku in {"CMP-MOW-01", "COM-UAV-01", "SEC-ROV-01", "DEP-SHT-01"}:
        archetype = "pod-amr-ugv"
    elif prefix in {"INT", "AIR", "DEP", "ROF", "CRN", "CYC"} or "SPREADER" in upper_all or "INTERMODAL" in upper_all:
        archetype = "pod-intermodal-frame"
    else:
        archetype = "pod-workshop"

    # Parse U height if present
    u_match = re.search(r"(\d{1,2})\s*U\b", f"{class_text} {hw}", re.IGNORECASE)
    if u_match:
        u_height = max(6, min(28, int(u_match.group(1))))
    else:
        u_defaults = {
            "pod-battery": 10,
            "pod-amr-ugv": 10,
            "pod-tank": 14,
            "pod-comms-mast": 14,
            "pod-workshop": 16,
            "pod-fire-pump": 18,
            "pod-cds-recycling": 18,
            "pod-vacuum-septic": 18,
            "pod-intermodal-frame": 16,
            "pod-volatile-vault": 20,
            "pod-reefer": 22,
            "pod-clinical": 24,
        }
        u_height = u_defaults.get(archetype, 16)

    # Deterministic realistic masses & power draw
    if archetype == "pod-battery":
        dry_kg, wet_kg, watts = 240, 240, -2400  # supplies 2.4 kW continuous 48 V DC
    elif archetype == "pod-fire-pump":
        dry_kg, wet_kg, watts = 260, 820, 2400
    elif archetype == "pod-tank":
        dry_kg, wet_kg, watts = 180, 720, 350
    elif archetype == "pod-vacuum-septic":
        dry_kg, wet_kg, watts = 270, 780, 1400
    elif archetype == "pod-reefer":
        dry_kg, wet_kg, watts = 290, 740, 1200
    elif archetype == "pod-clinical":
        dry_kg, wet_kg, watts = 310, 460, 1500
    elif archetype == "pod-volatile-vault":
        dry_kg, wet_kg, watts = 285, 520, 300
    elif archetype == "pod-cds-recycling":
        dry_kg, wet_kg, watts = 185, 420, 450
    elif archetype == "pod-comms-mast":
        dry_kg, wet_kg, watts = 160, 190, 650
    elif archetype == "pod-amr-ugv":
        dry_kg, wet_kg, watts = 125, 165, 400
    elif archetype == "pod-intermodal-frame":
        dry_kg, wet_kg, watts = 190, 510, 200
    else:
        dry_kg, wet_kg, watts = 195, 390, 900

    if sku == "PWR-APU-01":
        watts = -3600  # diesel/fuel APU supplies 3.6 kW

    # Coupler tier
    if archetype in {"pod-fire-pump", "pod-vacuum-septic"} or "HIGH-FLOW" in upper_all or "PTO" in upper_all:
        coupler = "TierU3_HighFlowProcess"
    elif archetype in {"pod-tank", "pod-clinical"} or "WATER" in upper_all or "SANITARY" in upper_all or "THERMAL" in upper_all:
        coupler = "TierU2_SanitaryThermalWet"
    else:
        coupler = "TierU1_DryPowerData"

    # Env / segregation class
    if prefix == "VOL" or "FLAMMABLE" in upper_all or "DETONATOR" in upper_all or "SOLVENT" in upper_all:
        env_class = "ClassD_EX"
    elif "INFECTIOUS" in upper_all or "BIOSAFETY" in upper_all or sku == "VOL-BIO-BSL":
        env_class = "ClassD_BIO"
    elif prefix in {"MED", "COM", "SEC"}:
        env_class = "ClassAPlus"
    elif prefix in {"FIR", "PWR"}:
        env_class = "ClassA"
    else:
        env_class = "ClassB"

    # Job relevance tags
    jobs = ["warehouse"]
    if prefix in {"CLD", "INT", "MAR", "COML"}:
        jobs.append("port")
    if prefix in {"CMP", "WEL", "SDG", "MOB"} or sku in {"ROF-SOL-01", "PWR-BAT-01", "TNK-WTR-RAW"}:
        jobs.append("campground")
    if prefix in {"FIR", "MED", "COM", "SEC", "VOL", "SDG", "TNK"}:
        jobs.append("fireground")
    if prefix in {"AGR", "CLD", "SDG", "WEL", "WRK", "GRD", "PIP", "RD", "MIN"}:
        jobs.append("orchard")

    # Fine-grained colour override for hero visual clarity
    rgba = list(FAMILY_COLORS[family])
    if sku == "PWR-BAT-01":
        rgba = [0.96, 0.72, 0.12, 1.0]
    elif sku == "SDG-WTR-ATM" or sku == "TNK-WTR-RAW":
        rgba = [0.14, 0.64, 0.88, 1.0]
    elif sku == "VOL-FLM-01" or sku == "VOL-BAT-QRN":
        rgba = [0.92, 0.44, 0.10, 1.0]
    elif sku == "CMP-VAC-01":
        rgba = [0.36, 0.48, 0.34, 1.0]
    elif sku == "CMP-CDS-STN":
        rgba = [0.12, 0.68, 0.42, 1.0]
    elif sku == "CMP-MOW-01":
        rgba = [0.28, 0.74, 0.36, 1.0]
    elif sku == "MED-POD-01":
        rgba = [0.92, 0.95, 0.97, 1.0]

    return {
        "family": family,
        "archetype": archetype,
        "uHeight": u_height,
        "dryKg": dry_kg,
        "wetKg": wet_kg,
        "watts": watts,
        "coupler": coupler,
        "envClass": env_class,
        "rgba": rgba,
        "jobs": jobs,
    }


def n3_esc(val: str) -> str:
    return (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def safe_id(sku: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", sku)


def main() -> None:
    if not DOCX_PATH.exists():
        raise FileNotFoundError(f"System Spec docx not found: {DOCX_PATH}")

    with zipfile.ZipFile(DOCX_PATH) as z:
        root = ET.fromstring(z.read("word/document.xml"))

    tables = root.findall(".//w:tbl", NS)
    seen: dict[str, dict] = {}
    items: list[dict] = []

    for tbl_idx in range(12, 46):
        if tbl_idx >= len(tables):
            break
        rows = tables[tbl_idx].findall(".//w:tr", NS)
        for row in rows[1:]:
            cells = [
                " ".join("".join(t.text or "" for t in c.findall(".//w:t", NS)).split())
                for c in row.findall(".//w:tc", NS)
            ]
            if len(cells) < 2:
                continue
            raw_sku = cells[0].strip()
            if not raw_sku or raw_sku.lower().startswith("sku"):
                continue
            # Handle compound SKU cells like "ABC-01 / ABC-02" cleanly
            primary_sku = raw_sku.split()[0].strip(",;:/")
            if not re.match(r"^[A-Z]{2,5}-[A-Z0-9-]{2,14}$", primary_sku):
                continue
            if primary_sku in seen:
                continue
            name = cells[1].strip()
            class_text = cells[2].strip() if len(cells) > 2 else ""
            hw_summary = cells[3].strip() if len(cells) > 3 else ""
            meta = classify_sku(primary_sku, name, class_text, hw_summary)
            rec = {
                "sku": primary_sku,
                "name": name,
                "classText": class_text,
                "hardwareSummary": hw_summary,
                "sourceTable": f"SystemSpec:Table{tbl_idx}",
                "hero": primary_sku in HERO_SKUS,
                **meta,
            }
            seen[primary_sku] = rec
            items.append(rec)

    for extra in EXTRA_ONTOLOGY_SKUS:
        if extra["sku"] in seen:
            continue
        meta = classify_sku(extra["sku"], extra["name"], extra["classText"], extra["hardwareSummary"])
        # Preserve curated ontology values
        meta.update({
            "uHeight": extra["uHeight"],
            "dryKg": extra["dryKg"],
            "wetKg": extra["wetKg"],
            "watts": extra["watts"],
            "coupler": extra["coupler"],
            "envClass": extra["envClass"],
        })
        rec = {
            "sku": extra["sku"],
            "name": extra["name"],
            "classText": extra["classText"],
            "hardwareSummary": extra["hardwareSummary"],
            "sourceTable": extra["sourceTable"],
            "hero": extra["sku"] in HERO_SKUS,
            **meta,
        }
        seen[extra["sku"]] = rec
        items.append(rec)

    # Sort heroes first, then alphabetically by SKU
    items.sort(key=lambda r: (0 if r["hero"] else 1, r["family"], r["sku"]))

    jobs = [
        {
            "id": "job-warehouse-rerole",
            "title": "Smart Warehouse Rapid Re-Role",
            "env": "warehouse",
            "recommendedRack": "RACK-N80-S",
            "recommendedCrown": ["ROF-SOL-01", "CRN-GNT-01"],
            "requiredSkus": ["WRK-TLS-01", "PWR-BAT-01", "CLD-HRT-01"],
            "zone": {"x": 9.5, "z": 0.0, "radius": 4.2, "label": "Dispatch Gate"},
            "brief": "Swap municipal workshop, 48 V LiFePO4 plinth, and harvest reefer onto the truck, pass Gate 1–4 SHACL checks, and pull into the Dispatch Gate.",
            "actionLabel": "Complete Re-Role Check",
            "rewardAud": 1850,
            "civicImpact": "Turnaround cut from 45 min to 8 min",
            "utilisationPct": 88,
        },
        {
            "id": "job-port-coldchain",
            "title": "Port & Wharf Cold-Chain Transfer",
            "env": "port",
            "recommendedRack": "RACK-F240-L",
            "recommendedCrown": ["ROF-SOL-01", "CRN-GNT-01"],
            "requiredSkus": ["CLD-HRT-01", "CLD-FSH-01", "PWR-BAT-01"],
            "zone": {"x": 11.0, "z": -3.5, "radius": 4.6, "label": "Wharf Crane Berth"},
            "brief": "Load twin cold-chain reefers with a 48 V battery plinth and drive to the Wharf Crane Berth for unbroken trawler-to-ISO-20ft container custody transfer.",
            "actionLabel": "Crane Transfer to ISO-20ft Dock",
            "rewardAud": 3400,
            "civicImpact": "Zero cold-chain break (+3 days shelf life)",
            "utilisationPct": 92,
        },
        {
            "id": "job-campground-singlepass",
            "title": "National Park Single-Pass Mission (Slide 13)",
            "env": "campground",
            "recommendedRack": "RACK-N80-S",
            "recommendedCrown": ["ROF-SOL-01", "CRN-GNT-01", "CYC-GAT-AFT"],
            "requiredSkus": ["CMP-VAC-01", "CMP-CDS-STN", "CMP-MOW-01", "PWR-BAT-01"],
            "zone": {"x": 10.5, "z": 2.0, "radius": 4.5, "label": "Camp Service Pad"},
            "brief": "One truck replaces three: pump septic vault, crane-swap full 10c CDS recycling kiosk, and lower the aft straddle gate to deploy the autonomous mower.",
            "actionLabel": "Run 3-Step Single-Pass Service",
            "rewardAud": 2600,
            "civicImpact": "2 diesel trips saved · 10c CDS fundraised",
            "utilisationPct": 91,
        },
        {
            "id": "job-bushfire-rapid",
            "title": "Rural Fire Shed 5-Min Rapid Re-Role",
            "env": "fireground",
            "recommendedRack": "RACK-N80-S",
            "recommendedCrown": ["ROF-SPR-01", "CRN-GNT-01"],
            "requiredSkus": ["FIR-PMP-01", "TNK-WTR-RAW", "SDG-COM-MSH", "PWR-BAT-01"],
            "zone": {"x": 10.0, "z": -1.5, "radius": 4.6, "label": "Firebreak Staging"},
            "brief": "Equip the ember-deluge spray crown, load the 48 V foam pump, raw water tank, and HaLow disaster mesh pod. Hold dry/wet mass balanced for off-road run.",
            "actionLabel": "Activate Deluge & Comms Mesh",
            "rewardAud": 4200,
            "civicImpact": "Emergency coverage online in <6 min",
            "utilisationPct": 94,
        },
        {
            "id": "job-outback-microgrid",
            "title": "Outback Water & Clinical Relief",
            "env": "fireground",
            "recommendedRack": "RACK-F140-M",
            "recommendedCrown": ["ROF-SOL-01", "CRN-GNT-01"],
            "requiredSkus": ["SDG-WTR-ATM", "MED-POD-01", "PWR-BAT-01", "WEL-WTR-01"],
            "zone": {"x": -10.0, "z": 5.5, "radius": 4.6, "label": "Community Relief Pad"},
            "brief": "Deliver self-contained atmospheric water, potable treatment, clinical cold-vaccine outreach, and a 48 V micro-grid plinth to an off-grid reserve pad.",
            "actionLabel": "Deploy Standalone Community Plinths",
            "rewardAud": 3950,
            "civicImpact": "Autonomous 72 h water & clinic power",
            "utilisationPct": 89,
        },
    ]

    catalog = {
        "schema": "transport-cassettes.game-catalog/v1",
        "license": "CC-BY-NC-ND-4.0",
        "copyright": "Copyright (c) 2026 Timothy Charles Holborn",
        "excludedBackgroundIp": (
            "QualiaDB, Webizen, VibeScript, Etalon, Webizen AI Synth, Aether, Poet, "
            "Hypermedia-Production, .q42/.10d/.hmc engines and bundled WASM runtimes"
        ),
        "formatPolicy": "Pure QualiaDB (.10d v2 / .hmc / .q42 / .vibe) — zero GLB, <= 2K textures",
        "skuCount": len(items),
        "heroCount": sum(1 for x in items if x["hero"]),
        "racks": RACKS,
        "crownOptions": CROWN_OPTIONS,
        "families": list(FAMILY_COLORS.keys()),
        "jobs": jobs,
        "cartridges": items,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")

    # Emit valid UTF-8 N3 ontology for synth_compile_q42 -> data/game-catalog.q42
    lines = [
        "@prefix crg: <https://ns.webcivics.net/modular-rack/cartridge#> .",
        "@prefix rck: <https://ns.webcivics.net/modular-rack/rack#> .",
        "@prefix job: <https://ns.webcivics.net/modular-rack/job#> .",
        "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
        "# Transport Cassettes Game Catalogue (All 194+ System Spec SKUs + 5 Racks + 5 Jobs)",
        "# Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons",
        "",
        "rck:GameCatalogue a rck:CatalogueManifest ;",
        '    rdfs:label "Transport Cassettes Pure-QualiaDB Game Catalogue" ;',
        '    rck:copyrightHolder "Timothy Charles Holborn" ;',
        '    rck:licenseSpdx "CC-BY-NC-ND-4.0" ;',
        '    rck:formatPolicy "Pure .10d v2 / .hmc / .q42 (zero GLB, max 2K textures)" ;',
        '    rck:excludedBackgroundIp "QualiaDB, Webizen, VibeScript, Etalon, Synth, Aether, Poet, WASM runtimes" ;',
        f"    rck:skuCount {len(items)} .",
        "",
    ]

    for r in RACKS:
        rid = safe_id(r["id"])
        lines.extend([
            f"rck:{rid} a rck:RackFormFactor ;",
            f'    rdfs:label "{n3_esc(r["label"])}" ;',
            f'    rck:adapterClass "{n3_esc(r["adapterClass"])}" ;',
            f'    rck:bayCount {r["bays"]} ;',
            f'    rck:gvmKg {r["gvmKg"]} ;',
            f'    rck:rackTareKg {r["rackTareKg"]} ;',
            f'    rck:netPayloadKg {r["netPayloadKg"]} ;',
            f'    rck:assetArchetype "{n3_esc(r["rackArchetype"])}" .',
            "",
        ])

    for it in items:
        sid = safe_id(it["sku"])
        hero_lit = "true" if it["hero"] else "false"
        lines.extend([
            f"crg:{sid} a crg:Cartridge ;",
            f'    rdfs:label "{n3_esc(it["name"])}" ;',
            f'    crg:skuDesignator "{n3_esc(it["sku"])}" ;',
            f'    crg:familyLabel "{n3_esc(it["family"])}" ;',
            f'    crg:assetArchetype "{n3_esc(it["archetype"])}" ;',
            f'    crg:isHeroSku {hero_lit} ;',
            f'    crg:heightRackUnits {it["uHeight"]} ;',
            f'    crg:dryMassKg {it["dryKg"]:.1f} ;',
            f'    crg:wetMaxMassKg {it["wetKg"]:.1f} ;',
            f'    crg:powerDrawWatts {it["watts"]} ;',
            f'    crg:requiredCouplerTier "{n3_esc(it["coupler"])}" ;',
            f'    crg:environmentalClass "{n3_esc(it["envClass"])}" ;',
            f'    crg:sourceReference "{n3_esc(it["sourceTable"])}" ;',
            "    crg:enforcesProprietaryPartsPairingDrm false ;",
            "    crg:usesAdhesiveFreeSealChannel true .",
            "",
        ])

    for j in jobs:
        jid = safe_id(j["id"])
        req_str = ", ".join(j["requiredSkus"])
        lines.extend([
            f"job:{jid} a job:MissionContract ;",
            f'    rdfs:label "{n3_esc(j["title"])}" ;',
            f'    job:environment "{n3_esc(j["env"])}" ;',
            f'    job:recommendedRack "{n3_esc(j["recommendedRack"])}" ;',
            f'    job:requiredSkus "{n3_esc(req_str)}" ;',
            f'    job:rewardAud {j["rewardAud"]} ;',
            f'    job:utilisationTargetPct {j["utilisationPct"]} .',
            "",
        ])

    OUT_N3.parent.mkdir(parents=True, exist_ok=True)
    OUT_N3.write_text("\n".join(lines), encoding="utf-8")
    print(f"Extracted {len(items)} SKUs ({catalog['heroCount']} hero), {len(RACKS)} racks, {len(jobs)} jobs.")
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size} B)")
    print(f"Wrote {OUT_N3} ({OUT_N3.stat().st_size} B)")


if __name__ == "__main__":
    main()
