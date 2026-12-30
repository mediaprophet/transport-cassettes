#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate pure .10d v2 models (NO SKL2 0x110 section so Dec 4 qualia_bg.wasm
renders them cleanly!) for VEH-EV800-NXT, all 11 intermodal hosts, and 3 new
biome scenes (alpine, outback, archipelago) using Synth 0.0.41.35.

Outputs:
  recipes/game/hosts_batch_1.vibe (7 assemblies)
  recipes/game/hosts_batch_2.vibe (7 assemblies)
Then runs synth.exe produce + verify-outputs and copies .10d files to assets/game/hosts/.

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tooling"))
from generate_game_recipes import VibeAssemblyBuilder  # noqa: E402

SYNTH_EXE = Path(r"C:\Users\Hp\AppData\Local\Programs\Webizen AI Synth\synth.exe")
RECIPES_DIR = ROOT / "recipes" / "game"
HOSTS_DIR = ROOT / "assets" / "game" / "hosts"
SCRATCH_OUT = Path(r"C:\github\synth\production\tc-hosts")

# Palette (linear RGBA)
STEEL = (0.34, 0.38, 0.43, 1.0)
ALLOY = (0.72, 0.76, 0.80, 1.0)
NAVY = (0.11, 0.22, 0.38, 1.0)
TEAL = (0.09, 0.48, 0.56, 1.0)
WHITE = (0.91, 0.93, 0.95, 1.0)
GLASS = (0.14, 0.24, 0.34, 1.0)
AMBER = (0.92, 0.62, 0.12, 1.0)
RED = (0.76, 0.18, 0.16, 1.0)
GREEN = (0.18, 0.48, 0.24, 1.0)
ORANGE = (0.86, 0.40, 0.12, 1.0)
OCHRE = (0.68, 0.32, 0.18, 1.0)
SNOW = (0.88, 0.92, 0.96, 1.0)
SLATE = (0.28, 0.33, 0.38, 1.0)
SAND = (0.78, 0.68, 0.48, 1.0)
WATER = (0.12, 0.42, 0.58, 1.0)
ISO_BLUE = (0.14, 0.34, 0.58, 1.0)


