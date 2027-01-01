#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build ALL 218 Transport Cassettes Cartridges at Uniform Competition-Grade Quality
(Zero Hero/Filler Split!) using Synth v0.0.41.37 (RTX 5070 Vulkan).

Outputs per SKU (218 x 4 = 872 artifacts):
  - assets/catalogue/10d/<SKU>.10d          (Holographic .10d v2 + MAT5 PBR)
  - assets/catalogue/blueprints/<SKU>.svg   (Full-assembly HLR orthographic SVG)
  - assets/catalogue/thumbs/<SKU>.png       (384x384 RGB Vulkan 3/4 preview, ~8 MiB total)
  - assets/print/<SKU>-1to24.3mf            (Multi-part watertight 1:24 .3mf kit)

Also refreshes:
  - 12 assets/game/pod-*.10d archetypes
  - assets/game/asset-manifest.json (via build_asset_manifest.py)
  - data/print-manifest.json (bytes, sha256, partCount, triangles)

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from cad_lib import (
    CAT_10D,
    CAT_BP,
    CAT_TH,
    GAME_DIR,
    M_AL5083,
    M_AMBER,
    M_BRASS,
    M_CHEVRON,
    M_CHROME,
    M_CLIN_BLU,
    M_COBALT,
    M_DARK_INT,
    M_DIAMOND,
    M_EPDM,
    M_GLASS,
    M_GREEN_AG,
    M_HAZ_YEL,
    M_HOSE_BLU,
    M_HOSE_RED,
    M_HT540,
    M_LED_GRN,
    M_LED_RED,
    M_OLIVE,
    M_ORANGE_HV,
    M_PE_BLUE,
    M_PE_GREY,
    M_PURPLE,
    M_RED,
    M_SAND,
    M_SDG_BLUE,
    M_SDG_GOLD,
    M_SLATE,
    M_SOLAR,
    M_SS316L,
    M_TEAL,
    M_TYRE,
    M_WHITE,
    PRINT_DIR,
    ROOT,
    IndustrialCadBuilder,
    run_synth,
)

SPECS_JSON = ROOT / "specs" / "asset-plans" / "catalog-218-visual-specs.json"
PRINT_MANIFEST = ROOT / "data" / "print-manifest.json"
SCRATCH = Path(r"C:\github\synth\production\tc-all-218")

POD_MAP = {
    "CLD-HRT-01": "pod-reefer.10d",
    "TNK-WTR-POT": "pod-tank.10d",
    "FIR-PMP-01": "pod-fire-pump.10d",
    "WRK-TLS-01": "pod-workshop.10d",
    "MED-POD-01": "pod-clinical.10d",
    "PWR-BAT-01": "pod-battery.10d",
    "COM-SAT-01": "pod-comms-mast.10d",
    "CMP-CDS-STN": "pod-cds-recycling.10d",
    "CMP-VAC-01": "pod-vacuum-septic.10d",
    "VOL-BAT-QRN": "pod-volatile-vault.10d",
    "INT-ISO-20R": "pod-intermodal-frame.10d",
    "MOB-AMR-UND": "pod-amr-ugv.10d",
}


def _sku_hash(sku: str) -> int:
    return int(hashlib.sha256(sku.encode("utf-8")).hexdigest()[:8], 16)


def _palette_for_sku(spec: dict) -> tuple:
    """Return (body_mat, accent_mat, trim_mat) matched to family/domain/SKU prefix."""
    sku = spec["sku"].upper()
    fam = spec["family"]
    if sku.startswith("FIR-") or "Emergency" in fam:
        return (M_RED, M_CHEVRON, M_SS316L)
    if sku.startswith("FOR-"):
        return (M_OLIVE, M_AMBER, M_HT540)
    if sku.startswith("MED-"):
        return (M_WHITE, M_CLIN_BLU, M_SS316L)
    if sku.startswith("VOL-") or spec["envClass"] == "ClassD_EX":
        return (M_SLATE, M_HAZ_YEL, M_HT540)
    if spec["envClass"] == "ClassD_BIO":
        return (M_WHITE, M_PURPLE, M_SS316L)
    if sku.startswith("CLD-"):
        return (M_WHITE, M_TEAL, M_SS316L)
    if sku.startswith("CMP-"):
        return (M_GREEN_AG, M_CHEVRON, M_AL5083)
    if sku.startswith("PWR-") or sku.startswith("NRG-"):
        return (M_SLATE, M_AMBER, M_ORANGE_HV)
    if sku.startswith("COM-") or sku.startswith("EDG-"):
        return (M_AL5083, M_COBALT, M_HT540)
    if sku.startswith("SDG-"):
        return (M_SDG_BLUE, M_SDG_GOLD, M_WHITE)
    if sku.startswith("TNK-WTR") or "POT" in sku:
        return (M_PE_BLUE, M_SS316L, M_BRASS)
    if sku.startswith("TNK-WST") or "VAC" in sku or "SEP" in sku:
        return (M_PE_GREY, M_AMBER, M_HT540)
    if sku.startswith("TNK-FUE") or "DSL" in sku or "PET" in sku:
        return (M_SAND, M_RED, M_BRASS)
    if sku.startswith("MIN-") or sku.startswith("CIV-") or sku.startswith("GRD-"):
        return (M_AMBER, M_HT540, M_AL5083)
    if sku.startswith("WRK-") or sku.startswith("TRD-"):
        return (M_COBALT, M_CHEVRON, M_AL5083)
    if sku.startswith("INT-") or sku.startswith("DEP-"):
        return (M_AL5083, M_TEAL, M_HT540)
    return (M_SLATE, M_TEAL, M_AL5083)


