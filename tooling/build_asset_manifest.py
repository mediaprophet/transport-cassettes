#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build C:/github/transport-cassettes/assets/game/asset-manifest.json from
authoritative synth_verify_outputs metrics + SHA-256 digests so QualiaPortal
`set_mesh_instance_groups` partitions every `.10d` prototype with exact
first_index / index_count (= triangles * 3).

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME_DIR = ROOT / "assets" / "game"
OUT_JSON = GAME_DIR / "asset-manifest.json"
SYNTH_EXE = Path(r"C:\Users\Hp\AppData\Local\Programs\Webizen AI Synth\synth.exe")

# Exact ordered list of prototypes uploaded to QualiaPortal.load_assets_colored
PROTOTYPE_ORDER = [
    # 5 Dedicated Sculpted Cab-Chassis Platforms
    ("truck-cab-n45", "truck-cab-n45.10d", "cab", [1, 1, 1, 1]),
    ("truck-cab-n80", "truck-cab-n80.10d", "cab", [1, 1, 1, 1]),
    ("truck-cab-f140", "truck-cab-f140.10d", "cab", [1, 1, 1, 1]),
    ("truck-cab-f240", "truck-cab-f240.10d", "cab", [1, 1, 1, 1]),
    ("truck-cab-fy320", "truck-cab-fy320.10d", "cab", [1, 1, 1, 1]),
    # Scalable Racks (5)
    ("rack-n45-2x2", "rack-n45-2x2.10d", "rack", [1, 1, 1, 1]),
    ("rack-n80-3x2", "rack-n80-3x2.10d", "rack", [1, 1, 1, 1]),
    ("rack-f140-4x2", "rack-f140-4x2.10d", "rack", [1, 1, 1, 1]),
    ("rack-f240-6x2", "rack-f240-6x2.10d", "rack", [1, 1, 1, 1]),
    ("rack-fy320-8x2", "rack-fy320-8x2.10d", "rack", [1, 1, 1, 1]),
    # Layer-4 Attachments (4)
    ("crown-solar", "crown-solar.10d", "crown", [1, 1, 1, 1]),
    ("crown-crane", "crown-crane.10d", "crown", [1, 1, 1, 1]),
    ("crown-spray", "crown-spray.10d", "crown", [1, 1, 1, 1]),
    ("gate-straddle", "gate-straddle.10d", "crown", [1, 1, 1, 1]),
    # 12 Cassette Archetypes
    ("pod-reefer", "pod-reefer.10d", "pod", [1, 1, 1, 1]),
    ("pod-tank", "pod-tank.10d", "pod", [1, 1, 1, 1]),
    ("pod-fire-pump", "pod-fire-pump.10d", "pod", [1, 1, 1, 1]),
    ("pod-workshop", "pod-workshop.10d", "pod", [1, 1, 1, 1]),
    ("pod-clinical", "pod-clinical.10d", "pod", [1, 1, 1, 1]),
    ("pod-battery", "pod-battery.10d", "pod", [1, 1, 1, 1]),
    ("pod-comms-mast", "pod-comms-mast.10d", "pod", [1, 1, 1, 1]),
    ("pod-cds-recycling", "pod-cds-recycling.10d", "pod", [1, 1, 1, 1]),
    ("pod-vacuum-septic", "pod-vacuum-septic.10d", "pod", [1, 1, 1, 1]),
    ("pod-volatile-vault", "pod-volatile-vault.10d", "pod", [1, 1, 1, 1]),
    ("pod-intermodal-frame", "pod-intermodal-frame.10d", "pod", [1, 1, 1, 1]),
    ("pod-amr-ugv", "pod-amr-ugv.10d", "pod", [1, 1, 1, 1]),
    # 7 Environment Setpieces
    ("env-ground-pad", "env-ground-pad.10d", "env", [1, 1, 1, 1]),
    ("env-asr-rack", "env-asr-rack.10d", "env", [1, 1, 1, 1]),
    ("env-depot-gantry", "env-depot-gantry.10d", "env", [1, 1, 1, 1]),
    ("env-port-quay", "env-port-quay.10d", "env", [1, 1, 1, 1]),
    ("env-camp-pad", "env-camp-pad.10d", "env", [1, 1, 1, 1]),
    ("env-fire-pad", "env-fire-pad.10d", "env", [1, 1, 1, 1]),
    ("env-zone-beacon", "env-zone-beacon.10d", "env", [1, 1, 1, 1]),
    # 4 Reusable Poiesis Landmarks (pure .10d v2)
    ("lm-warehouse", "landmarks/melbourne-goods-shed-docklands.10d", "landmark", [1, 1, 1, 1]),
    ("lm-port", "landmarks/cairns-reef-fleet-terminal-wharf.10d", "landmark", [1, 1, 1, 1]),
    ("lm-campground", "landmarks/campground-talbingo-jounama.10d", "landmark", [1, 1, 1, 1]),
    ("lm-fireshed", "landmarks/cfs-rfs-rural-fire-shed.10d", "landmark", [1, 1, 1, 1]),
    # SPINE & SLICE: 6th Vehicle (EV800), 10 Intermodal Host Models & 3 Biome Scenes (pure .10d v2, no SKL2 0x110)
    ("truck-cab-ev800", "hosts/truck-cab-ev800.10d", "cab", [1, 1, 1, 1]),
    ("host-trawler", "hosts/host-trawler.10d", "host", [1, 1, 1, 1]),
    ("host-barge", "hosts/host-barge.10d", "host", [1, 1, 1, 1]),
    ("host-tractor-sled", "hosts/host-tractor-sled.10d", "host", [1, 1, 1, 1]),
    ("host-abattoir-bay", "hosts/host-abattoir-bay.10d", "host", [1, 1, 1, 1]),
    ("host-iso-liner", "hosts/host-iso-liner.10d", "host", [1, 1, 1, 1]),
    ("host-air-uld", "hosts/host-air-uld.10d", "host", [1, 1, 1, 1]),
    ("host-helicopter", "hosts/host-helicopter.10d", "host", [1, 1, 1, 1]),
    ("host-rail-flatwagon", "hosts/host-rail-flatwagon.10d", "host", [1, 1, 1, 1]),
    ("host-dolly", "hosts/host-dolly.10d", "host", [1, 1, 1, 1]),
    ("host-ugv-tracked", "hosts/host-ugv-tracked.10d", "host", [1, 1, 1, 1]),
    ("env-biome-alpine", "hosts/env-biome-alpine.10d", "biome", [1, 1, 1, 1]),
    ("env-biome-outback", "hosts/env-biome-outback.10d", "biome", [1, 1, 1, 1]),
    ("env-biome-archipelago", "hosts/env-biome-archipelago.10d", "biome", [1, 1, 1, 1]),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    proc = subprocess.run(
        [str(SYNTH_EXE), "verify-outputs", str(GAME_DIR)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    report = json.loads(proc.stdout)
    by_target = {
        c["target"].replace("\\", "/"): c["metrics"]
        for c in report["format_checks"]
        if c["format"] == "10d" and c["status"] == "pass"
    }

    prototypes = []
    first_index = 0
    for pid, rel, kind, rgba in PROTOTYPE_ORDER:
        full = GAME_DIR / rel
        if not full.is_file():
            raise FileNotFoundError(full)
        metrics = by_target[rel]
        tris = int(metrics["triangles"])
        idx_count = tris * 3
        prototypes.append({
            "id": pid,
            "path": f"assets/game/{rel}",
            "kind": kind,
            "rgba": rgba,
            "bytes": full.stat().st_size,
            "sha256": sha256_file(full),
            "vertices": int(metrics["vertices"]),
            "triangles": tris,
            "materials": int(metrics["materials"]),
            "firstIndex": first_index,
            "indexCount": idx_count,
        })
        first_index += idx_count

    manifest = {
        "schema": "transport-cassettes.asset-manifest/v1",
        "format": "pure-qualiadb-10d-v2",
        "glbCount": 0,
        "maxTextureDimension": 2048,
        "prototypeCount": len(prototypes),
        "totalTriangles": first_index // 3,
        "totalIndices": first_index,
        "totalBytes": sum(p["bytes"] for p in prototypes),
        "prototypes": prototypes,
    }
    OUT_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"Wrote {OUT_JSON}: {manifest['prototypeCount']} prototypes, "
        f"{manifest['totalTriangles']} tris, {manifest['totalBytes'] / 1024:.1f} KiB"
    )


if __name__ == "__main__":
    main()