def build_batch_1() -> str:
    b = VibeAssemblyBuilder("SPINE & SLICE Intermodal Hosts Batch 1 (7 assemblies, no SKL2 0x110)")

    # 1. truck-cab-ev800 (800V BEV / H2 Fuel-Cell aerodynamic vocational cab)
    b.begin_asset()
    b.box(-0.95, 0.42, -0.92, 1.05, 0.72, 0.92, STEEL, 0.55, 0.65, "ev_chassis")
    b.taper_box((-0.78, 0.95, 0.72, -0.90, 0.90), (-0.65, 0.72, 2.38, -0.84, 0.84), WHITE, 0.28, 0.22, "ev_cab")
    b.box(0.68, 1.38, -0.78, 0.92, 2.08, 0.78, GLASS, 0.12, 0.10, "ev_windscreen")
    b.box(0.88, 0.78, -0.86, 1.02, 1.24, 0.86, TEAL, 0.32, 0.40, "ev_grille")
    b.box(-0.72, 2.38, -0.72, 0.22, 2.60, 0.72, TEAL, 0.35, 0.30, "ev_aero_roof")
    b.box(-0.62, 0.48, -1.04, 0.62, 0.68, -0.92, NAVY, 0.40, 0.45, "ev_pack_l")
    b.box(-0.62, 0.48, 0.92, 0.62, 0.68, 1.04, NAVY, 0.40, 0.45, "ev_pack_r")
    b.wheel_z(0.10, 0.42, -1.02, -0.72, 0.42, part_key="ev_wheel_l")
    b.wheel_z(0.10, 0.42, 0.72, 1.02, 0.42, part_key="ev_wheel_r")
    b.seal_asset("truck-cab-ev800", "VEH-EV800-NXT 800V BEV / H2 Cab")

    # 2. host-trawler (HST-MAR-TRW commercial fishing trawler + INT-MAR-DCK deck)
    b.begin_asset()
    b.taper_box((-4.2, 3.6, 0.0, -1.8, 1.8), (-4.4, 4.6, 1.45, -2.0, 2.0), NAVY, 0.45, 0.25, "trw_hull")
    b.box(-4.0, 1.45, -1.85, 3.2, 1.68, 1.85, STEEL, 0.60, 0.50, "trw_deck")
    b.box(0.8, 1.68, -1.35, 2.9, 3.55, 1.35, WHITE, 0.35, 0.15, "trw_wheelhouse")
    b.box(2.75, 2.65, -1.15, 2.96, 3.25, 1.15, GLASS, 0.12, 0.10, "trw_bridge_glass")
    b.cyl_y(1.8, 0.0, 3.55, 6.2, 0.12, ALLOY, 0.35, 0.80, 10, "trw_mast")
    b.box(-3.2, 1.68, -1.15, -0.4, 1.92, 1.15, AMBER, 0.45, 0.55, "trw_cradles")
    b.seal_asset("host-trawler", "HST-MAR-TRW Trawler with INT-MAR-DCK")

    # 3. host-barge (HST-MAR-BRG coastal Ro-Ro landing craft barge)
    b.begin_asset()
    b.box(-5.5, 0.0, -2.6, 5.5, 1.10, 2.6, SLATE, 0.55, 0.45, "brg_hull")
    b.box(-5.2, 1.10, -2.4, 5.2, 1.28, 2.4, STEEL, 0.62, 0.55, "brg_deck")
    b.taper_box((5.2, 5.5, 0.95, -1.9, 1.9), (6.9, 7.1, 1.65, -1.9, 1.9), ORANGE, 0.50, 0.35, "brg_ramp")
    b.box(-5.2, 1.28, -2.3, -3.4, 4.10, -0.9, WHITE, 0.40, 0.15, "brg_bridge")
    b.box(-3.0, 1.28, -2.45, 4.4, 1.72, -2.25, AMBER, 0.45, 0.40, "brg_coaming_l")
    b.box(-3.0, 1.28, 2.25, 4.4, 1.72, 2.45, AMBER, 0.45, 0.40, "brg_coaming_r")
    b.seal_asset("host-barge", "HST-MAR-BRG Coastal Ro-Ro Supply Barge")

    # 4. host-tractor-sled (HST-AGR-SLD orchard tractor + 2-bay slave sled)
    b.begin_asset()
    b.box(-1.1, 0.52, -0.68, 1.1, 1.28, 0.68, GREEN, 0.42, 0.35, "agr_hood")
    b.box(-1.05, 1.28, -0.65, 0.15, 2.25, 0.65, GLASS, 0.20, 0.15, "agr_cab")
    b.wheel_z(-0.55, 0.58, -0.88, -0.62, 0.58, part_key="agr_rw_l")
    b.wheel_z(-0.55, 0.58, 0.62, 0.88, 0.58, part_key="agr_rw_r")
    b.wheel_z(0.85, 0.38, -0.82, -0.60, 0.38, part_key="agr_fw_l")
    b.wheel_z(0.85, 0.38, 0.60, 0.82, 0.38, part_key="agr_fw_r")
    b.box(-4.2, 0.36, -0.78, -1.5, 0.58, 0.78, STEEL, 0.50, 0.60, "agr_sled_frame")
    b.box(-4.1, 2.25, -0.86, -1.6, 2.38, 0.86, TEAL, 0.30, 0.45, "agr_solar_shade")
    b.wheel_z(-2.85, 0.34, -0.96, -0.72, 0.34, part_key="agr_sw_l")
    b.wheel_z(-2.85, 0.34, 0.72, 0.96, 0.34, part_key="agr_sw_r")
    b.seal_asset("host-tractor-sled", "HST-AGR-SLD Orchard Tractor + Slave Sled")

    # 5. host-abattoir-bay (HST-CLN-ABT clean-room rail switch stand)
    b.begin_asset()
    b.box(-2.8, 0.0, -2.0, 2.8, 0.22, 2.0, ALLOY, 0.35, 0.65, "abt_plinth")
    b.box(-2.6, 0.22, -1.8, 2.6, 3.30, -1.58, WHITE, 0.32, 0.12, "abt_hygiene_wall")
    b.box(-0.9, 0.22, -1.58, 0.9, 2.45, -1.42, TEAL, 0.30, 0.35, "abt_airlock")
    b.box(-2.4, 2.65, -0.10, 2.4, 2.80, 0.10, ALLOY, 0.22, 0.92, "abt_meat_rail")
    b.cyl_y(-2.1, 0.0, 0.22, 2.75, 0.08, STEEL, 0.30, 0.85, 10, "abt_post_l")
    b.cyl_y(2.1, 0.0, 0.22, 2.75, 0.08, STEEL, 0.30, 0.85, 10, "abt_post_r")
    b.seal_asset("host-abattoir-bay", "HST-CLN-ABT Abattoir Clean-Room Rail Switch")

    # 6. host-iso-liner (HST-SEA-ISO 20ft ISO marine reefer liner)
    b.begin_asset()
    b.box(-3.03, 0.0, -1.22, 3.03, 0.18, 1.22, STEEL, 0.50, 0.72, "iso_floor")
    b.box(-3.03, 0.18, -1.22, 3.03, 2.59, -1.10, ISO_BLUE, 0.42, 0.35, "iso_wall_l")
    b.box(-3.03, 2.47, -1.22, 3.03, 2.59, 1.22, ISO_BLUE, 0.42, 0.35, "iso_roof")
    b.box(-3.03, 0.18, -1.22, -2.75, 2.59, 1.22, ALLOY, 0.35, 0.65, "iso_reefer_unit")
    b.box(-3.03, 0.18, 1.10, 3.03, 0.34, 1.22, AMBER, 0.45, 0.40, "iso_rail_r")
    b.seal_asset("host-iso-liner", "HST-SEA-ISO 20ft Marine Reefer Liner")

    # 7. host-air-uld (HST-AIR-ULD IATA PMC 3x2 pallet)
    b.begin_asset()
    b.box(-1.59, 0.0, -1.22, 1.59, 0.14, 1.22, ALLOY, 0.30, 0.85, "uld_pmc_base")
    b.box(-1.55, 0.14, -1.18, 1.55, 0.24, -1.04, RED, 0.40, 0.35, "uld_track_l")
    b.box(-1.55, 0.14, 1.04, 1.55, 0.24, 1.18, RED, 0.40, 0.35, "uld_track_r")
    b.box(-1.45, 0.14, -0.95, -0.50, 1.15, -0.05, WHITE, 0.35, 0.20, "uld_box_1")
    b.box(-0.45, 0.14, 0.05, 0.50, 1.15, 0.95, TEAL, 0.35, 0.25, "uld_box_2")
    b.seal_asset("host-air-uld", "HST-AIR-ULD IATA PMC 9.0g Air Cargo Pallet")

    return b.text()