def _dims_for_sku(spec: dict) -> tuple[float, float, float, float, float]:
    """Return (sx, sz, hx, hz, h_top) in exact metric metres."""
    fp = spec.get("bayFootprint", "1x1")
    sx, sz = 1.0, 1.0
    if fp == "2x1":
        sx = 2.0
    elif fp == "3x2":
        sx, sz = 2.2, 1.6  # compact display scale so 3/4 view frames nicely
    env = spec.get("envelopeMm") or {}
    raw_h = float(env.get("height", max(400, int(spec.get("uHeight", 16)) * 46))) / 1000.0
    h_top = max(0.32, min(1.32, raw_h))
    return sx, sz, 0.50 * sx, 0.46 * sz, h_top


# =========================================================================
# 10 Competition-Grade CAD Archetype Generators (uniform detail!)
# =========================================================================
def _gen_open_crash_cage(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    h0, h1 = 0.10, max(0.62, min(0.88, h_top))
    corners = [(-hx + 0.04, -hz + 0.04), (hx - 0.04, -hz + 0.04), (hx - 0.04, hz - 0.04), (-hx + 0.04, hz - 0.04)]
    for i, (cx, cz) in enumerate(corners):
        c.tube_segment((cx, h0, cz), (cx, h1, cz), 0.025, body, f"cp_{i}", 10, group="cage")
        nx, nz = corners[(i + 1) % 4]
        c.tube_segment((cx, h1, cz), (nx, h1, nz), 0.023, body, f"ct_{i}", 10, group="cage")
        c.tube_segment((cx, h0 + 0.03, cz), (nx, h0 + 0.03, nz), 0.021, body, f"cb_{i}", 8, group="cage")
        c.cyl_axis("y", cx, cz, h1 - 0.01, h1 + 0.045, 0.028, M_HT540, f"ll_{i}", 8, group="cage")
    c.tube_segment((-hx + 0.04, h0 + 0.04, -hz + 0.04), (-hx + 0.04, h1, hz - 0.04), 0.017, body, "dl", 8, group="cage")
    c.tube_segment((hx - 0.04, h0 + 0.04, -hz + 0.04), (hx - 0.04, h1, hz - 0.04), 0.017, body, "dr", 8, group="cage")
    # Pump engine skid + volute + exhaust + auxiliary tank
    c.chamf_box(-hx + 0.10, 0.105, -hz + 0.12, 0.10, 0.165, hz - 0.16, M_HT540, "skid_bund", 0.008, group="pump_skid")
    c.chamf_box(-0.34, 0.165, -0.26, 0.02, 0.44, 0.08, M_HT540, "eng_blk", 0.018, group="pump_skid")
    c.chamf_box(-0.32, 0.44, -0.22, -0.02, 0.52, 0.05, M_AL5083, "eng_hd", 0.010, group="pump_skid")
    c.cyl_axis("x", 0.54, -0.20, -0.36, 0.02, 0.050, M_SS316L, "exh", 12, group="pump_skid")
    c.cyl_axis("z", -0.14, 0.32, 0.10, 0.26, 0.135, M_AL5083, "volute", 18, group="pump_skid")
    c.dished_tank_x(0.40, -0.26, 0.08, 0.40, 0.11, accent, "aux_tank", 16, group="pump_skid")
    # Twin live hose reels strictly inboard w/ A-frames (zero Z-fighting!)
    for idx, (rx, hm) in enumerate([(0.16, M_HOSE_RED), (0.34, M_HOSE_BLU if h % 2 == 0 else M_AMBER)]):
        c.box(rx - 0.08, 0.105, 0.13, rx - 0.062, 0.36, 0.23, M_HT540, f"rbl_{idx}", group="reels")
        c.box(rx + 0.062, 0.105, 0.13, rx + 0.08, 0.36, 0.23, M_HT540, f"rbr_{idx}", group="reels")
        c.cyl_axis("x", 0.33, 0.18, rx - 0.054, rx + 0.054, 0.112, hm, f"hdrum_{idx}", 18, group="reels")
        c.cyl_axis("x", 0.33, 0.18, rx - 0.064, rx - 0.055, 0.142, M_SS316L, f"rfa_{idx}", 18, group="reels")
        c.cyl_axis("x", 0.33, 0.18, rx + 0.055, rx + 0.064, 0.142, M_SS316L, f"rfb_{idx}", 18, group="reels")
    # Brass manifold, pressure gauges & safety chevron
    c.cyl_axis("z", -0.34, 0.36, -0.34, 0.34, 0.024, M_BRASS, "manif", 10, group="pump_skid")
    for gx in (-0.28, -0.14):
        c.cyl_axis("z", gx, 0.54, 0.34, 0.40, 0.042, M_CHROME, f"g_{int(gx*100)}", 12, group="pump_skid")
    c.chamf_box(-0.42, 0.26, 0.36, -0.18, 0.50, 0.42, M_HT540, "ctrl", 0.008, group="pump_skid")
    c.box(-0.40, 0.10, hz - 0.04, 0.40, 0.145, hz - 0.025, M_CHEVRON, "fchev", group="cage", emit_print=False)


def _gen_open_tank_vessel(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    # Steel containment bund + protective corner frame posts
    c.chamf_box(-hx + 0.03, 0.10, -hz + 0.03, hx - 0.03, 0.20, hz - 0.03, M_HT540, "bund_pan", 0.012, group="frame")
    post_h = max(0.42, min(1.06, h_top))
    for cx in (-hx + 0.05, hx - 0.05):
        for cz in (-hz + 0.05, hz - 0.05):
            c.tube_segment((cx, 0.18, cz), (cx, post_h, cz), 0.022, M_HT540, f"fp_{int(cx*100)}_{int(cz*100)}", 8, group="frame")
    c.tube_segment((-hx + 0.05, post_h, -hz + 0.05), (hx - 0.05, post_h, -hz + 0.05), 0.020, M_HT540, "ft_b", 8, group="frame")
    c.tube_segment((-hx + 0.05, post_h, hz - 0.05), (hx - 0.05, post_h, hz - 0.05), 0.020, M_HT540, "ft_f", 8, group="frame")
    variant = h % 3
    if variant == 0:
        # Single horizontal dished vessel w/ straps, manway hatch, sight-glass & camlocks
        r = min((hz - 0.12), (post_h - 0.22) * 0.50)
        cy = 0.20 + r + 0.04
        c.dished_tank_x(cy, 0.0, -hx + 0.08, hx - 0.08, r, body, "vessel_main", 22, group="vessel")
        for sx in (-hx * 0.52, 0.0, hx * 0.52):
            c.cyl_axis("x", cy, 0.0, sx - 0.022, sx + 0.022, r + 0.012, trim, f"strap_{int(sx*100)}", 20, group="vessel", emit_print=False)
        c.cyl_axis("y", 0.0, 0.0, cy + r - 0.02, cy + r + 0.075, 0.14, M_SS316L, "manway", 16, group="vessel")
    elif variant == 1:
        # Twin vertical cylindrical pressure/fluid tanks w/ manifold header
        r = min(0.21, hx * 0.42)
        for sx in (-0.23, 0.23):
            c.dished_tank_y(sx, -0.02, 0.20, post_h - 0.04, r, body, f"vtank_{int(sx*100)}", 18, group="vessel")
            c.cyl_axis("y", sx, -0.02, post_h - 0.06, post_h + 0.03, 0.075, trim, f"vcap_{int(sx*100)}", 12, group="vessel")
        c.cyl_axis("z", 0.0, post_h - 0.08, -0.24, 0.24, 0.025, M_BRASS, "xheader", 10, group="vessel")
    else:
        # Twin horizontal saddle-mounted tanks (e.g. dual potable/grey or foam/water)
        r = min(0.185, (hz - 0.10) * 0.48)
        cy = 0.22 + r
        for idx, sz in enumerate((-0.20, 0.20)):
            c.dished_tank_x(cy, sz, -hx + 0.09, hx - 0.09, r, body if idx == 0 else accent, f"htank_{idx}", 18, group="vessel")
            c.cyl_axis("y", -0.15, sz, cy + r - 0.01, cy + r + 0.06, 0.075, M_SS316L, f"hcap_{idx}", 12, group="vessel")
    # Sight glass + brass dry-break discharge manifold + seated handwheel valve on outboard manifold face
    c.cyl_axis("y", hx - 0.14, hz - 0.08, 0.20, post_h - 0.04, 0.018, M_GLASS, "sight_glass", 10, group="fittings", emit_print=False)
    c.chamf_box(-0.24, 0.16, hz - 0.14, 0.24, 0.36, hz - 0.04, M_HT540, "valve_box", 0.008, group="fittings")
    for vx in (-0.12, 0.0, 0.12):
        c.cyl_axis("z", vx, 0.26, hz - 0.06, hz + 0.01, 0.026, M_BRASS, f"vcam_{int(vx*100)}", 10, group="fittings")
    c.cyl_axis("y", 0.0, hz - 0.09, 0.35, 0.42, 0.018, M_SS316L, "valve_stem", 10, group="fittings")
    c.cyl_axis("y", 0.0, hz - 0.09, 0.41, 0.435, 0.062, M_RED, "valve_wheel", 14, group="fittings")


def _gen_insulated_reefer(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.76, min(1.12, h_top))
    c.chamf_box(-hx + 0.02, 0.10, -hz + 0.02, hx - 0.02, y_top, hz - 0.02, M_WHITE, "reefer_shell", 0.024, group="shell")
    for cx in (-hx + 0.02, hx - 0.052):
        for cz in (-hz + 0.02, hz - 0.052):
            c.chamf_box(cx, 0.10, cz, cx + 0.032, y_top + 0.02, cz + 0.032, M_SS316L, f"cg_{int(cx*100)}_{int(cz*100)}", 0.006, group="shell")
    c.chamf_box(-hx + 0.01, y_top - 0.02, -hz + 0.01, hx - 0.01, y_top + 0.03, hz - 0.01, M_AL5083, "top_cap", 0.012, group="shell")
    # Roof plenum + side evaporator fan housing
    c.chamf_box(-hx + 0.08, y_top + 0.02, -hz + 0.12, hx * 0.42, y_top + 0.11, hz - 0.12, M_WHITE, "roof_plenum", 0.018, group="evap")
    ev_y0 = max(0.28, y_top * 0.40)
    c.chamf_box(-hx - 0.025, ev_y0, -0.34, -hx + 0.035, y_top - 0.08, 0.34, M_AL5083, "evap_box", 0.014, group="evap")
    c.cyl_axis("x", (ev_y0 + y_top - 0.08) * 0.5, 0.0, -hx - 0.04, -hx + 0.01, min(0.19, (y_top - ev_y0) * 0.36), M_HT540, "evap_fan", 20, group="evap")
    c.louvre_panel("x-", -hx - 0.025, ev_y0 + 0.04, ev_y0 + 0.22, -0.25, 0.25, 4, M_HT540, "ev_lv", group="evap")
    # Twin insulated cam-latch doors + EPDM gaskets + MKT digital readout
    for side, x0, x1 in [("l", -hx + 0.08, -0.01), ("r", 0.01, hx - 0.08)]:
        c.chamf_box(x0, 0.16, hz - 0.03, x1, y_top - 0.06, hz + 0.012, M_WHITE, f"door_{side}", 0.012, group="doors")
        c.box(x0 - 0.008, 0.152, hz - 0.024, x1 + 0.008, 0.168, hz - 0.004, M_EPDM, f"gb_{side}", group="doors", emit_print=False)
        c.box(x0 - 0.008, y_top - 0.068, hz - 0.024, x1 + 0.008, y_top - 0.052, hz - 0.004, M_EPDM, f"gt_{side}", group="doors", emit_print=False)
        bx = x1 - 0.075 if side == "l" else x0 + 0.075
        c.cyl_axis("y", bx, hz + 0.022, 0.18, y_top - 0.08, 0.011, M_SS316L, f"cam_{side}", 10, group="doors")
        c.chamf_box(bx - 0.030, y_top * 0.45, hz + 0.012, bx + 0.030, y_top * 0.57, hz + 0.034, M_HT540, f"hc_{side}", 0.005, group="doors")
        hx_pos = x0 + 0.01 if side == "l" else x1 - 0.01
        for hy in (0.28, y_top - 0.20):
            c.cyl_axis("y", hx_pos, hz + 0.018, hy - 0.032, hy + 0.032, 0.015, M_SS316L, f"hg_{side}_{int(hy*100)}", 8, group="doors")
    c.box(-hx + 0.04, y_top - 0.08, hz - 0.018, hx - 0.04, y_top - 0.035, hz - 0.005, accent, "cold_str_f", group="shell", emit_print=False)
    c.box(-hx + 0.04, y_top - 0.08, -hz + 0.005, hx - 0.04, y_top - 0.035, -hz + 0.018, accent, "cold_str_b", group="shell", emit_print=False)
    c.chamf_box(-hx + 0.16, y_top - 0.18, hz + 0.008, -hx + 0.32, y_top - 0.10, hz + 0.024, M_DARK_INT, "mkt_disp", 0.004, group="doors")
    c.box(-hx + 0.18, y_top - 0.16, hz + 0.022, -hx + 0.30, y_top - 0.12, hz + 0.026, M_LED_GRN, "mkt_led", group="doors", emit_print=False)
    # Side stiffener ribs & service hatch
    for vz in (-0.26, 0.0, 0.26):
        c.box(hx - 0.024, 0.14, vz - 0.012, hx - 0.012, y_top - 0.04, vz + 0.012, M_AL5083, f"sr_{int(vz*100)}", group="shell", emit_print=False)
    c.chamf_box(hx - 0.024, 0.36, -0.22, hx - 0.002, y_top - 0.22, 0.22, M_AL5083, "s_hatch", 0.008, group="shell")


def _gen_clinical_lab(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.84, min(1.22, h_top))
    c.chamf_box(-hx + 0.02, 0.10, -hz + 0.02, hx - 0.02, y_top, hz - 0.02, M_WHITE, "clin_shell", 0.024, group="shell")
    # Class A+ corner extrusions & colour-coded medical/bio band
    for cx in (-hx + 0.02, hx - 0.052):
        for cz in (-hz + 0.02, hz - 0.052):
            c.chamf_box(cx, 0.10, cz, cx + 0.032, y_top + 0.02, cz + 0.032, M_SS316L, f"mcg_{int(cx*100)}_{int(cz*100)}", 0.006, group="shell")
    c.box(-hx + 0.04, y_top - 0.14, hz - 0.015, hx - 0.04, y_top - 0.06, hz - 0.002, accent, "med_band_f", group="shell", emit_print=False)
    c.box(-hx + 0.04, y_top - 0.14, -hz + 0.002, hx - 0.04, y_top - 0.06, -hz + 0.015, accent, "med_band_b", group="shell", emit_print=False)
    # Recessed airlock sliding door + observation window + push-bar
    c.chamf_box(-hx + 0.10, 0.14, hz - 0.032, 0.08, y_top - 0.10, hz + 0.014, M_WHITE, "airlock_door", 0.012, group="doors")
    c.box(-hx + 0.18, y_top * 0.56, hz + 0.006, -0.02, y_top - 0.20, hz + 0.020, M_GLASS, "obs_win", group="doors", emit_print=False)
    c.cyl_axis("x", y_top * 0.44, hz + 0.034, -hx + 0.16, 0.02, 0.014, M_SS316L, "push_bar", 8, group="doors")
    # Medical supply locker / diagnostic screen on right side of front
    c.chamf_box(0.14, 0.34, hz - 0.02, hx - 0.08, y_top - 0.22, hz + 0.016, M_DARK_INT, "diag_bezel", 0.008, group="doors")
    c.box(0.17, 0.44, hz + 0.012, hx - 0.11, y_top - 0.26, hz + 0.020, accent, "diag_screen", group="doors", emit_print=False)
    # Rooftop HEPA HVAC plenum + twin sterile exhaust stacks + status strobe
    c.chamf_box(-hx + 0.12, y_top, -hz + 0.12, hx - 0.12, y_top + 0.14, hz - 0.12, M_AL5083, "hepa_hvac", 0.020, group="hvac")
    for ex in (-0.22, 0.22):
        c.cyl_axis("y", ex, -0.10, y_top + 0.12, y_top + 0.24, 0.055, M_SS316L, f"hepa_exh_{int(ex*100)}", 12, group="hvac")
    c.cyl_axis("y", hx - 0.16, hz - 0.16, y_top + 0.12, y_top + 0.22, 0.038, M_LED_GRN if spec["envClass"] != "ClassD_BIO" else M_LED_RED, "bio_beacon", 12, group="hvac")
    # Side medical O2 / gas canister manifold
    for i, cz in enumerate((-0.20, 0.0, 0.20)):
        c.dished_tank_y(hx + 0.01, cz, 0.16, y_top - 0.18, 0.052, M_CLIN_BLU if i == 0 else M_WHITE, f"o2_{i}", 12, group="shell")


def _gen_hazmat_vault(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.68, min(1.06, h_top))
    c.chamf_box(-hx + 0.03, 0.10, -hz + 0.03, hx - 0.03, y_top, hz - 0.03, M_SLATE, "blast_hull", 0.020, group="vault")
    # External vertical I-beam blast ribs all around
    for rx in (-hx + 0.12, -0.16, 0.16, hx - 0.12):
        c.box(rx - 0.022, 0.12, hz - 0.03, rx + 0.022, y_top - 0.02, hz + 0.018, M_HT540, f"rib_f_{int(rx*100)}", group="vault")
        c.box(rx - 0.022, 0.12, -hz - 0.018, rx + 0.022, y_top - 0.02, -hz + 0.03, M_HT540, f"rib_b_{int(rx*100)}", group="vault")
    # High-vis hazard chevron belly & crown bands
    c.box(-hx + 0.02, 0.12, hz - 0.01, hx - 0.02, 0.20, hz + 0.010, M_HAZ_YEL, "haz_bot", group="vault", emit_print=False)
    c.box(-hx + 0.02, y_top - 0.10, hz - 0.01, hx - 0.02, y_top - 0.02, hz + 0.010, M_HAZ_YEL, "haz_top", group="vault", emit_print=False)
    # Dogged pressure vault door + wheel latch
    c.chamf_box(-0.28, 0.22, hz - 0.02, 0.28, y_top - 0.14, hz + 0.028, M_HAZ_YEL, "vault_door", 0.014, group="door")
    c.cyl_axis("z", 0.0, (0.22 + y_top - 0.14) * 0.5, hz + 0.026, hz + 0.068, 0.11, M_HT540, "vault_wheel", 14, group="door")
    # Roof pressure-relief burst disc stack + inert gas cylinders + warning strobe
    c.cyl_axis("y", -0.18, 0.0, y_top, y_top + 0.18, 0.11, M_SS316L, "burst_stack", 14, group="relief")
    c.cone_axis("y", -0.18, 0.0, y_top + 0.17, y_top + 0.24, 0.13, 0.06, M_RED, "burst_cap", 14, group="relief")
    for gz in (-0.18, 0.08):
        c.dished_tank_y(0.24, gz, y_top, y_top + 0.22, 0.075, M_HAZ_YEL, f"n2_cyl_{int(gz*100)}", 12, group="relief")
    c.cyl_axis("y", hx - 0.12, hz - 0.12, y_top, y_top + 0.065, 0.044, M_LED_RED, "haz_strobe", 12, group="relief")


def _gen_enclosed_utility(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.54, min(1.12, h_top))
    c.chamf_box(-hx + 0.025, 0.10, -hz + 0.025, hx - 0.025, y_top, hz - 0.025, body, "util_hull", 0.020, group="enclosure")
    # Alloy corner extrusion frame + top perimeter cap
    for cx in (-hx + 0.022, hx - 0.052):
        for cz in (-hz + 0.022, hz - 0.052):
            c.chamf_box(cx, 0.10, cz, cx + 0.030, y_top + 0.015, cz + 0.030, trim, f"ue_{int(cx*100)}_{int(cz*100)}", 0.005, group="enclosure")
    c.chamf_box(-hx + 0.015, y_top - 0.02, -hz + 0.015, hx - 0.015, y_top + 0.025, hz - 0.015, M_AL5083, "ut_cap", 0.010, group="enclosure")
    # Accent stripe
    c.box(-hx + 0.04, y_top - 0.11, hz - 0.012, hx - 0.04, y_top - 0.05, hz - 0.001, accent, "u_str_f", group="enclosure", emit_print=False)
    c.box(-hx + 0.04, y_top - 0.11, -hz + 0.001, hx - 0.04, y_top - 0.05, -hz + 0.012, accent, "u_str_b", group="enclosure", emit_print=False)
    # 4 SKU-varied front/roof mechanical packages so neighbouring pods read uniquely!
    style = h % 4
    if style == 0:
        # Roller shutter bay + top solar cap + side vents
        for i in range(max(4, int((y_top - 0.24) / 0.075))):
            sy = 0.16 + i * 0.072
            if sy < y_top - 0.14:
                c.box(-hx + 0.12, sy, hz - 0.016, hx - 0.12, sy + 0.052, hz + 0.012, M_AL5083, f"slat_{i}", group="doors")
        c.box(-hx + 0.10, y_top + 0.022, -hz + 0.10, hx - 0.10, y_top + 0.045, hz - 0.10, M_SOLAR, "cap_pv", group="roof")
    elif style == 1:
        # Twin cam-latch doors + HMI display + rooftop cooling shroud
        for side, x0, x1 in [("l", -hx + 0.10, -0.015), ("r", 0.015, hx - 0.10)]:
            c.chamf_box(x0, 0.15, hz - 0.022, x1, y_top - 0.14, hz + 0.014, body, f"ud_{side}", 0.010, group="doors")
            bx = x1 - 0.06 if side == "l" else x0 + 0.06
            c.cyl_axis("y", bx, hz + 0.022, 0.18, y_top - 0.16, 0.010, M_SS316L, f"uc_{side}", 8, group="doors")
        c.chamf_box(-0.28, y_top + 0.02, -0.24, 0.28, y_top + 0.12, 0.24, M_HT540, "roof_cool", 0.014, group="roof")
        c.cyl_axis("y", 0.0, 0.0, y_top + 0.11, y_top + 0.15, 0.16, M_EPDM, "roof_fan", 16, group="roof")
    elif style == 2:
        # Industrial inverter/battery rack fascia w/ recessed louvres, busbar hood & exhaust stack
        c.chamf_box(-hx + 0.10, 0.18, hz - 0.018, 0.08, y_top - 0.14, hz + 0.018, M_HT540, "rack_door", 0.010, group="doors")
        c.louvre_panel("z+", hz + 0.018, 0.24, y_top - 0.24, -hx + 0.16, 0.02, 5, M_AL5083, "inv_lv", group="doors")
        c.chamf_box(0.14, y_top * 0.48, hz - 0.014, hx - 0.10, y_top - 0.16, hz + 0.018, M_DARK_INT, "hmi_pan", 0.006, group="doors")
        c.box(0.17, y_top * 0.54, hz + 0.016, hx - 0.13, y_top - 0.20, hz + 0.022, M_LED_GRN, "hmi_ok", group="doors", emit_print=False)
        c.cyl_axis("y", -hx + 0.18, -0.20, y_top + 0.02, y_top + 0.26, 0.048, M_SS316L, "exh_st", 12, group="roof")
    else:
        # Service kiosk / CDS / modular drawer bank w/ top equipment rails
        for i, dy in enumerate([0.16, 0.34, 0.52]):
            if dy + 0.13 < y_top - 0.10:
                c.chamf_box(-hx + 0.12, dy, hz - 0.016, hx - 0.12, dy + 0.13, hz + 0.018, M_AL5083 if i % 2 == 0 else accent, f"drw_{i}", 0.008, group="doors")
                c.box(-0.14, dy + 0.05, hz + 0.016, 0.14, dy + 0.08, hz + 0.032, M_HT540, f"dhdl_{i}", group="doors", emit_print=False)
        for sz in (-hz + 0.10, hz - 0.10):
            c.tube_segment((-hx + 0.10, y_top + 0.08, sz), (hx - 0.10, y_top + 0.08, sz), 0.018, M_SS316L, f"rrail_{int(sz*100)}", 8, group="roof")
            for sx in (-hx + 0.12, 0.0, hx - 0.12):
                c.cyl_axis("y", sx, sz, y_top + 0.015, y_top + 0.085, 0.015, M_HT540, f"rrp_{int(sx*100)}_{int(sz*100)}", 8, group="roof")
    # Side cooling louvres on both X faces
    c.louvre_panel("x+", hx - 0.020, 0.22, min(y_top - 0.14, 0.62), -0.24, 0.24, 4, M_HT540, "slv_r", group="enclosure")
    c.louvre_panel("x-", -hx + 0.020, 0.22, min(y_top - 0.14, 0.62), -0.24, 0.24, 4, M_HT540, "slv_l", group="enclosure")


def _gen_mast_crown(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    base_h = max(0.46, min(0.68, h_top * 0.62))
    c.chamf_box(-hx + 0.05, 0.10, -hz + 0.05, hx - 0.05, base_h, hz - 0.05, body, "comms_base", 0.020, group="base")
    c.louvre_panel("z+", hz - 0.04, 0.18, base_h - 0.10, -0.26, 0.26, 4, M_HT540, "c_lv", group="base")
    # Telescopic 3-stage mast
    c.cyl_axis("y", 0.0, -0.10, base_h, base_h + 0.34, 0.072, M_HT540, "mast_s1", 14, group="mast")
    c.cyl_axis("y", 0.0, -0.10, base_h + 0.32, base_h + 0.68, 0.050, M_AL5083, "mast_s2", 14, group="mast")
    c.cyl_axis("y", 0.0, -0.10, base_h + 0.66, base_h + 0.98, 0.032, M_SS316L, "mast_s3", 12, group="mast")
    # Radome / parabolic dish / UAV pad crown
    if "UAV" in spec["sku"].upper():
        c.chamf_box(-hx + 0.08, base_h, -hz + 0.08, hx - 0.08, base_h + 0.04, hz - 0.08, M_CHEVRON, "uav_pad", 0.010, group="head")
        c.sphere_like(0.0, base_h + 0.14, 0.0, 0.12, 0.06, 0.12, M_HT540, "uav_body", 14, group="head")
        for dx, dz in ((-0.22, -0.22), (0.22, -0.22), (-0.22, 0.22), (0.22, 0.22)):
            c.tube_segment((0.0, base_h + 0.14, 0.0), (dx, base_h + 0.14, dz), 0.014, M_HT540, f"arm_{int(dx*10)}_{int(dz*10)}", 6, group="head")
            c.cyl_axis("y", dx, dz, base_h + 0.15, base_h + 0.17, 0.09, M_EPDM, f"prop_{int(dx*10)}_{int(dz*10)}", 12, group="head", emit_print=False)
    else:
        c.sphere_like(0.0, base_h + 1.04, -0.10, 0.20, 0.16, 0.20, M_WHITE, "radome", 18, group="head")
        c.cyl_axis("y", 0.22, 0.14, base_h, base_h + 0.42, 0.018, accent, "omni_whip", 8, group="head")
    # Twin side solar fins
    for side in (-1, 1):
        c.chamf_box(side * 0.22 - 0.14, base_h + 0.04, 0.12, side * 0.22 + 0.14, base_h + 0.07, hz - 0.04, M_SOLAR, f"sol_wing_{side}", 0.005, group="base")


def _gen_robotic_carrier(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.58, min(0.88, h_top))
    # Garage hood w/ recessed front portal + alloy frame + roof solar cap
    c.chamf_box(-hx + 0.04, 0.10, -hz + 0.04, hx - 0.04, y_top, hz - 0.18, body, "garage_shell", 0.022, group="garage")
    c.chamf_box(-hx + 0.04, 0.10, hz - 0.20, hx - 0.04, 0.145, hz + 0.02, M_DIAMOND, "ramp_lip", 0.008, group="garage")
    c.chamf_box(-hx + 0.04, y_top - 0.08, hz - 0.20, hx - 0.04, y_top, hz - 0.08, M_HT540, "portal_brow", 0.010, group="garage")
    for side in (-1, 1):
        c.chamf_box(side * (hx - 0.08) - 0.04, 0.10, hz - 0.20, side * (hx - 0.08) + 0.04, y_top - 0.02, hz - 0.08, M_HT540, f"portal_j_{side}", 0.008, group="garage")
        c.box(side * (hx - 0.08) - 0.042, 0.16, hz - 0.10, side * (hx - 0.08) + 0.042, 0.28, hz - 0.075, M_CHEVRON, f"pchev_{side}", group="garage", emit_print=False)
    c.box(-hx + 0.12, y_top - 0.005, -hz + 0.12, hx - 0.12, y_top + 0.025, hz - 0.26, M_SOLAR, "dock_pv", group="garage")
    # Docked autonomous carrier cleanly centered on ramp w/ side-mounted cylinders/tracks (zero clipping!)
    c.chamf_box(-0.28, 0.20, -0.06, 0.28, 0.36, hz - 0.04, accent, "rover_hull", 0.018, group="rover")
    for sx in (-0.30, 0.30):
        c.chamf_box(sx - 0.045, 0.145, -0.02, sx + 0.045, 0.27, hz - 0.05, M_TYRE, f"rtrk_{int(sx*100)}", 0.025, group="rover")
        for rz in (0.04, 0.20, 0.34):
            c.cyl_axis("x", 0.205, rz, sx - 0.052, sx + 0.052, 0.052, M_AL5083, f"rrol_{int(sx*10)}_{int(rz*100)}", 12, group="rover")
    c.cyl_axis("y", 0.0, hz - 0.14, 0.35, 0.44, 0.060, M_GLASS, "rover_lidar", 14, group="rover")
    c.box(-0.18, 0.26, hz - 0.045, 0.18, 0.31, hz - 0.028, M_LED_GRN, "rover_eye", group="rover", emit_print=False)
    c.cyl_axis("y", 0.26, -0.16, y_top, y_top + 0.065, 0.036, M_LED_GRN, "dock_beacon", 10, group="garage")


def _gen_structural_hardware(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.36, min(0.88, h_top))
    # Precision CNC spaceframe gantry / jig / cycler module
    for cx in (-hx + 0.06, hx - 0.06):
        for cz in (-hz + 0.06, hz - 0.06):
            c.chamf_box(cx - 0.04, 0.10, cz - 0.04, cx + 0.04, y_top, cz + 0.04, M_HT540, f"sp_{int(cx*100)}_{int(cz*100)}", 0.006, group="frame")
    for sz in (-hz + 0.06, hz - 0.06):
        c.chamf_box(-hx + 0.06, y_top - 0.06, sz - 0.035, hx - 0.06, y_top + 0.02, sz + 0.035, accent, f"sb_{int(sz*100)}", 0.006, group="rails")
    c.chamf_box(-0.14, y_top - 0.02, -hz + 0.04, 0.14, y_top + 0.08, hz - 0.04, M_AL5083, "carriage", 0.010, group="rails")
    c.cyl_axis("z", 0.0, y_top + 0.03, -hz + 0.06, hz - 0.06, 0.028, M_CHROME, "leadscrew", 12, group="rails")
    for bx in (-0.28, 0.28):
        c.cyl_axis("y", bx, 0.0, 0.10, 0.20, 0.042, M_BRASS, f"datum_pin_{int(bx*100)}", 12, group="frame")


def _gen_intermodal_hardware(c: IndustrialCadBuilder, spec: dict, body, accent, trim, hx: float, hz: float, h_top: float, h: int) -> None:
    y_top = max(0.38, min(0.92, h_top))
    # Skeletal ISO / depot transfer cradle with twist-locks & hydraulic rams
    for cx in (-hx + 0.06, hx - 0.06):
        for cz in (-hz + 0.06, hz - 0.06):
            c.chamf_box(cx - 0.055, 0.10, cz - 0.055, cx + 0.055, y_top, cz + 0.055, M_HT540, f"ip_{int(cx*100)}_{int(cz*100)}", 0.008, group="cradle")
            c.chamf_box(cx - 0.065, y_top - 0.02, cz - 0.065, cx + 0.065, y_top + 0.05, cz + 0.065, M_CHEVRON, f"itl_{int(cx*100)}_{int(cz*100)}", 0.006, group="cradle")
    for sz in (-hz + 0.06, hz - 0.06):
        c.chamf_box(-hx + 0.04, 0.10, sz - 0.04, hx - 0.04, 0.18, sz + 0.04, body, f"ilr_{int(sz*100)}", 0.008, group="cradle")
        c.chamf_box(-hx + 0.04, y_top - 0.06, sz - 0.035, hx - 0.04, y_top, sz + 0.035, accent, f"itr_{int(sz*100)}", 0.006, group="cradle")
    for sx in (-hx * 0.45, 0.0, hx * 0.45):
        c.chamf_box(sx - 0.04, 0.10, -hz + 0.06, sx + 0.04, 0.17, hz - 0.06, M_DIAMOND, f"ixm_{int(sx*100)}", 0.006, group="cradle")
    for side in (-1, 1):
        c.cyl_axis("y", side * (hx * 0.35), 0.0, 0.18, y_top - 0.08, 0.032, M_CHROME, f"hram_{side}", 10, group="locks")


ARCHETYPE_GEN = {
    "open_crash_cage": _gen_open_crash_cage,
    "open_tank_vessel": _gen_open_tank_vessel,
    "insulated_reefer": _gen_insulated_reefer,
    "clinical_lab": _gen_clinical_lab,
    "hazmat_vault": _gen_hazmat_vault,
    "enclosed_utility": _gen_enclosed_utility,
    "mast_crown": _gen_mast_crown,
    "robotic_carrier": _gen_robotic_carrier,
    "structural_hardware": _gen_structural_hardware,
    "intermodal_hardware": _gen_intermodal_hardware,
}


def build_sku(spec: dict) -> IndustrialCadBuilder:
    sku = spec["sku"]
    name = spec["name"]
    c = IndustrialCadBuilder(sku, f"{sku} {name}", f"https://qualia.transport-cassettes.au/cartridge/{sku}")
    sx, sz, hx, hz, h_top = _dims_for_sku(spec)
    c.add_plinth_std_1x1(group="plinth", scale_x=sx, scale_z=sz)
    body, accent, trim = _palette_for_sku(spec)
    gen = ARCHETYPE_GEN.get(spec["visualArchetypeKey"], _gen_enclosed_utility)
    gen(c, spec, body, accent, trim, hx, hz, h_top, _sku_hash(sku))
    return c


def refresh_print_manifest(results_by_sku: dict[str, dict]) -> None:
    if not PRINT_MANIFEST.is_file():
        return
    pm = json.loads(PRINT_MANIFEST.read_text(encoding="utf-8"))
    pm["synthVersion"] = "0.0.41.37"
    # Update rack sizes
    for rid, rinfo in pm.get("racks", {}).items():
        fpath = ROOT / rinfo["file"]
        if fpath.is_file():
            rinfo["bytes"] = fpath.stat().st_size
    # Update cartridge entries (`items` dict in print-manifest.json)
    updated = 0
    items_node = pm.get("items", {})
    if isinstance(items_node, dict):
        for sku, entry in items_node.items():
            p = PRINT_DIR / f"{sku}-1to24.3mf"
            if p.is_file():
                entry["bytes"] = p.stat().st_size
                entry["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
                res = results_by_sku.get(sku)
                if res:
                    entry["partCount"] = len(res["print_parts"])
                    entry["parts"] = res["print_parts"]
                    entry["triangles"] = res["print_tris"]
                updated += 1
    PRINT_MANIFEST.write_text(json.dumps(pm, indent=2), encoding="utf-8")
    print(f"Updated {PRINT_MANIFEST} ({updated} SKU 3MF entries refreshed).")


def main() -> None:
    t0 = time.time()
    specs_doc = json.loads(SPECS_JSON.read_text(encoding="utf-8"))
    skus = specs_doc["skus"]
    if len(sys.argv) > 1 and sys.argv[1] == "--only-archetypes":
        wanted = set(sys.argv[2:])
        skus = [s for s in skus if s["visualArchetypeKey"] in wanted]
    print(f"Building {len(skus)} Transport Cassettes SKUs at uniform competition-grade quality...")

    def _run_sku(spec: dict) -> dict:
        sku = spec["sku"]
        b = build_sku(spec)
        dests = [CAT_10D / f"{sku}.10d"]
        if sku in POD_MAP:
            dests.append(GAME_DIR / POD_MAP[sku])
        return run_synth(
            b,
            f"{sku}.10d",
            dests,
            scratch_root=SCRATCH,
            bp_dest=CAT_BP / f"{sku}.svg",
            thumb_dest=CAT_TH / f"{sku}.png",
            print_3mf_dest=PRINT_DIR / f"{sku}-1to24.3mf",
            thumb_max_px=384,
            emit_blueprint=True,
            render_preview=True,
            keep_raw_previews=False,
        )

    results_by_sku: dict[str, dict] = {}
    errors: list[tuple[str, str]] = []
    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(_run_sku, s): s["sku"] for s in skus}
        for fut in as_completed(futs):
            sku = futs[fut]
            done += 1
            try:
                res = fut.result()
                results_by_sku[sku] = res
                if done % 25 == 0 or done == len(skus) or sku in POD_MAP:
                    print(f"  [{done:3d}/{len(skus)}] {sku:14s} {res['metrics']['triangles']:5d} tris | {res['bytes_10d']//1024:3d} KiB | 3MF parts={len(res['print_parts'])}")
            except Exception as e:
                errors.append((sku, str(e)))
                print(f"  [ERR] {sku}: {e}")

    elapsed = time.time() - t0
    print(f"\nFinished 218-SKU build in {elapsed:.1f}s: {len(results_by_sku)} OK, {len(errors)} ERR")
    summary_path = SCRATCH / "all-218-summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps({
        "elapsedSec": round(elapsed, 2),
        "okCount": len(results_by_sku),
        "errCount": len(errors),
        "errors": errors,
    }, indent=2), encoding="utf-8")
    if errors:
        raise SystemExit(1)

    refresh_print_manifest(results_by_sku)
    subprocess.run([sys.executable, str(ROOT / "tooling" / "build_asset_manifest.py")], check=True)


if __name__ == "__main__":
    main()
