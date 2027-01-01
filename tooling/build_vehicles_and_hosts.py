#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build ALL 6 Cab-Chassis Trucks (poiesis), 5 Scalable Racks, 4 Layer-4 Crowns/Gates,
8 Generic Intermodal Hosts (poiesis), and 2 Mobile Hosts (dolly + tracked UGV) using
Synth v0.0.41.37 with uniform competition-grade CAD detail, MAT5 PBR materials,
and multi-part watertight 1:24 .3mf print kits.

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence
"""
from __future__ import annotations

import json
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from cad_lib import (
    GAME_DIR,
    HOSTS_DIR,
    M_AL5083,
    M_AMBER,
    M_ANTIFOUL,
    M_BRASS,
    M_CHEVRON,
    M_CHROME,
    M_COBALT,
    M_DARK_INT,
    M_DIAMOND,
    M_EPDM,
    M_GLASS,
    M_GREEN_AG,
    M_HEADLAMP,
    M_HT540,
    M_LED_GRN,
    M_LED_RED,
    M_NAVY,
    M_ORANGE_HV,
    M_PE_GREY,
    M_RAIL_STL,
    M_RED,
    M_RUST_OX,
    M_SAND,
    M_SLATE,
    M_SOLAR,
    M_SS316L,
    M_TAG,
    M_TAIL_RED,
    M_TEAL,
    M_TYRE,
    M_WHITE,
    PRINT_KITS,
    PRINT_RACKS,
    PRINT_DIR,
    IndustrialCadBuilder,
    run_synth,
    write_poiesis_package,
)

SCRATCH = Path(r"C:\github\synth\production\tc-vehicles-hosts")


# =========================================================================
# A. 6 Generic OEM-Agnostic Cab-Chassis Trucks (C:\github\poiesis\*)
# =========================================================================
def _add_ladder_frame(c: IndustrialCadBuilder, x0: float, x1: float, y_bot: float, y_top: float, rail_z: float, fuel_x: float = 0.70, fuel_len: float = 0.85, adblue: bool = True, hv_packs: bool = False) -> None:
    for sz in (-rail_z, rail_z):
        c.box(x0, y_bot, sz - 0.036, x1, y_top, sz + 0.036, M_HT540, f"rail_{int(sz*100)}", group="chassis")
    n_xm = max(4, int((x1 - x0) / 0.95))
    for i in range(n_xm + 1):
        cx = x0 + 0.12 + i * ((x1 - x0 - 0.24) / n_xm)
        c.box(cx - 0.04, y_bot + 0.02, -rail_z + 0.03, cx + 0.04, y_top - 0.02, rail_z - 0.03, M_HT540, f"xm_{i}", group="chassis")
    if hv_packs:
        # 800 V under-frame orange HV battery enclosures (both sides)
        for side in (-1, 1):
            z0 = side * (rail_z + 0.04)
            z1 = side * (rail_z + 0.36)
            c.chamf_box(fuel_x - 0.55, y_bot - 0.22, min(z0, z1), fuel_x + 1.05, y_top - 0.04, max(z0, z1), M_ORANGE_HV, f"hv_pack_{side}", 0.022, group="chassis")
            for hx in (fuel_x - 0.25, fuel_x + 0.25, fuel_x + 0.75):
                c.box(hx - 0.03, y_bot - 0.23, min(z0, z1) - 0.008, hx + 0.03, y_top - 0.03, max(z0, z1) + 0.008, M_HT540, f"hv_strap_{side}_{int(hx*100)}", group="chassis", emit_print=False)
        # CCS2 charge port flap on LHS
        c.chamf_box(fuel_x - 0.88, y_bot - 0.06, -rail_z - 0.34, fuel_x - 0.62, y_top - 0.02, -rail_z - 0.05, M_COBALT, "ccs2_port", 0.015, group="chassis")
    else:
        c.chamf_box(fuel_x, y_bot - 0.24, rail_z + 0.04, fuel_x + fuel_len, y_top - 0.08, rail_z + 0.36, M_HT540, "tank_diesel", 0.025, group="chassis")
        for sx in (fuel_x + 0.16, fuel_x + fuel_len - 0.16):
            c.box(sx - 0.02, y_bot - 0.25, rail_z + 0.035, sx + 0.02, y_top - 0.07, rail_z + 0.37, M_SS316L, f"ts_{int(sx*100)}", group="chassis", emit_print=False)
        c.cyl_axis("y", fuel_x + fuel_len * 0.5, rail_z + 0.22, y_top - 0.09, y_top - 0.03, 0.042, M_CHROME, "fuel_cap", 12, group="chassis", emit_print=False)
        if adblue:
            c.chamf_box(fuel_x + 0.10, y_bot - 0.18, -rail_z - 0.30, fuel_x + 0.44, y_top - 0.08, -rail_z - 0.04, M_COBALT, "tank_adblue", 0.020, group="chassis")
        # Muffler / air-dryer tanks
        c.cyl_axis("x", y_bot - 0.06, -rail_z - 0.18, max(x0 + 0.6, fuel_x - 0.65), max(x0 + 1.15, fuel_x - 0.08), 0.115, M_AL5083, "muffler_dpf", 14, group="chassis")


def _add_axle_pair(c: IndustrialCadBuilder, ax_x: float, r_wheel: float, width: float, track_half: float, rail_z: float, y_rail_bot: float, dual: bool = False, tag: str = "a") -> None:
    c.cyl_axis("z", ax_x, r_wheel, -track_half, track_half, 0.078, M_HT540, f"axle_{tag}", 14, group="chassis")
    c.cyl_axis("x", r_wheel, 0.0, ax_x - 0.15, ax_x + 0.15, 0.15, M_HT540, f"diff_{tag}", 14, group="chassis")
    for side in (-1, 1):
        sz = side * rail_z
        c.chamf_box(ax_x - 0.46, r_wheel + 0.06, sz - 0.045, ax_x + 0.46, r_wheel + 0.18, sz + 0.045, M_HT540, f"lspr_{tag}_{side}", 0.008, group="chassis")
        c.box(ax_x - 0.06, r_wheel + 0.02, sz - 0.055, ax_x + 0.06, y_rail_bot + 0.02, sz + 0.055, M_AL5083, f"ub_{tag}_{side}", group="chassis")
        # Mudguard
        mz = side * (track_half + (0.04 if dual else 0.0))
        c.chamf_box(ax_x - r_wheel - 0.09, r_wheel * 2.0 + 0.04, mz - (0.28 if dual else 0.16), ax_x + r_wheel + 0.09, r_wheel * 2.0 + 0.11, mz + (0.28 if dual else 0.16), M_EPDM, f"mg_{tag}_{side}", 0.01, group="chassis")
        if dual:
            c.wheel_225_90r175(ax_x, r_wheel, side * (track_half - 0.12), width, r_wheel, f"w_{tag}_{side}_i", group="wheels")
            c.wheel_225_90r175(ax_x, r_wheel, side * (track_half + 0.14), width, r_wheel, f"w_{tag}_{side}_o", group="wheels")
        else:
            c.wheel_225_90r175(ax_x, r_wheel, side * track_half, width, r_wheel, f"w_{tag}_{side}", group="wheels")


def build_cab_n45() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-n45-urban", "VEH-N45-URB 4.5-6.5t Narrow Urban Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-n45-urban")
    _add_ladder_frame(c, -1.78, 2.24, 0.56, 0.72, 0.34, fuel_x=0.45, fuel_len=0.62, adblue=False)
    _add_axle_pair(c, -0.92, 0.36, 0.20, 0.76, 0.34, 0.56, dual=False, tag="f")
    _add_axle_pair(c, 1.52, 0.36, 0.19, 0.76, 0.34, 0.56, dual=True, tag="r")
    c.cyl_axis("x", 0.42, 0.0, -0.25, 1.38, 0.048, M_HT540, "propshaft", 10, group="chassis")
    c.sculpt_cabover_shell(x_front=-1.68, x_back=-0.02, half_w=0.92, y_floor=0.76, y_belt=1.42, y_roof=2.12, paint_mat=M_WHITE, accent_mat=M_COBALT, crew=False, wheel_x=-0.92, r_wheel=0.36)
    return c


def build_cab_n80() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-n80-4x4-crew", "REF-PLT-01 Isuzu NQS 80-175 4x4 Crew Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-n80-4x4-crew")
    _add_ladder_frame(c, -2.35, 3.30, 0.66, 0.86, 0.39, fuel_x=0.65, fuel_len=0.83, adblue=True)
    _add_axle_pair(c, -1.28, 0.425, 0.23, 0.84, 0.39, 0.66, dual=False, tag="f")
    _add_axle_pair(c, 2.115, 0.425, 0.22, 0.82, 0.39, 0.66, dual=True, tag="r")
    c.cyl_axis("x", 0.50, 0.0, -0.40, 1.96, 0.055, M_HT540, "propshaft", 12, group="chassis")
    c.sculpt_cabover_shell(x_front=-2.14, x_back=0.02, half_w=0.98, y_floor=0.92, y_belt=1.68, y_roof=2.48, paint_mat=M_WHITE, accent_mat=M_TEAL, crew=True, bullbar=True, snorkel=True, wheel_x=-1.28, r_wheel=0.425)
    return c


def build_cab_f140() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-f140-vocational", "VEH-F140-VOC 11-17t Medium Vocational Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-f140-vocational")
    _add_ladder_frame(c, -2.18, 4.38, 0.70, 0.94, 0.41, fuel_x=0.72, fuel_len=1.05, adblue=True)
    _add_axle_pair(c, -1.18, 0.47, 0.27, 0.98, 0.41, 0.70, dual=False, tag="f")
    _add_axle_pair(c, 2.95, 0.47, 0.25, 0.94, 0.41, 0.70, dual=True, tag="r")
    c.cyl_axis("x", 0.54, 0.0, -0.35, 2.75, 0.062, M_HT540, "propshaft", 12, group="chassis")
    # Hi-rail bogie mount brackets fore & aft
    for hx in (-1.92, 4.18):
        c.chamf_box(hx - 0.14, 0.48, -0.78, hx + 0.14, 0.70, 0.78, M_AMBER, f"hirail_brk_{int(hx*10)}", 0.012, group="chassis")
    c.sculpt_cabover_shell(x_front=-2.08, x_back=-0.02, half_w=1.16, y_floor=1.00, y_belt=1.78, y_roof=2.72, paint_mat=M_WHITE, accent_mat=M_AMBER, crew=False, snorkel=True, bullbar=True, wheel_x=-1.18, r_wheel=0.47)
    return c


def build_cab_f240() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-f240-heavy-6x4", "VEH-F240-ISO 17-26t Heavy 6x4 Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-f240-heavy-6x4")
    _add_ladder_frame(c, -2.28, 6.52, 0.72, 0.98, 0.41, fuel_x=0.80, fuel_len=1.35, adblue=True)
    _add_axle_pair(c, -1.26, 0.50, 0.29, 1.02, 0.41, 0.72, dual=False, tag="f")
    _add_axle_pair(c, 3.85, 0.50, 0.26, 0.96, 0.41, 0.72, dual=True, tag="r1")
    _add_axle_pair(c, 5.20, 0.50, 0.26, 0.96, 0.41, 0.72, dual=True, tag="r2")
    c.cyl_axis("x", 0.58, 0.0, -0.35, 3.65, 0.068, M_HT540, "propshaft", 12, group="chassis")
    c.sculpt_cabover_shell(x_front=-2.20, x_back=-0.02, half_w=1.20, y_floor=1.04, y_belt=1.86, y_roof=2.92, paint_mat=M_WHITE, accent_mat=M_COBALT, crew=False, snorkel=True, roof_deflector=True, wheel_x=-1.26, r_wheel=0.50)
    # Twin vertical chrome exhaust stacks behind cab
    for sz in (-0.98, 0.98):
        c.cyl_axis("y", 0.02, sz, 1.05, 3.12, 0.062, M_CHROME, f"vstack_{int(sz*100)}", 14, group="cab")
    return c


def build_cab_fy320() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-fy320-twin-steer", "VEH-FY320-8X4 26-32t Twin-Steer 8x4 Flagship Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-fy320-twin-steer")
    _add_ladder_frame(c, -2.35, 8.66, 0.72, 1.00, 0.41, fuel_x=2.25, fuel_len=1.55, adblue=True)
    # Twin-steer front axles!
    _add_axle_pair(c, -1.25, 0.51, 0.30, 1.04, 0.41, 0.72, dual=False, tag="f1")
    _add_axle_pair(c, 0.65, 0.51, 0.30, 1.04, 0.41, 0.72, dual=False, tag="f2")
    # Tandem rear drive bogie
    _add_axle_pair(c, 5.75, 0.51, 0.27, 0.96, 0.41, 0.72, dual=True, tag="r1")
    _add_axle_pair(c, 7.12, 0.51, 0.27, 0.96, 0.41, 0.72, dual=True, tag="r2")
    c.cyl_axis("x", 0.60, 0.0, 0.65, 5.55, 0.072, M_HT540, "propshaft", 12, group="chassis")
    c.sculpt_cabover_shell(x_front=-2.28, x_back=-0.02, half_w=1.22, y_floor=1.06, y_belt=1.90, y_roof=3.02, paint_mat=M_WHITE, accent_mat=M_TEAL, crew=False, snorkel=True, bullbar=True, roof_deflector=True, wheel_x=-1.25, r_wheel=0.51)
    for sz in (-1.02, 1.02):
        c.cyl_axis("y", 0.04, sz, 1.05, 3.24, 0.066, M_CHROME, f"vstack_{int(sz*100)}", 14, group="cab")
    return c


def build_cab_ev800() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("cab-chassis-ev800-bev", "VEH-EV800-NXT 800 V BEV / H2 Fuel-Cell Cab-Chassis", "https://qualia.poiesis.org/entities/cab-chassis-ev800-bev")
    # cabOffsetX = -2.65, rack-n80-3x2 front is at -1.655 -> +0.995 in cab-local X!
    _add_ladder_frame(c, -1.60, 4.28, 0.74, 0.96, 0.40, fuel_x=1.40, fuel_len=1.45, hv_packs=True)
    _add_axle_pair(c, -0.32, 0.435, 0.24, 0.88, 0.40, 0.74, dual=False, tag="f")
    _add_axle_pair(c, 3.08, 0.435, 0.23, 0.86, 0.40, 0.74, dual=True, tag="r")
    # eAxle rear motor housing + orange HV conduit runs
    c.cyl_axis("x", 0.56, 0.0, 2.75, 3.35, 0.19, M_COBALT, "e_axle_motor", 18, group="chassis")
    for sz in (-0.28, 0.28):
        c.cyl_axis("x", 0.82, sz, 1.0, 2.85, 0.026, M_ORANGE_HV, f"hv_bus_{int(sz*100)}", 10, group="chassis")
    c.sculpt_cabover_shell(x_front=-1.38, x_back=0.92, half_w=1.04, y_floor=0.96, y_belt=1.74, y_roof=2.66, paint_mat=M_WHITE, accent_mat=M_TEAL, crew=True, aero_ev=True, roof_deflector=True, wheel_x=-0.32, r_wheel=0.435)
    return c


# =========================================================================
# B. 5 Scalable Modular Racks (Slide 4 Open-Channel 3-Tier Spine!)
# =========================================================================
def build_rack(slug: str, title: str, sku_id: str, cols: int, width_m: float, catwalks: bool = False, iso_castings: bool = False, articulated_joint: bool = False) -> IndustrialCadBuilder:
    c = IndustrialCadBuilder(slug, title, f"https://qualia.transport-cassettes.au/hardware/{sku_id}")
    bay_l = 1.07
    total_l = cols * bay_l
    hx = total_l * 0.5
    hz = width_m * 0.5
    # Bay-slice posts & cross-bearers
    for i in range(cols + 1):
        sx = -hx + i * bay_l
        c.chamf_box(sx - 0.045, -0.04, -hz, sx + 0.045, 0.11, hz, M_HT540, f"xb_{i}", 0.008, group="rack_frame")
        for side in (-1, 1):
            c.chamf_box(sx - 0.04, 0.10, side * (hz - 0.03) - 0.038, sx + 0.04, 1.48, side * (hz - 0.03) + 0.038, M_HT540, f"p_{i}_{side}", 0.006, group="rack_frame")
            if i < cols:
                c.cyl_axis("z", sx, 1.32, side * (hz - 0.03), side * (hz + 0.025), 0.020, M_LED_GRN, f"led_{i}_{side}", 10, group="rack_frame", emit_print=False)
        c.chamf_box(sx - 0.04, 1.44, -hz, sx + 0.04, 1.52, hz, M_AL5083, f"tt_{i}", 0.006, group="rack_frame")
    # Longitudinal deck rails, crown rails & checker deck
    for sz in (-hz + 0.035, -0.14, 0.14, hz - 0.035):
        c.chamf_box(-hx, 0.02, sz - 0.035, hx, 0.115, sz + 0.035, M_HT540, f"lr_{int(sz*100)}", 0.006, group="rack_frame")
        c.chamf_box(-hx, 1.44, sz - 0.03, hx, 1.52, sz + 0.03, M_AL5083, f"cr_{int(sz*100)}", 0.006, group="rack_frame")
    c.chamf_box(-hx + 0.02, 0.095, -hz + 0.05, hx - 0.02, 0.125, hz - 0.05, M_DIAMOND, "deck_plate", 0.005, group="rack_frame")
    # Layer 2 — Slide 4 Open-Channel 3-Tier Spine
    c.box(-hx + 0.01, 0.12, -0.025, hx - 0.01, 1.38, 0.025, M_HT540, "spine_web", group="spine")
    for sy in (0.12, 0.44, 0.88, 1.34):
        c.chamf_box(-hx + 0.01, sy, -0.125, hx - 0.01, sy + 0.045, 0.125, M_AL5083, f"sh_{int(sy*100)}", 0.005, group="spine")
    for dz in (-0.075, 0.075):
        c.cyl_axis("x", 1.12, dz, -hx + 0.02, hx - 0.02, 0.036, M_COBALT, f"u1_{int(dz*100)}", 12, group="spine")
        c.box(-hx + 0.02, 0.72, dz - 0.022, hx - 0.02, 0.82, dz + 0.022, M_AMBER, f"u2b_{int(dz*100)}", group="spine")
        c.cyl_axis("x", 0.58, dz, -hx + 0.02, hx - 0.02, 0.032, M_BRASS, f"u2g_{int(dz*100)}", 10, group="spine")
        c.cyl_axis("x", 0.28, dz, -hx + 0.02, hx - 0.02, 0.045, M_SS316L, f"u3f_{int(dz*100)}", 12, group="spine")
    # Bay clamp heads
    for i in range(cols):
        bx = -hx + (i + 0.5) * bay_l
        for side in (-1, 1):
            c.chamf_box(bx - 0.14, 0.20, side * 0.11, bx + 0.14, 0.36, side * 0.175, M_AMBER, f"cl_{i}_{side}", 0.006, group="spine")
    if catwalks:
        for side in (-1, 1):
            c.chamf_box(-hx + 0.15, -0.02, side * (hz + 0.02), hx - 0.15, 0.03, side * (hz + 0.18), M_DIAMOND, f"catwalk_{side}", 0.005, group="rack_frame")
    if iso_castings:
        for cx in (-hx + 0.06, hx - 0.06):
            for cz in (-hz + 0.06, hz - 0.06):
                c.chamf_box(cx - 0.08, -0.06, cz - 0.08, cx + 0.08, 0.12, cz + 0.08, M_CHEVRON, f"iso_{int(cx*10)}_{int(cz*10)}", 0.008, group="rack_frame")
    if articulated_joint:
        for jx in (-hx * 0.33, hx * 0.33):
            c.cyl_axis("z", jx, -0.06, -0.45, 0.45, 0.065, M_AMBER, f"art_j_{int(jx*10)}", 12, group="rack_frame")
    # ADP-CH-UNI elastomer front flex-mounts
    for sz in (-0.42, 0.42):
        c.chamf_box(-hx + 0.10, -0.14, sz - 0.09, -hx + 0.32, 0.02, sz + 0.09, M_EPDM, f"fm_{int(sz*100)}", 0.01, group="rack_frame")
    # ADR Tailframe
    c.chamf_box(hx - 0.02, -0.18, -hz + 0.04, hx + 0.10, 0.10, hz - 0.04, M_HT540, "adr_bar", 0.012, group="tailframe")
    c.box(hx + 0.07, -0.12, -hz + 0.06, hx + 0.11, 0.06, hz - 0.06, M_CHEVRON, "adr_chev", group="tailframe", emit_print=False)
    for sz in (-hz + 0.18, hz - 0.42):
        c.chamf_box(hx, -0.10, sz, hx + 0.12, 0.06, sz + 0.24, M_TAIL_RED, f"tl_{int(sz*100)}", 0.008, group="tailframe")
    c.chamf_box(hx - 0.02, -0.26, -0.12, hx + 0.18, -0.08, 0.12, M_HT540, "tow_rx", 0.01, group="tailframe")
    return c


# =========================================================================
# C. 4 Layer-4 Crowns & Aft Drop-Gate
# =========================================================================
def build_crown_solar() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("crown-solar", "ROF-SOL-01 Bifurcated Gullwing Solar Crown", "https://qualia.transport-cassettes.au/hardware/ROF-SOL-01")
    for side in (-1, 1):
        z0, z1 = (0.04, 1.04) if side > 0 else (-1.04, -0.04)
        c.chamf_box(-1.58, 1.52, z0, 1.58, 1.57, z1, M_AL5083, f"sf_{side}", 0.008, group="panels")
        for px in (-1.05, 0.0, 1.05):
            c.box(px - 0.48, 1.565, z0 + 0.05, px + 0.48, 1.59, z1 - 0.05, M_SOLAR, f"pv_{int(px*10)}_{side}", group="panels")
        c.tube_segment((-1.2, 1.48, side * 0.08), (-1.2, 1.55, side * 0.62), 0.018, M_CHROME, f"stf_{side}", 8, group="hinges")
        c.tube_segment((1.2, 1.48, side * 0.08), (1.2, 1.55, side * 0.62), 0.018, M_CHROME, f"str_{side}", 8, group="hinges")
    return c


def build_crown_crane() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("crown-crane", "CRN-GNT-01 Overhead Bridge Gantry Hoist", "https://qualia.transport-cassettes.au/hardware/CRN-GNT-01")
    for sz in (-1.02, 1.02):
        c.chamf_box(-1.60, 1.52, sz - 0.04, 1.60, 1.64, sz + 0.04, M_HT540, f"gr_{int(sz*100)}", 0.008, group="rails")
    c.chamf_box(-0.18, 1.64, -1.16, 0.18, 1.84, 1.16, M_AMBER, "bridge", 0.015, group="trolley")
    c.chamf_box(-0.14, 1.56, 0.56, 0.14, 1.72, 1.06, M_HT540, "trolley", 0.010, group="trolley")
    c.cyl_axis("z", 0.0, 1.64, 0.66, 0.94, 0.09, M_SS316L, "drum", 16, group="trolley")
    c.tube_segment((0.0, 1.58, 0.80), (0.0, 1.06, 0.80), 0.014, M_CHROME, "wire", 8, group="spreader")
    c.chamf_box(-0.24, 0.96, 0.56, 0.24, 1.06, 1.04, M_CHEVRON, "spreader", 0.010, group="spreader")
    return c


def build_crown_spray() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("crown-spray", "ROF-SPR-01 Perimeter Ember-Deluge Spray Crown", "https://qualia.transport-cassettes.au/hardware/ROF-SPR-01")
    for sz in (-1.08, 1.08):
        c.cyl_axis("x", 1.58, sz, -1.60, 1.60, 0.036, M_RED, f"man_{int(sz*100)}", 12, group="manifold")
        for nx in (-1.35, -0.45, 0.45, 1.35):
            c.cone_axis("y", nx, sz, 1.60, 1.72, 0.022, 0.044, M_BRASS, f"noz_{int(nx*10)}_{int(sz*100)}", 10, group="nozzles")
    for sx in (-1.58, 0.0, 1.58):
        c.cyl_axis("z", sx, 1.58, -1.08, 1.08, 0.030, M_SS316L, f"xpipe_{int(sx*100)}", 12, group="manifold")
    c.chamf_box(-0.22, 1.56, -0.22, 0.22, 1.72, 0.22, M_AMBER, "beacon_base", 0.012, group="manifold")
    c.cyl_axis("y", 0.0, 0.0, 1.72, 1.88, 0.10, M_RED, "ember_beacon", 16, group="nozzles")
    return c


def build_gate_straddle() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("gate-straddle", "CYC-GAT-AFT Aft Straddle Drop-Gate & Rover Ramp", "https://qualia.transport-cassettes.au/hardware/CYC-GAT-AFT")
    for sz in (-1.02, 1.02):
        c.chamf_box(1.56, 0.02, sz - 0.045, 1.74, 1.52, sz + 0.045, M_HT540, f"spost_{int(sz*100)}", 0.008, group="frame")
        c.cyl_axis("y", 1.72, sz, 0.18, 1.38, 0.036, M_CHROME, f"ram_{int(sz*100)}", 12, group="hydraulics")
    c.chamf_box(1.56, 1.44, -1.06, 1.76, 1.56, 1.06, M_AMBER, "header", 0.010, group="frame")
    # Sloped folding diamond-plate ramp deck (stowed partially upright)
    c.chamf_box(1.74, 0.06, -0.96, 1.86, 1.12, 0.96, M_DIAMOND, "ramp_gate", 0.012, group="ramp")
    c.box(1.86, 0.12, -0.92, 1.88, 0.22, 0.92, M_CHEVRON, "ramp_chev", group="ramp", emit_print=False)
    return c


# =========================================================================
# D. 8 Generic Intermodal Hosts (C:\github\poiesis\*) + 2 Mobile Hosts
# =========================================================================
def build_host_trawler() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("commercial-fishing-trawler-workboat", "HST-MAR-TRW Commercial Fishing Trawler & Workboat", "https://qualia.poiesis.org/entities/commercial-fishing-trawler-workboat")
    # Curved chined hull: oxide antifoul lower hull + navy topsides lofted cleanly inside one silhouette!
    keel_secs = [
        [(-5.5, -0.95, -0.04), (-5.0, -0.95, 0.40), (3.8, -0.95, 0.50), (4.8, -0.95, 0.28), (4.8, -0.95, -0.28), (3.8, -0.95, -0.50), (-5.0, -0.95, -0.40)],
        [(-5.9, -0.20, -0.10), (-4.5, -0.20, 1.38), (4.5, -0.20, 1.68), (5.1, -0.20, 1.50), (5.1, -0.20, -1.50), (4.5, -0.20, -1.68), (-4.5, -0.20, -1.38)],
    ]
    c.curved_loft(keel_secs, M_ANTIFOUL, "hull_antifoul", samples=3, interpolation="cubic", shading="smooth", group="hull")
    secs = [
        [(-5.9, -0.22, -0.10), (-4.5, -0.22, 1.42), (4.5, -0.22, 1.72), (5.1, -0.22, 1.54), (5.1, -0.22, -1.54), (4.5, -0.22, -1.72), (-4.5, -0.22, -1.42)],
        [(-6.4, 0.85, -0.16), (-4.2, 0.85, 1.94), (4.8, 0.85, 2.06), (5.2, 0.85, 1.88), (5.2, 0.85, -1.88), (4.8, 0.85, -2.06), (-4.2, 0.85, -1.94)],
    ]
    c.curved_loft(secs, M_NAVY, "hull_top", samples=3, interpolation="cubic", shading="smooth", group="hull")
    # Crisp waterline rub-rail & exhaust funnel + lifebuoy
    for side in (-1, 1):
        c.box(-4.2, 0.78, side * 1.96 - 0.04, 4.9, 0.88, side * 1.96 + 0.04, M_AMBER, f"rub_{side}", group="hull", emit_print=False)
    c.cyl_axis("y", -0.65, 0.85, 0.94, 3.35, 0.14, M_HT540, "exhaust_stack", 12, group="superstructure")
    c.cyl_axis("z", -2.2, 1.68, 1.48, 1.58, 0.28, M_AMBER, "lifebuoy", 14, group="superstructure", emit_print=False)
    # Non-skid working aft deck + gunwales + INT-MAR-DCK cradle pad
    c.chamf_box(-4.2, 0.82, -1.92, 5.15, 0.94, 1.92, M_SLATE, "work_deck", 0.04, group="hull")
    for side in (-1, 1):
        c.chamf_box(-4.2, 0.94, side * 1.88 - 0.08, 5.15, 1.42, side * 1.88 + 0.08, M_WHITE, f"bulwark_{side}", 0.02, group="hull")
        for bx in (-1.2, 1.4, 3.8):
            c.cyl_axis("y", bx, side * 1.88, 1.42, 1.62, 0.07, M_HT540, f"bollard_{int(bx*10)}_{side}", 10, group="hull")
    # Forward wheelhouse w/ raked glazing + mast + radar dome
    c.chamf_box(-3.6, 0.94, -1.48, -0.8, 2.95, 1.48, M_WHITE, "wheelhouse", 0.06, group="superstructure")
    c.taper_prism((-3.75, -0.75), (-1.52, 1.52), 2.92, (-3.55, -0.85), (-1.42, 1.42), 3.12, M_WHITE, "wh_brow", 0.05, group="superstructure")
    c.box(-3.66, 2.02, -1.24, -3.52, 2.68, 1.24, M_GLASS, "wh_front_glass", group="superstructure", emit_print=False)
    for side in (-1, 1):
        c.box(-3.2, 2.02, side * 1.44 - 0.06, -1.4, 2.64, side * 1.44 + 0.06, M_GLASS, f"wh_side_glass_{side}", group="superstructure", emit_print=False)
    c.cyl_axis("y", -2.2, 0.0, 3.12, 5.25, 0.09, M_AL5083, "mast", 12, group="superstructure")
    c.cyl_axis("y", -2.2, 0.0, 4.42, 4.72, 0.42, M_WHITE, "radome", 18, group="superstructure")
    # Aft hydraulic A-frame gantry + 4x cassette deck cradle
    for side in (-1, 1):
        c.tube_segment((4.6, 0.94, side * 1.65), (5.05, 4.15, side * 1.45), 0.11, M_AMBER, f"afr_{side}", 12, group="gantry")
    c.tube_segment((5.05, 4.15, -1.45), (5.05, 4.15, 1.45), 0.12, M_AMBER, "afr_top", 12, group="gantry")
    c.chamf_box(0.45, 0.94, -1.15, 3.05, 1.12, 1.15, M_DIAMOND, "mar_dck_cradle", 0.02, group="hull")
    return c


def build_host_barge() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("coastal-roro-landing-barge", "HST-MAR-BRG Coastal Ro-Ro Landing Barge", "https://qualia.poiesis.org/entities/coastal-roro-landing-barge")
    c.chamf_box(-5.5, -0.75, -2.95, 5.5, 0.72, 2.95, M_NAVY, "barge_hull", 0.18, group="hull")
    c.chamf_box(-5.2, -0.82, -2.75, 5.2, -0.52, 2.75, M_ANTIFOUL, "barge_bottom", 0.15, group="hull")
    c.chamf_box(-5.2, 0.70, -2.55, 5.2, 0.84, 2.55, M_SLATE, "barge_deck", 0.02, group="hull")
    for side in (-1, 1):
        c.chamf_box(-5.2, 0.82, side * 2.74 - 0.18, 5.2, 1.52, side * 2.74 + 0.18, M_WHITE, f"coam_{side}", 0.03, group="hull")
    # Hinged bow ramp w/ twin hydraulic lift cables
    c.chamf_box(-6.95, 0.56, -2.28, -5.35, 0.78, 2.28, M_DIAMOND, "bow_ramp", 0.03, group="ramp")
    for side in (-1, 1):
        c.chamf_box(-5.55, 0.82, side * 2.48 - 0.14, -5.25, 2.85, side * 2.48 + 0.14, M_AMBER, f"ramp_pyl_{side}", 0.02, group="ramp")
        c.tube_segment((-5.4, 2.65, side * 2.48), (-6.75, 0.74, side * 2.15), 0.025, M_CHROME, f"rcab_{side}", 8, group="ramp")
    # Offset aft bridge cabin
    c.chamf_box(2.4, 0.82, 0.95, 4.9, 3.25, 2.75, M_WHITE, "aft_bridge", 0.05, group="bridge")
    c.box(2.36, 2.25, 1.15, 2.48, 2.92, 2.55, M_GLASS, "br_glass", group="bridge", emit_print=False)
    # Twin stern propulsion pods
    for side in (-1, 1):
        c.chamf_box(5.45, -0.52, side * 1.45 - 0.25, 5.95, 0.52, side * 1.45 + 0.25, M_HT540, f"pod_{side}", 0.04, group="hull")
    return c


def build_host_tractor_sled() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("narrow-row-orchard-tractor", "HST-AGR-SLD Narrow-Row Orchard Tractor & Slave Sled", "https://qualia.poiesis.org/entities/narrow-row-orchard-tractor")
    # Tractor chassis & sculpted curved green bonnet
    c.chamf_box(-1.55, 0.52, -0.34, 0.95, 0.88, 0.34, M_HT540, "t_chassis", 0.02, group="tractor")
    c.curved_loft([
        c._rect_ring(-1.58, -0.05, 0.84, -0.44, 0.44, 0.10),
        c._rect_ring(-1.52, -0.05, 1.18, -0.41, 0.41, 0.12),
        c._rect_ring(-1.42, -0.05, 1.48, -0.35, 0.35, 0.13),
    ], M_GREEN_AG, "bonnet", samples=3, interpolation="cubic", shading="smooth", group="tractor")
    c.chamf_box(-1.60, 0.92, -0.32, -1.52, 1.38, 0.32, M_HT540, "grille", 0.015, group="tractor")
    # Glazed ROPS cab
    c.chamf_box(0.0, 0.88, -0.56, 1.05, 2.28, 0.56, M_HT540, "rops_frame", 0.03, group="tractor")
    c.box(-0.02, 1.26, -0.52, 1.07, 2.18, 0.52, M_GLASS, "rops_glass", group="tractor", emit_print=False)
    c.chamf_box(-0.08, 2.26, -0.62, 1.12, 2.38, 0.62, M_GREEN_AG, "cab_roof", 0.03, group="tractor")
    # Large cleated rear tyres & steerable fronts
    c.wheel_225_90r175(-1.05, 0.36, -0.66, 0.24, 0.36, "tf_l", group="wheels", studs=6)
    c.wheel_225_90r175(-1.05, 0.36, 0.66, 0.24, 0.36, "tf_r", group="wheels", studs=6)
    c.wheel_225_90r175(0.75, 0.62, -0.76, 0.38, 0.62, "tr_l", group="wheels", studs=8)
    c.wheel_225_90r175(0.75, 0.62, 0.76, 0.38, 0.62, "tr_r", group="wheels", studs=8)
    # Drawbar + towed INT-ORC-SLD cassette sled behind!
    c.tube_segment((1.05, 0.44, 0.0), (1.78, 0.38, 0.0), 0.045, M_HT540, "drawbar", 10, group="sled")
    c.chamf_box(1.78, 0.28, -0.62, 3.08, 0.44, 0.62, M_AL5083, "slave_sled", 0.02, group="sled")
    for sx in (2.02, 2.84):
        c.wheel_225_90r175(sx, 0.24, -0.70, 0.20, 0.24, f"sl_{int(sx*10)}", group="sled", studs=5)
        c.wheel_225_90r175(sx, 0.24, 0.70, 0.20, 0.24, f"sr_{int(sx*10)}", group="sled", studs=5)
    return c


def build_host_abattoir_bay() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("abattoir-cleanroom-dock-bay", "HST-CLN-ABT Abattoir Cleanroom Dock Bay & Meat-Rail Switch", "https://qualia.poiesis.org/entities/abattoir-cleanroom-dock-bay")
    c.chamf_box(-1.85, 0.0, -1.65, 1.85, 0.14, 1.65, M_SS316L, "floor_pad", 0.015, group="bay")
    for side in (-1, 1):
        c.chamf_box(-1.85, 0.12, side * 1.56 - 0.10, 1.85, 2.95, side * 1.56 + 0.10, M_WHITE, f"wall_{side}", 0.02, group="bay")
    c.chamf_box(-1.85, 2.85, -1.66, 1.85, 3.06, 1.66, M_WHITE, "ceiling", 0.02, group="bay")
    # Overhead tubular 316L meat-rail gantry + pneumatic switch
    for sz in (-0.42, 0.42):
        c.cyl_axis("x", 2.48, sz, -1.78, 1.78, 0.042, M_SS316L, f"mrail_{int(sz*100)}", 12, group="rails")
    c.chamf_box(-0.35, 2.38, -0.58, 0.35, 2.66, 0.58, M_COBALT, "abt_sw1", 0.015, group="rails")
    # Airlock strip curtain slats at portal
    for cz in (-0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9):
        c.box(-1.82, 0.22, cz - 0.10, -1.78, 2.46, cz + 0.10, M_GLASS, f"curtain_{int(cz*10)}", group="bay", emit_print=False)
    return c


def build_host_iso_liner() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("iso-668-20ft-40ft-reefer-container", "HST-SEA-ISO ISO 668 20-ft High-Cube Reefer Liner", "https://qualia.poiesis.org/entities/iso-668-20ft-40ft-reefer-container")
    # Exact ISO 20-ft High-Cube envelope: 6.058 x 2.438 x 2.896 m!
    c.chamf_box(-3.029, 0.04, -1.219, 3.029, 2.86, 1.219, M_WHITE, "iso_shell", 0.03, group="box")
    # Corrugation ribs along both sides
    for i in range(18):
        rx = -2.75 + i * 0.32
        for side in (-1, 1):
            c.box(rx - 0.045, 0.18, side * 1.224 - 0.016, rx + 0.045, 2.74, side * 1.224 + 0.016, M_AL5083, f"rib_{i}_{side}", group="box", emit_print=False)
    # 8x ISO 1161 corner castings
    for cx in (-2.96, 2.96):
        for cy in (0.09, 2.81):
            for cz in (-1.15, 1.15):
                c.chamf_box(cx - 0.09, cy - 0.09, cz - 0.09, cx + 0.09, cy + 0.09, cz + 0.09, M_HT540, f"c_{int(cx)}_{int(cy)}_{int(cz)}", 0.01, group="box")
    # Front recessed reefer evaporator unit
    c.chamf_box(-3.16, 0.28, -1.04, -2.98, 2.66, 1.04, M_SLATE, "reefer_unit", 0.03, group="evap")
    c.cyl_axis("x", 1.98, -0.45, -3.22, -3.12, 0.36, M_HT540, "rfan_l", 20, group="evap")
    c.cyl_axis("x", 1.98, 0.45, -3.22, -3.12, 0.36, M_HT540, "rfan_r", 20, group="evap")
    # Twin rear doors w/ stainless cam lock bars
    for side in (-1, 1):
        c.chamf_box(3.01, 0.16, (0.02 if side > 0 else -1.14), 3.10, 2.72, (1.14 if side > 0 else -0.02), M_WHITE, f"rdoor_{side}", 0.02, group="doors")
        for bz in (side * 0.25, side * 0.65):
            c.cyl_axis("y", 3.12, bz, 0.20, 2.68, 0.022, M_SS316L, f"cam_{int(bz*100)}", 10, group="doors")
    return c


def build_host_air_uld() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("iata-pmc-air-cargo-pallet", "HST-AIR-ULD IATA PMC/P6P Air Cargo Pallet", "https://qualia.poiesis.org/entities/iata-pmc-air-cargo-pallet")
    # Exact PMC 3,175 x 2,438 mm
    c.chamf_box(-1.5875, 0.0, -1.219, 1.5875, 0.032, 1.219, M_AL5083, "pmc_sheet", 0.008, group="pallet")
    for sz in (-1.20, 1.20):
        c.chamf_box(-1.5875, 0.0, sz - 0.045, 1.5875, 0.072, sz + 0.045, M_RED, f"nas_z_{int(sz*100)}", 0.008, group="rails")
    for sx in (-1.56, 1.56):
        c.chamf_box(sx - 0.045, 0.0, -1.20, sx + 0.045, 0.072, 1.20, M_RED, f"nas_x_{int(sx*100)}", 0.008, group="rails")
    for px in (-1.2, -0.4, 0.4, 1.2):
        for pz in (-1.22, 1.22):
            c.cyl_axis("y", px, pz, 0.06, 0.11, 0.024, M_SS316L, f"ring_{int(px*10)}_{int(pz*10)}", 8, group="rails")
    return c


def build_host_helicopter() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("utility-cargo-helicopter-sling", "HST-AIR-HEL Utility Cargo Helicopter & Sling Bridle", "https://qualia.poiesis.org/entities/utility-cargo-helicopter-sling")
    # Streamlined multi-station fuselage + bubble canopy
    f_secs = [
        self._rect_safe(c, -4.45, -3.55, 1.15, -0.45, 0.45, 0.25),
        self._rect_safe(c, -4.15, 1.65, 1.05, -0.92, 0.92, 0.42),
        self._rect_safe(c, -3.20, 2.25, 1.85, -1.04, 1.04, 0.46),
        self._rect_safe(c, -2.10, 1.80, 2.75, -0.82, 0.82, 0.36),
    ]
    c.curved_loft(f_secs, M_WHITE, "fuselage", samples=4, interpolation="cubic", shading="smooth", group="fuselage")
    c.sphere_like(-3.55, 1.95, 0.0, 0.95, 0.65, 0.84, M_GLASS, "bubble_canopy", 18, group="fuselage")
    # High-vis orange rescue stripe + twin turbine cowlings
    c.box(-2.8, 1.56, -1.06, 1.9, 1.72, 1.06, M_AMBER, "rescue_stripe", group="fuselage", emit_print=False)
    for sz in (-0.42, 0.42):
        c.dished_tank_x(2.85, sz, -0.85, 1.55, 0.32, M_SLATE, f"turbine_{int(sz*100)}", 16, group="fuselage")
    # Sleek tapered tubular tail boom + horizontal stabiliser + vertical fin + tail rotor
    c.cone_axis("x", 2.18, 0.0, 1.65, 7.95, 0.34, 0.14, M_WHITE, "tail_boom", 16, group="tail")
    c.chamf_box(6.45, 2.18, -1.32, 7.05, 2.28, 1.32, M_AMBER, "h_stab", 0.02, group="tail")
    c.taper_prism((7.25, 8.15), (-0.08, 0.08), 2.08, (7.75, 8.45), (-0.05, 0.05), 3.65, M_AMBER, "v_fin", 0.03, group="tail")
    c.cyl_axis("z", 7.95, 3.05, 0.06, 0.24, 0.09, M_HT540, "trotor_hub", 12, group="rotors")
    c.tube_segment((7.95, 2.30, 0.22), (7.95, 3.80, 0.22), 0.055, M_EPDM, "trotor_b1", 8, group="rotors")
    c.tube_segment((7.20, 3.05, 0.22), (8.70, 3.05, 0.22), 0.055, M_EPDM, "trotor_b2", 8, group="rotors")
    # Main rotor mast + 4 articulated blades
    c.cyl_axis("y", -0.35, 0.0, 2.72, 3.72, 0.16, M_HT540, "mrotor_mast", 14, group="rotors")
    c.cyl_axis("y", -0.35, 0.0, 3.65, 3.84, 0.34, M_SLATE, "mrotor_hub", 16, group="rotors")
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        bx = -0.35 + math.cos(ang) * 5.25
        bz = math.sin(ang) * 5.25
        c.tube_segment((-0.35, 3.78, 0.0), (bx, 3.86, bz), 0.10, M_EPDM, f"mblade_{int(ang*10)}", 8, group="rotors")
    # Tubular skids + cross tubes + belly cargo hook sling bridle
    for side in (-1, 1):
        c.cyl_axis("x", 0.14, side * 1.18, -2.55, 2.25, 0.075, M_HT540, f"skid_{side}", 12, group="skids")
        for sx in (-1.35, 0.85):
            c.tube_segment((sx, 0.18, side * 1.16), (sx, 1.06, side * 0.72), 0.062, M_HT540, f"strut_{int(sx*10)}_{side}", 10, group="skids")
    c.cyl_axis("y", -0.15, 0.0, 0.78, 1.06, 0.12, M_CHEVRON, "belly_hook", 12, group="skids")
    for cx in (-0.42, 0.42):
        for cz in (-0.40, 0.40):
            c.tube_segment((-0.15, 0.80, 0.0), (cx, -0.35, cz), 0.015, M_AMBER, f"bridle_{int(cx*10)}_{int(cz*10)}", 6, group="skids", emit_print=False)
    return c


def _rect_safe(c: IndustrialCadBuilder, x0: float, x1: float, y: float, z0: float, z1: float, ch: float):
    return c._rect_ring(x0, x1, y, z0, z1, ch)


class _SelfShim:
    _rect_safe = staticmethod(_rect_safe)


self = _SelfShim()


def build_host_rail_flatwagon() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("rail-skeletal-flatwagon-20ft", "HST-RAL-FLR Skeletal Rail Flatwagon (20-ft Container Ready)", "https://qualia.poiesis.org/entities/rail-skeletal-flatwagon-20ft")
    # Deck chassis rails & cross-bolsters (length 7.6m, standard gauge 1.435m)
    for sz in (-0.72, 0.72):
        c.chamf_box(-3.8, 0.96, sz - 0.11, 3.8, 1.24, sz + 0.11, M_RUST_OX, f"w_sill_{int(sz*100)}", 0.015, group="frame")
    for cx in (-3.6, -2.1, 0.0, 2.1, 3.6):
        c.chamf_box(cx - 0.14, 0.96, -1.24, cx + 0.14, 1.22, 1.24, M_HT540, f"w_bol_{int(cx*10)}", 0.012, group="frame")
    # ISO corner twist-lock pedestals
    for cx in (-3.02, 3.02):
        for cz in (-1.20, 1.20):
            c.chamf_box(cx - 0.10, 1.22, cz - 0.10, cx + 0.10, 1.36, cz + 0.10, M_CHEVRON, f"tl_{int(cx*10)}_{int(cz*10)}", 0.008, group="frame")
    # Two articulated 2-axle rail bogies w/ flanged steel wheels!
    for bi, bx in enumerate((-2.55, 2.55)):
        for side in (-1, 1):
            c.chamf_box(bx - 1.05, 0.42, side * 0.92 - 0.08, bx + 1.05, 0.78, side * 0.92 + 0.08, M_RAIL_STL, f"bog_f_{bi}_{side}", 0.015, group="bogies")
            c.cyl_axis("y", bx, side * 0.92, 0.56, 0.88, 0.11, M_AMBER, f"bspr_{bi}_{side}", 12, group="bogies")
        for ax in (bx - 0.82, bx + 0.82):
            c.cyl_axis("z", ax, 0.44, -0.84, 0.84, 0.085, M_RAIL_STL, f"rax_{bi}_{int(ax*10)}", 12, group="bogies")
            c.rail_wheel_flanged(ax, 0.44, -0.717, 0.44, f"rw_{bi}_{int(ax*10)}_l", group="bogies")
            c.rail_wheel_flanged(ax, 0.44, 0.717, 0.44, f"rw_{bi}_{int(ax*10)}_r", group="bogies")
    # Air brake cylinder & knuckle couplers
    c.dished_tank_x(0.84, 0.0, -0.58, 0.58, 0.18, M_HT540, "air_res", 16, group="frame")
    for ex in (-3.98, 3.98):
        c.chamf_box(ex - 0.22, 0.86, -0.22, ex + 0.22, 1.14, 0.22, M_RAIL_STL, f"coup_{int(ex*10)}", 0.02, group="frame")
    return c


def build_host_dolly() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("host-dolly", "MOB-DLY-01 Passive Towable Plinth Transfer Dolly", "https://qualia.transport-cassettes.au/hardware/MOB-DLY-01")
    c.chamf_box(-0.58, 0.18, -0.54, 0.58, 0.26, 0.54, M_HT540, "d_deck", 0.012, group="deck")
    c.box(-0.56, 0.25, -0.52, 0.56, 0.28, 0.52, M_DIAMOND, "d_top", group="deck")
    for cx in (-0.455, 0.455):
        for cz in (-0.415, 0.415):
            c.cyl_axis("y", cx, cz, 0.28, 0.34, 0.024, M_SS316L, f"spin_{int(cx*100)}_{int(cz*100)}", 10, group="deck")
            c.wheel_225_90r175(cx, 0.10, cz, 0.075, 0.10, f"cw_{int(cx*100)}_{int(cz*100)}", group="casters", studs=4)
    c.tube_segment((-0.58, 0.22, 0.0), (-1.18, 0.30, 0.0), 0.025, M_CHEVRON, "tow_tongue", 10, group="tow")
    c.cyl_axis("y", -1.20, 0.0, 0.26, 0.34, 0.045, M_HT540, "tow_eye", 12, group="tow")
    return c


def build_host_ugv_tracked() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("host-ugv-tracked", "MOB-UGV-4X4 Tracked Electric All-Terrain Plinth Carrier", "https://qualia.transport-cassettes.au/hardware/MOB-UGV-4X4")
    # Main battery chassis hull
    c.chamf_box(-0.62, 0.22, -0.36, 0.62, 0.44, 0.36, M_HT540, "ugv_hull", 0.022, group="chassis")
    c.chamf_box(-0.56, 0.44, -0.48, 0.56, 0.52, 0.48, M_DIAMOND, "ugv_deck", 0.012, group="chassis")
    # Twin rubber tracks w/ drive sprocket, idler & bogie rollers
    for side in (-1, 1):
        tz = side * 0.46
        c.chamf_box(-0.72, 0.02, tz - 0.13, 0.72, 0.30, tz + 0.13, M_TYRE, f"track_{side}", 0.045, group="tracks")
        for rx in (-0.64, -0.32, 0.0, 0.32, 0.64):
            c.cyl_axis("z", rx, 0.16, tz - 0.14, tz + 0.14, 0.11, M_AMBER if abs(rx) > 0.5 else M_HT540, f"rol_{side}_{int(rx*100)}", 16, group="tracks")
    # Forward LiDAR dome + amber strobe + stereo cameras
    c.chamf_box(-0.68, 0.30, -0.22, -0.58, 0.46, 0.22, M_SLATE, "cam_bar", 0.012, group="sensors")
    c.cyl_axis("y", -0.62, 0.0, 0.46, 0.58, 0.065, M_GLASS, "lidar", 16, group="sensors")
    c.cyl_axis("y", 0.56, 0.36, 0.52, 0.64, 0.036, M_LED_GRN, "status_beacon", 12, group="sensors")
    return c


def main() -> None:
    t0 = time.time()
    jobs = []
    # 6 Trucks (generic poiesis!)
    cab_specs = [
        (build_cab_n45, "truck-cab-n45.10d", [GAME_DIR / "truck-cab-n45.10d"], PRINT_KITS / "cab-n45-multipart-1to24.3mf", "cab-chassis-n45-urban", "VEH-N45-URB 4.5-6.5t Narrow Urban Cab-Chassis", "Generic OEM-agnostic narrow urban day cab-chassis.", False),
        (build_cab_n80, "truck-cab-n80.10d", [GAME_DIR / "truck-cab-n80.10d"], PRINT_KITS / "ref-plt-01-n80-cab-multipart-1to24.3mf", "cab-chassis-n80-4x4-crew", "REF-PLT-01 Isuzu NQS 80-175 4x4 Crew Cab-Chassis", "Generic OEM-agnostic 8.0t 4x4 crew cab-chassis (WB 3,395 mm, rails @ 850 mm).", True),
        (build_cab_f140, "truck-cab-f140.10d", [GAME_DIR / "truck-cab-f140.10d"], PRINT_KITS / "cab-f140-multipart-1to24.3mf", "cab-chassis-f140-vocational", "VEH-F140-VOC 11-17t Medium Vocational Cab-Chassis", "Generic medium vocational hi-rail-ready cab-chassis.", False),
        (build_cab_f240, "truck-cab-f240.10d", [GAME_DIR / "truck-cab-f240.10d"], PRINT_KITS / "cab-f240-multipart-1to24.3mf", "cab-chassis-f240-heavy-6x4", "VEH-F240-ISO 17-26t Heavy 6x4 Cab-Chassis", "Generic heavy 6x4 tandem-drive cab-chassis for ISO-20ft racks.", False),
        (build_cab_fy320, "truck-cab-fy320.10d", [GAME_DIR / "truck-cab-fy320.10d"], PRINT_KITS / "cab-fy320-multipart-1to24.3mf", "cab-chassis-fy320-twin-steer", "VEH-FY320-8X4 26-32t Twin-Steer 8x4 Cab-Chassis", "Generic flagship twin-steer 8x4 cab-chassis.", False),
        (build_cab_ev800, "truck-cab-ev800.10d", [HOSTS_DIR / "truck-cab-ev800.10d"], PRINT_KITS / "cab-ev800-multipart-1to24.3mf", "cab-chassis-ev800-bev", "VEH-EV800-NXT 800 V BEV / H2 Fuel-Cell Cab-Chassis", "Generic aerodynamic 800 V BEV / H2 cab-chassis with HV battery packs.", True),
    ]
    for fn, out_name, dests, p3mf, slug, title, summ, keep_prev in cab_specs:
        jobs.append((fn(), out_name, dests, None, None, p3mf, (slug, title, summ), keep_prev))

    # 5 Scalable Racks
    rack_specs = [
        (lambda: build_rack("rack-n45-2x2", "RACK-N45 2x2 Narrow Urban Rack", "RACK-N45", 2, 1.94), "rack-n45-2x2.10d", [GAME_DIR / "rack-n45-2x2.10d"], PRINT_DIR / "RACK-N45-1to24.3mf"),
        (lambda: build_rack("rack-n80-3x2", "RACK-N80-S 3x2 Tactical 4x4 Rack", "RACK-N80-S", 3, 2.15), "rack-n80-3x2.10d", [GAME_DIR / "rack-n80-3x2.10d"], PRINT_DIR / "RACK-N80-S-1to24.3mf"),
        (lambda: build_rack("rack-f140-4x2", "RACK-F140-M 4x2 Vocational Rack", "RACK-F140-M", 4, 2.45, catwalks=True), "rack-f140-4x2.10d", [GAME_DIR / "rack-f140-4x2.10d"], PRINT_DIR / "RACK-F140-M-1to24.3mf"),
        (lambda: build_rack("rack-f240-6x2", "RACK-F240-L 6x2 Heavy ISO-20ft Rack", "RACK-F240-L", 6, 2.48, iso_castings=True), "rack-f240-6x2.10d", [GAME_DIR / "rack-f240-6x2.10d"], PRINT_DIR / "RACK-F240-L-1to24.3mf"),
        (lambda: build_rack("rack-fy320-8x2", "RACK-FY320-XL 8x2 Flagship Twin-Steer Rack", "RACK-FY320-XL", 8, 2.48, iso_castings=True, articulated_joint=True), "rack-fy320-8x2.10d", [GAME_DIR / "rack-fy320-8x2.10d"], PRINT_DIR / "RACK-FY320-XL-1to24.3mf"),
    ]
    for fn, out_name, dests, p3mf in rack_specs:
        jobs.append((fn(), out_name, dests, None, None, p3mf, None, False))

    # 4 Crowns / Gates
    for fn, out_name, p3mf in [
        (build_crown_solar, "crown-solar.10d", PRINT_RACKS / "ROF-SOL-01-1to24.3mf"),
        (build_crown_crane, "crown-crane.10d", PRINT_RACKS / "CRN-GNT-01-1to24.3mf"),
        (build_crown_spray, "crown-spray.10d", PRINT_RACKS / "ROF-SPR-01-1to24.3mf"),
        (build_gate_straddle, "gate-straddle.10d", PRINT_RACKS / "CYC-GAT-AFT-1to24.3mf"),
    ]:
        jobs.append((fn(), out_name, [GAME_DIR / out_name], None, None, p3mf, None, False))

    # 8 Generic Intermodal Hosts (poiesis!) + 2 Mobile Hosts
    host_specs = [
        (build_host_trawler, "host-trawler.10d", [HOSTS_DIR / "host-trawler.10d"], PRINT_KITS / "host-trawler-1to24.3mf", "commercial-fishing-trawler-workboat", "HST-MAR-TRW Commercial Fishing Trawler", "Generic commercial fishing trawler / coastal workboat.", True),
        (build_host_barge, "host-barge.10d", [HOSTS_DIR / "host-barge.10d"], PRINT_KITS / "host-barge-1to24.3mf", "coastal-roro-landing-barge", "HST-MAR-BRG Coastal Ro-Ro Landing Barge", "Generic coastal roll-on/roll-off landing barge with bow ramp.", False),
        (build_host_tractor_sled, "host-tractor-sled.10d", [HOSTS_DIR / "host-tractor-sled.10d"], PRINT_KITS / "host-tractor-sled-1to24.3mf", "narrow-row-orchard-tractor", "HST-AGR-SLD Narrow-Row Orchard Tractor", "Generic narrow-row orchard tractor with towed slave sled.", False),
        (build_host_abattoir_bay, "host-abattoir-bay.10d", [HOSTS_DIR / "host-abattoir-bay.10d"], PRINT_KITS / "host-abattoir-bay-1to24.3mf", "abattoir-cleanroom-dock-bay", "HST-CLN-ABT Abattoir Cleanroom Dock Bay", "Generic sanitary cleanroom dock bay with overhead meat rail.", False),
        (build_host_iso_liner, "host-iso-liner.10d", [HOSTS_DIR / "host-iso-liner.10d"], PRINT_KITS / "host-iso-liner-1to24.3mf", "iso-668-20ft-40ft-reefer-container", "HST-SEA-ISO ISO 668 20-ft High-Cube Reefer Liner", "Generic ISO 668 20-ft corrugated reefer liner container.", False),
        (build_host_air_uld, "host-air-uld.10d", [HOSTS_DIR / "host-air-uld.10d"], PRINT_KITS / "host-air-uld-1to24.3mf", "iata-pmc-air-cargo-pallet", "HST-AIR-ULD IATA PMC/P6P Air Cargo Pallet", "Generic IATA PMC/P6P air cargo pallet with NAS edge rails.", False),
        (build_host_helicopter, "host-helicopter.10d", [HOSTS_DIR / "host-helicopter.10d"], PRINT_KITS / "host-helicopter-1to24.3mf", "utility-cargo-helicopter-sling", "HST-AIR-HEL Utility Cargo Helicopter & Sling", "Generic utility cargo helicopter with articulated rotor and belly sling.", True),
        (build_host_rail_flatwagon, "host-rail-flatwagon.10d", [HOSTS_DIR / "host-rail-flatwagon.10d"], PRINT_KITS / "host-rail-flatwagon-1to24.3mf", "rail-skeletal-flatwagon-20ft", "HST-RAL-FLR Skeletal Rail Flatwagon (20-ft)", "Generic standard-gauge skeletal rail flatwagon with flanged bogies.", False),
        (build_host_dolly, "host-dolly.10d", [HOSTS_DIR / "host-dolly.10d"], PRINT_KITS / "host-dolly-1to24.3mf", None, None, None, False),
        (build_host_ugv_tracked, "host-ugv-tracked.10d", [HOSTS_DIR / "host-ugv-tracked.10d"], PRINT_KITS / "host-ugv-tracked-1to24.3mf", None, None, None, False),
    ]
    for fn, out_name, dests, p3mf, slug, title, summ, keep_prev in host_specs:
        jobs.append((fn(), out_name, dests, None, None, p3mf, (slug, title, summ) if slug else None, keep_prev))

    def _run_one(item):
        builder, out_name, dests, bp, th, p3mf, poiesis_meta, keep_prev = item
        info = run_synth(
            builder, out_name, dests,
            scratch_root=SCRATCH,
            bp_dest=bp, thumb_dest=th, print_3mf_dest=p3mf,
            emit_blueprint=False,
            render_preview=keep_prev,
            keep_raw_previews=keep_prev,
        )
        if poiesis_meta:
            write_poiesis_package(poiesis_meta[0], poiesis_meta[1], poiesis_meta[2], info)
        return info

    results = []
    errors = []
    print(f"Building {len(jobs)} competition-grade vehicles, racks, crowns & intermodal hosts...")
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(_run_one, j): j[0].slug for j in jobs}
        for fut in as_completed(futs):
            slug = futs[fut]
            try:
                res = fut.result()
                results.append(res)
                print(f"  [OK] {slug:38s} {res['metrics']['triangles']:6d} tris | {res['bytes_10d']//1024:4d} KiB | 3MF parts={len(res['print_parts'])} ({res['print_tris']} tris)")
            except Exception as e:
                errors.append((slug, str(e)))
                print(f"  [ERR] {slug}: {e}")

    print(f"\nDone in {time.time()-t0:.1f}s: {len(results)} OK, {len(errors)} ERR")
    summary_path = SCRATCH / "summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps({"results": results, "errors": errors}, indent=2), encoding="utf-8")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