def build_batch_2() -> str:
    b = VibeAssemblyBuilder("SPINE & SLICE Intermodal Hosts & Biomes Batch 2 (7 assemblies, no SKL2 0x110)")

    # 8. host-helicopter (HST-AIR-HEL utility rotorcraft with sling bridle)
    b.begin_asset()
    b.taper_box((-1.6, 1.4, 1.65, -0.82, 0.82), (-1.2, 0.8, 2.75, -0.72, 0.72), ORANGE, 0.32, 0.25, "hel_fuselage")
    b.box(-5.2, 2.02, -0.22, -1.5, 2.38, 0.22, ORANGE, 0.35, 0.25, "hel_tailboom")
    b.box(0.8, 1.85, -0.74, 1.45, 2.55, 0.74, GLASS, 0.12, 0.10, "hel_canopy")
    b.box(-1.5, 0.90, -0.92, 1.3, 1.02, -0.82, STEEL, 0.45, 0.70, "hel_skid_l")
    b.box(-1.5, 0.90, 0.82, 1.3, 1.02, 0.92, STEEL, 0.45, 0.70, "hel_skid_r")
    b.box(-4.6, 3.05, -0.10, 4.6, 3.12, 0.10, SLATE, 0.38, 0.45, "hel_rotor_1")
    b.box(-0.10, 3.05, -4.6, 0.10, 3.12, 4.6, SLATE, 0.38, 0.45, "hel_rotor_2")
    b.cyl_y(0.0, 0.0, 0.10, 1.65, 0.03, AMBER, 0.40, 0.85, 8, "hel_sling_cable")
    b.seal_asset("host-helicopter", "HST-AIR-HEL External Sling Rotorcraft")

    # 9. host-rail-flatwagon (HST-RAL-FLR 4.0g skeletal rail flatwagon)
    b.begin_asset()
    b.box(-6.4, 0.92, -1.25, 6.4, 1.18, 1.25, SLATE, 0.55, 0.65, "ral_deck")
    b.box(-6.6, 0.72, -0.55, 6.6, 0.92, 0.55, STEEL, 0.60, 0.72, "ral_spine")
    b.box(-6.8, 0.82, -0.35, -6.4, 1.14, 0.35, RED, 0.45, 0.60, "ral_coupler_l")
    b.box(6.4, 0.82, -0.35, 6.8, 1.14, 0.35, RED, 0.45, 0.60, "ral_coupler_r")
    for bx in (-4.4, 4.4):
        b.box(bx - 1.1, 0.38, -1.05, bx + 1.1, 0.82, 1.05, STEEL, 0.58, 0.75, f"ral_bogie_{int(bx+10)}")
        b.wheel_z(bx - 0.65, 0.42, -0.84, -0.68, 0.42, part_key=f"ral_w1_{int(bx+10)}")
        b.wheel_z(bx + 0.65, 0.42, 0.68, 0.84, 0.42, part_key=f"ral_w2_{int(bx+10)}")
    b.seal_asset("host-rail-flatwagon", "HST-RAL-FLR 4.0g Rail Flatwagon")

    # 10. host-dolly (HST-MOB-DLY passive wheeled mobility plinth)
    b.begin_asset()
    b.box(-0.48, 0.14, -0.34, 0.48, 0.24, 0.34, AMBER, 0.45, 0.55, "dly_frame")
    b.wheel_z(-0.36, 0.08, -0.32, -0.24, 0.08, part_key="dly_w1")
    b.wheel_z(0.36, 0.08, -0.32, -0.24, 0.08, part_key="dly_w2")
    b.wheel_z(-0.36, 0.08, 0.24, 0.32, 0.08, part_key="dly_w3")
    b.wheel_z(0.36, 0.08, 0.24, 0.32, 0.08, part_key="dly_w4")
    b.box(-0.48, 0.24, -0.34, -0.44, 1.02, 0.34, STEEL, 0.42, 0.72, "dly_handle")
    b.seal_asset("host-dolly", "HST-MOB-DLY Passive Mobility Dolly")

    # 11. host-ugv-tracked (HST-MOB-DRN tracked outdoor autonomous UGV)
    b.begin_asset()
    b.box(-0.92, 0.26, -0.62, 0.92, 0.58, 0.62, SLATE, 0.48, 0.55, "ugv_chassis")
    b.box(-0.98, 0.0, -0.82, 0.98, 0.42, -0.56, (0.09, 0.09, 0.10, 1.0), 0.88, 0.05, "ugv_track_l")
    b.box(-0.98, 0.0, 0.56, 0.98, 0.42, 0.82, (0.09, 0.09, 0.10, 1.0), 0.88, 0.05, "ugv_track_r")
    b.cyl_y(0.75, 0.0, 0.58, 0.88, 0.12, TEAL, 0.30, 0.45, 10, "ugv_lidar")
    b.box(-0.52, 0.58, -0.48, 0.52, 0.68, 0.48, AMBER, 0.40, 0.60, "ugv_platen")
    b.seal_asset("host-ugv-tracked", "HST-MOB-DRN Tracked Outdoor UGV")

    # 12. env-biome-alpine (Victorian Alpine snow ridge + granite rocks)
    b.begin_asset()
    b.box(-6.0, -0.2, -6.0, 6.0, 0.05, 6.0, SLATE, 0.85, 0.05, "alp_granite_base")
    b.taper_box((-5.8, -1.8, 0.05, -5.8, -1.5), (-4.6, -2.5, 3.6, -4.8, -2.4), SNOW, 0.72, 0.02, "alp_peak_1")
    b.taper_box((1.5, 5.8, 0.05, -5.6, -1.2), (2.6, 4.9, 4.1, -4.5, -2.1), SNOW, 0.72, 0.02, "alp_peak_2")
    b.box(-2.2, 0.05, 2.2, 2.2, 0.12, 4.8, WATER, 0.15, 0.08, "alp_ford")
    b.seal_asset("env-biome-alpine", "Biome: Victorian Alpine High Country")

    # 13. env-biome-outback (Red-Centre ochre mesa + dust corridor)
    b.begin_asset()
    b.box(-6.5, -0.2, -6.5, 6.5, 0.05, 6.5, OCHRE, 0.92, 0.02, "out_floor")
    b.taper_box((-5.8, -1.2, 0.05, -6.0, -2.2), (-5.0, -1.9, 2.8, -5.2, -2.9), RED, 0.88, 0.02, "out_mesa_1")
    b.taper_box((1.4, 6.0, 0.05, -5.8, -1.8), (2.2, 5.2, 2.3, -5.0, -2.6), OCHRE, 0.88, 0.02, "out_mesa_2")
    b.box(-1.5, 0.05, 1.8, 1.5, 0.16, 3.8, SAND, 0.86, 0.02, "out_corrugation")
    b.seal_asset("env-biome-outback", "Biome: Outback Red-Centre Mining Corridor")

    # 14. env-biome-archipelago (Coral causeway + palm headlands)
    b.begin_asset()
    b.box(-6.5, -0.2, -6.5, 6.5, 0.05, 6.5, WATER, 0.16, 0.08, "arc_ocean")
    b.box(-5.2, 0.05, -1.4, 5.2, 0.28, 1.4, SAND, 0.88, 0.02, "arc_causeway")
    b.taper_box((-5.8, -2.2, 0.05, -5.8, -2.0), (-5.0, -2.9, 2.1, -5.0, -2.8), GREEN, 0.78, 0.02, "arc_island_1")
    b.taper_box((2.0, 5.8, 0.05, -5.4, -2.0), (2.8, 5.1, 1.8, -4.6, -2.6), GREEN, 0.78, 0.02, "arc_island_2")
    b.seal_asset("env-biome-archipelago", "Biome: Indo-Pacific Archipelago")

    return b.text()


