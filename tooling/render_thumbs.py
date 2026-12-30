#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render compact 360x270 native RTX 5070 Vulkan preview thumbnails for all 218 SKUs
(from sealed .10d v2 assets via Synth 0.0.41.35 `preview`) + Pillow compression.

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SPECS_PATH = ROOT / "specs" / "catalog-218-specs.json"
IN_10D = ROOT / "assets" / "catalogue" / "10d"
OUT_THUMBS = ROOT / "assets" / "catalogue" / "thumbs"
SYNTH_EXE = Path(r"C:\Users\Hp\AppData\Local\Programs\Webizen AI Synth\synth.exe")
RUN_ROOT = Path(r"C:\synth-output\tc218-thumbs")


def render_one(sku: str, resume: bool) -> tuple[str, int, bool]:
    dest = OUT_THUMBS / f"{sku}.png"
    if resume and dest.exists() and dest.stat().st_size > 1000:
        return sku, dest.stat().st_size, True
    src = IN_10D / f"{sku}.10d"
    if not src.exists():
        return sku, 0, False
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out_dir = RUN_ROOT / f"{sku}-{stamp}"
    proc = subprocess.run(
        [str(SYNTH_EXE), "preview", "--asset", str(src), "--out", str(out_dir)],
        capture_output=True, text=True,
    )
    png = out_dir / "three-quarter-view-assumed.png"
    if proc.returncode != 0 or not png.exists():
        return sku, 0, False
    with Image.open(png) as im:
        im = im.convert("RGB")
        im.thumbnail((360, 270), Image.Resampling.LANCZOS)
        im.save(dest, format="PNG", optimize=True)
    return sku, dest.stat().st_size, True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--heroes-only", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    spec = json.loads(SPECS_PATH.read_text(encoding="utf-8"))
    items = spec["cartridges"]
    if args.heroes_only:
        items = [x for x in items if x["hero"]]
    if args.limit > 0:
        items = items[:args.limit]

    OUT_THUMBS.mkdir(parents=True, exist_ok=True)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)

    ok_n = 0
    total_b = 0
    fails = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(render_one, x["sku"], args.resume) for x in items]
        for i, fut in enumerate(as_completed(futs), 1):
            sku, sz, ok = fut.result()
            if ok:
                ok_n += 1
                total_b += sz
            else:
                fails.append(sku)
            if i % 25 == 0 or i == len(items):
                print(f"  THUMBS {i}/{len(items)}: ok={ok_n}, total={total_b/1048576:.2f} MiB", flush=True)
    if fails:
        print(f"Failed ({len(fails)}): {fails[:10]}", file=sys.stderr)


if __name__ == "__main__":
    main()