def run_batch(name: str, text: str) -> None:
    vibe_path = RECIPES_DIR / f"{name}.vibe"
    vibe_path.write_text(text, encoding="utf-8")
    out_dir = SCRATCH_OUT / name
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    export_dir = out_dir / "export"
    hmc_path = out_dir / f"{name}.hmc"
    cmd = [
        str(SYNTH_EXE),
        "produce",
        "--quality-profile", "production16",
        "--source", str(vibe_path),
        "--out", str(hmc_path),
        "--export-dir", str(export_dir),
    ]
    print(f"[Synth] Running {name} ...")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        print(proc.stdout[-2000:])
        print(proc.stderr[-2000:])
        raise RuntimeError(f"Synth failed for {name} (rc={proc.returncode})")

    # Verify outputs
    vproc = subprocess.run(
        [str(SYNTH_EXE), "verify-outputs", str(export_dir)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    report = json.loads(vproc.stdout)
    fails = [c for c in report.get("format_checks", []) if c.get("status") != "pass"]
    if fails:
        raise RuntimeError(f"verify-outputs failed on {name}: {fails}")

    HOSTS_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    for f in export_dir.rglob("*.10d"):
        shutil.copy2(f, HOSTS_DIR / f.name)
        copied += 1
    print(f"[Synth] {name}: OK ({copied} .10d v2 files copied to {HOSTS_DIR})")


def main() -> None:
    run_batch("hosts_batch_1", build_batch_1())
    run_batch("hosts_batch_2", build_batch_2())
    print("Done generating all 14 pure .10d v2 host/biome assets.")


if __name__ == "__main__":
    main()
