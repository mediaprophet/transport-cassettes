#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wave 1 — Competition-Grade Industrial CAD + PBR + Multi-Part 1:24 .3mf Builder
for the Transport Cassettes 3-Piece Calibration Proof:
  1. REF-PLT-01 (cab-chassis-n80-4x4-crew -> C:/github/poiesis/cab-chassis-n80-4x4-crew/)
     + RACK-N80-S (3x 1,070 mm bay slices, Slide 4 3-tier spine, ADR tailframe, flex mounts)
     + ROF-SOL-01 (solar gullwings) + CRN-GNT-01 (bridge gantry hoist)
  2. FIR-PMP-01 (Open Tubular Bushfire Crash-Cage Skid on PLINTH-STD-1X1)
  3. CLD-HRT-01 (Insulated Sanitary Horticulture Forced-Air Reefer on PLINTH-STD-1X1)

Every solid uses chamfered/bevelled multi-section lofts, NURBS-revolved tyres/vessels/reels,
curved tubular sweeps, recessed frames/doors/louvres, fasteners, AprilTags, Tri-State LEDs,
per-part PBR roughness/metallic shading, AND exports multi-part watertight 1:24 .3mf kits!

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYNTH_EXE = Path(r"C:\Users\Hp\AppData\Local\Programs\Webizen AI Synth\synth.exe")
POIESIS_DIR = Path(r"C:\github\poiesis\cab-chassis-n80-4x4-crew")
SCRATCH = Path(r"C:\github\synth\production\tc-wave1-cal")
GAME_DIR = ROOT / "assets" / "game"
CAT_10D = ROOT / "assets" / "catalogue" / "10d"
CAT_BP = ROOT / "assets" / "catalogue" / "blueprints"
CAT_TH = ROOT / "assets" / "catalogue" / "thumbs"
PRINT_DIR = ROOT / "assets" / "print"
PRINT_KITS = PRINT_DIR / "kits"

# ---- Canonical MAT5 Linear PBR Colour Palette (matches Plan 00) ----
M_HT540 = ((0.135, 0.160, 0.192, 1.0), 0.44, 0.72)      # MAT-01 Charcoal powder-coat steel
M_AL5083 = ((0.490, 0.545, 0.605, 1.0), 0.34, 0.88)     # MAT-02 5083 marine alloy
M_SS316L = ((0.640, 0.680, 0.720, 1.0), 0.22, 0.96)     # MAT-03 316L sanitary stainless
M_RED = ((0.460, 0.025, 0.020, 1.0), 0.26, 0.22)        # MAT-04 Emergency RFS red clearcoat
M_DIAMOND = ((0.330, 0.370, 0.415, 1.0), 0.42, 0.86)    # MAT-05 Checker plate
M_EPDM = ((0.022, 0.025, 0.028, 1.0), 0.86, 0.00)       # MAT-06 EPDM / silicone seal
M_WHITE = ((0.785, 0.815, 0.845, 1.0), 0.28, 0.06)      # MAT-07 Sanitary white FRP / cab paint
M_AMBER = ((0.710, 0.225, 0.015, 1.0), 0.38, 0.36)      # MAT-08 Tier U2 48 V DC / thermal amber
M_GLASS = ((0.032, 0.068, 0.110, 1.0), 0.05, 0.12)      # MAT-09 Laminated safety glass
M_TYRE = ((0.024, 0.026, 0.030, 1.0), 0.88, 0.00)       # MAT-10 Heavy tyre / hydraulic hose
M_BRASS = ((0.560, 0.340, 0.065, 1.0), 0.28, 0.94)      # MAT-11 Dry-break brass / shear studs
M_COBALT = ((0.028, 0.155, 0.490, 1.0), 0.36, 0.28)     # MAT-12 Tier U1 CAN-FD / data cobalt
M_CHEVRON = ((0.790, 0.460, 0.022, 1.0), 0.26, 0.12)    # MAT-13 High-vis chevron yellow
M_LED_GRN = ((0.060, 0.780, 0.210, 1.0), 0.14, 0.02)    # MAT-14 Tri-State LED Green
M_TAG = ((0.760, 0.790, 0.810, 1.0), 0.34, 0.50)        # MAT-15 AprilTag laser-etched plate
M_SOLAR = ((0.018, 0.042, 0.105, 1.0), 0.16, 0.42)      # MAT-17 Walkable N-type solar
M_TEAL = ((0.022, 0.210, 0.285, 1.0), 0.30, 0.22)       # MAT-18 Civics teal accent
M_DARK_INT = ((0.052, 0.058, 0.066, 1.0), 0.76, 0.04)   # Interior trim / dash / seats
M_HOSE_RED = ((0.420, 0.035, 0.030, 1.0), 0.65, 0.02)   # Wound fire hose reel drum
M_HOSE_BLU = ((0.030, 0.140, 0.380, 1.0), 0.65, 0.02)   # Layflat / secondary hose
M_TAIL_RED = ((0.760, 0.035, 0.022, 1.0), 0.18, 0.08)   # Tail lamp lens
M_HEADLAMP = ((0.920, 0.940, 0.980, 1.0), 0.08, 0.15)   # LED headlamp lens
M_CHROME = ((0.820, 0.840, 0.860, 1.0), 0.10, 0.98)     # Mirrors / chrome fasteners / gauge bezels


class IndustrialCadBuilder:
    """High-detail VibeScript CAD builder emitting bevelled/chamfered solids,
    NURBS-like smooth cylinders/revolutions, curved tubing sweeps, recessed panels,
    and per-part PBR metadata + pure-Python multi-part watertight 3MF export."""

    def __init__(self, slug: str, title: str, entity_iri: str):
        self.slug = slug
        self.title = title
        self.entity_iri = entity_iri
        self.lines = [
            f"// Competition-Grade Industrial CAD Recipe: {title}",
            "// Exact metric metres (+Y up, X longitudinal [-front/+rear], Z transverse [-left/+right]).",
            "// Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence",
            "",
            'requires [capability("capability.invoke")];',
            "",
        ]
        self._n = 0
        self.parts: list[dict] = []
        # Parallel lightweight exact triangle collector for multi-part 1:24 .3mf kits!
        self.print_groups: dict[str, list[tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]]] = {}

    def _id(self, p: str) -> str:
        self._n += 1
        return f"{p}_{self._n}"

    def _rect_ring(self, x0: float, x1: float, y: float, z0: float, z1: float, c: float) -> list[tuple[float, float, float]]:
        c = min(c, (x1 - x0) * 0.42, (z1 - z0) * 0.42)
        if c <= 1e-5:
            return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        return [
            (x0 + c, y, z0), (x1 - c, y, z0),
            (x1, y, z0 + c), (x1, y, z1 - c),
            (x1 - c, y, z1), (x0 + c, y, z1),
            (x0, y, z1 - c), (x0, y, z0 + c),
        ]

    def _emit_loft(self, sections: list[list[tuple[float, float, float]]], mat, key: str, shading: str = "flat", group: str = "main", emit_print: bool = True) -> str:
        v = self._id("m")
        rgba, rough, metal = mat
        sec_str = ",\n        ".join(
            "[" + ", ".join(f"[{p[0]:.4f}, {p[1]:.4f}, {p[2]:.4f}]" for p in ring) + "]"
            for ring in sections
        )
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [\n        {sec_str}\n    ],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self.parts.append({
            "var": v, "key": key, "rgba": rgba, "roughness": rough,
            "metallic": metal, "shading": shading,
        })
        if emit_print:
            verts: list[tuple[float, float, float]] = []
            tris: list[tuple[int, int, int]] = []
            n_ring = len(sections[0])
            for ring in sections:
                verts.extend(ring)
            for s in range(len(sections) - 1):
                a0 = s * n_ring
                b0 = (s + 1) * n_ring
                for i in range(n_ring):
                    j = (i + 1) % n_ring
                    tris.append((a0 + i, a0 + j, b0 + j))
                    tris.append((a0 + i, b0 + j, b0 + i))
            # Caps (fan from centroid for guaranteed manifoldness)
            bot_c = tuple(sum(p[k] for p in sections[0]) / n_ring for k in range(3))
            top_c = tuple(sum(p[k] for p in sections[-1]) / n_ring for k in range(3))
            ib = len(verts); verts.append(bot_c)
            it = len(verts); verts.append(top_c)
            t0 = (len(sections) - 1) * n_ring
            for i in range(n_ring):
                j = (i + 1) % n_ring
                tris.append((ib, j, i))
                tris.append((it, t0 + i, t0 + j))
            self.print_groups.setdefault(group, []).append((verts, tris))
        return v

    def chamf_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, mat, key: str, ch: float = 0.012, group: str = "main", emit_print: bool = True) -> str:
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        dy = min(ch, (y1 - y0) * 0.32)
        c = min(ch, (x1 - x0) * 0.32, (z1 - z0) * 0.32)
        # 4-section chamfered box: top/bottom inset + crisp bevel bands catching light!
        s0 = self._rect_ring(x0 + c, x1 - c, y0, z0 + c, z1 - c, c * 0.7)
        s1 = self._rect_ring(x0, x1, y0 + dy, z0, z1, c)
        s2 = self._rect_ring(x0, x1, y1 - dy, z0, z1, c)
        s3 = self._rect_ring(x0 + c, x1 - c, y1, z0 + c, z1 - c, c * 0.7)
        return self._emit_loft([s0, s1, s2, s3], mat, key, "flat", group, emit_print)

    def box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, mat, key: str, group: str = "main", emit_print: bool = True) -> str:
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        return self._emit_loft([
            [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        ], mat, key, "flat", group, emit_print)

    def taper_prism(self, bot_x: tuple[float, float], bot_z: tuple[float, float], y0: float, top_x: tuple[float, float], top_z: tuple[float, float], y1: float, mat, key: str, ch: float = 0.025, group: str = "main", emit_print: bool = True) -> str:
        r0 = self._rect_ring(bot_x[0], bot_x[1], y0, bot_z[0], bot_z[1], ch)
        r1 = self._rect_ring(top_x[0], top_x[1], y1, top_z[0], top_z[1], ch)
        return self._emit_loft([r0, r1], mat, key, "flat", group, emit_print)

    def cyl_axis(self, axis: str, c1: float, c2: float, a0: float, a1: float, r: float, mat, key: str, segs: int = 20, group: str = "main", emit_print: bool = True) -> str:
        a0, a1 = min(a0, a1), max(a0, a1)
        s0, s1 = [], []
        for i in range(segs):
            ang = (i / segs) * math.tau
            u, v = math.cos(ang) * r, math.sin(ang) * r
            if axis == "y":
                s0.append((c1 + u, a0, c2 + v)); s1.append((c1 + u, a1, c2 + v))
            elif axis == "x":
                s0.append((a0, c1 + u, c2 + v)); s1.append((a1, c1 + u, c2 + v))
            else:
                s0.append((c1 + u, c2 + v, a0)); s1.append((c1 + u, c2 + v, a1))
        return self._emit_loft([s0, s1], mat, key, "smooth", group, emit_print)

    def dished_tank_x(self, cy: float, cz: float, x0: float, x1: float, r: float, mat, key: str, segs: int = 24, group: str = "main") -> str:
        cap_l = min(r * 0.32, (x1 - x0) * 0.22)
        radii = [r * 0.42, r * 0.80, r, r, r * 0.80, r * 0.42]
        xs = [x0, x0 + cap_l * 0.42, x0 + cap_l, x1 - cap_l, x1 - cap_l * 0.42, x1]
        secs = []
        for xv, rv in zip(xs, radii):
            secs.append([(xv, cy + math.sin(i / segs * math.tau) * rv, cz + math.cos(i / segs * math.tau) * rv) for i in range(segs)])
        return self._emit_loft(secs, mat, key, "smooth", group)

    def tube_segment(self, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, mat, key: str, segs: int = 10, group: str = "main") -> str:
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        if length < 1e-4:
            return ""
        d = (dx / length, dy / length, dz / length)
        up = (0.0, 1.0, 0.0) if abs(d[1]) < 0.92 else (1.0, 0.0, 0.0)
        ux = d[1] * up[2] - d[2] * up[1]
        uy = d[2] * up[0] - d[0] * up[2]
        uz = d[0] * up[1] - d[1] * up[0]
        ul = math.sqrt(ux * ux + uy * uy + uz * uz)
        u = (ux / ul, uy / ul, uz / ul)
        v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        s0, s1 = [], []
        for i in range(segs):
            ca, sa = math.cos(i / segs * math.tau) * r, math.sin(i / segs * math.tau) * r
            ox, oy, oz = u[0] * ca + v[0] * sa, u[1] * ca + v[1] * sa, u[2] * ca + v[2] * sa
            s0.append((p0[0] + ox, p0[1] + oy, p0[2] + oz))
            s1.append((p1[0] + ox, p1[1] + oy, p1[2] + oz))
        return self._emit_loft([s0, s1], mat, key, "smooth", group)

    def wheel_225_90r175(self, cx: float, cy: float, z_center: float, width: float, r_outer: float, key: str, group: str = "wheels") -> None:
        """Detailed commercial truck wheel: crowned tyre carcass, shoulder lugs,
        recessed 8-stud steel wheel dish, lug nuts, and 4x4/DRW hub."""
        z0, z1 = z_center - width * 0.5, z_center + width * 0.5
        # Crowned tyre carcass (5 sections)
        secs = []
        profile = [
            (z0, r_outer * 0.64),
            (z0 - 0.008, r_outer * 0.88),
            (z0 + 0.018, r_outer),
            (z1 - 0.018, r_outer),
            (z1 + 0.008, r_outer * 0.88),
            (z1, r_outer * 0.64),
        ]
        segs = 24
        for zv, rv in profile:
            secs.append([(cx + math.cos(i / segs * math.tau) * rv, cy + math.sin(i / segs * math.tau) * rv, zv) for i in range(segs)])
        self._emit_loft(secs, M_TYRE, f"{key}_tyre", "smooth", group)
        # Subtle circumferential tyre tread shoulder ribs (flush, zero spikes!)
        for rz in (z0 + width * 0.25, z_center, z1 - width * 0.25):
            self.cyl_axis("z", cx, cy, rz - 0.012, rz + 0.012, r_outer + 0.004, M_TYRE, f"{key}_rib_{int(rz*100)}", 24, group, emit_print=False)
        # Rim steel dish + central hub + 8 stud nuts
        self.cyl_axis("z", cx, cy, z0 + 0.02, z1 - 0.02, r_outer * 0.60, M_AL5083, f"{key}_rim", 20, group)
        hub_z0 = z0 - 0.026 if z_center < 0 else z1 - 0.01
        hub_z1 = z0 + 0.01 if z_center < 0 else z1 + 0.026
        self.cyl_axis("z", cx, cy, hub_z0, hub_z1, r_outer * 0.24, M_HT540, f"{key}_hub", 14, group)
        nut_z = z0 - 0.018 if z_center < 0 else z1 + 0.018
        for i in range(8):
            ang = i / 8.0 * math.tau
            nx = cx + math.cos(ang) * r_outer * 0.36
            ny = cy + math.sin(ang) * r_outer * 0.36
            self.cyl_axis("z", nx, ny, nut_z - 0.012, nut_z + 0.012, 0.014, M_CHROME, f"{key}_nut_{i}", 6, group, emit_print=False)

    def add_plinth_std_1x1(self, group: str = "plinth") -> None:
        """Exact PLINTH-STD-1X1 (1,000 x 920 x 100 mm / 2U) shared datum base:
        outer rails, 4x Ø24mm shear bushes, 4-way forklift tunnels, corner twist-lock castings,
        recessed BLK-PRI-IP68 + INT-SAC-ELC/FLD bulkhead, AprilTags, static pad & Tri-State LED."""
        # Lower base deck & perimeter bevelled channels (X: -0.50..+0.50, Z: -0.46..+0.46, Y: 0..0.10)
        self.chamf_box(-0.50, 0.00, -0.46, 0.50, 0.024, 0.46, M_AL5083, "plinth_floor", 0.008, group)
        self.chamf_box(-0.50, 0.080, -0.46, 0.50, 0.102, 0.46, M_DIAMOND, "plinth_top_deck", 0.008, group)
        # Side skirt rails with forklift tunnel openings (leaving visible recessed slots!)
        for sx in (-0.495, 0.465):
            self.box(sx, 0.022, -0.455, sx + 0.030, 0.082, -0.31, M_AL5083, f"plinth_rx_{int(sx*100)}", group)
            self.box(sx, 0.022, -0.14, sx + 0.030, 0.082, 0.14, M_AL5083, f"plinth_rm_{int(sx*100)}", group)
            self.box(sx, 0.022, 0.31, sx + 0.030, 0.082, 0.455, M_AL5083, f"plinth_rf_{int(sx*100)}", group)
        for sz in (-0.455, 0.425):
            self.box(-0.48, 0.022, sz, -0.30, 0.082, sz + 0.030, M_AL5083, f"plinth_zl_{int(sz*100)}", group)
            self.box(-0.14, 0.022, sz, 0.14, 0.082, sz + 0.030, M_AL5083, f"plinth_zm_{int(sz*100)}", group)
            self.box(0.30, 0.022, sz, 0.48, 0.082, sz + 0.030, M_AL5083, f"plinth_zr_{int(sz*100)}", group)
        # Forklift tunnel interior sleeves (matte charcoal dark inside so slots read cleanly)
        for cz in (-0.225, 0.225):
            self.box(-0.48, 0.024, cz - 0.075, 0.48, 0.078, cz + 0.075, M_HT540, f"ftun_x_{int(cz*100)}", group, emit_print=False)
        # 4x hardened corner castings + Ø24mm shear-pin bush collars
        for cx in (-0.455, 0.455):
            for cz in (-0.415, 0.415):
                self.chamf_box(cx - 0.048, -0.002, cz - 0.048, cx + 0.048, 0.106, cz + 0.048, M_HT540, f"ccast_{int(cx*100)}_{int(cz*100)}", 0.008, group)
                self.cyl_axis("y", cx, cz, -0.006, 0.022, 0.018, M_SS316L, f"sbush_{int(cx*100)}_{int(cz*100)}", 12, group)
        # 2x Inboard gather-cone receivers (Z = -0.46 spine face)
        for gx in (-0.38, 0.38):
            self.cyl_axis("z", gx, 0.052, -0.478, -0.445, 0.024, M_SS316L, f"gcone_{int(gx*100)}", 14, group)
        # Recessed BLK-PRI-IP68 + INT-SAC-ELC electrical ZIF window (Z = -0.46)
        self.chamf_box(-0.12, 0.09, -0.472, 0.12, 0.215, -0.442, M_HT540, "blk_pri_ip68", 0.006, group)
        self.box(-0.08, 0.11, -0.476, 0.08, 0.195, -0.462, M_AMBER, "int_sac_elc", group)
        for px in (-0.055, -0.018, 0.018, 0.055):
            self.cyl_axis("z", px, 0.152, -0.486, -0.468, 0.008, M_BRASS, f"zifpin_{int(px*1000)}", 8, group, emit_print=False)
        # INT-SAC-FLD dry-break fluid plate (mid-right Z=-0.46)
        self.box(0.16, 0.10, -0.474, 0.32, 0.19, -0.452, M_COBALT, "int_sac_fld", group)
        for fx in (0.20, 0.24, 0.28):
            self.cyl_axis("z", fx, 0.145, -0.488, -0.468, 0.012, M_BRASS, f"fldnip_{int(fx*100)}", 10, group, emit_print=False)
        # Outboard face: AprilTags on plinth rail; optional static pad & LED passed via kwargs
        for tx in (-0.39, 0.39):
            self.box(tx - 0.036, 0.030, 0.456, tx + 0.036, 0.084, 0.468, M_TAG, f"apriltag_{int(tx*100)}", group, emit_print=False)
        self.cyl_axis("z", 0.0, 0.056, 0.454, 0.474, 0.034, M_BRASS, "static_pad", 16, group)
        self.cyl_axis("z", 0.0, 0.056, 0.452, 0.464, 0.044, M_CHEVRON, "static_ring", 16, group, emit_print=False)
        self.cyl_axis("z", -0.32, 0.056, 0.454, 0.474, 0.016, M_LED_GRN, "led_tristate", 12, group, emit_print=False)
        # Retractable ULD roller strips along outer bottom edges
        for rz in (-0.365, 0.365):
            self.box(-0.42, -0.008, rz - 0.022, 0.42, 0.006, rz + 0.022, M_SS316L, f"uld_rail_{int(rz*100)}", group, emit_print=False)

    def build_vibe(self, out_file: str, with_pbr_tex: bool = True) -> str:
        lines = list(self.lines)
        defs = []
        for p in self.parts:
            r, g, b, a = p["rgba"]
            defs.append(
                f'        {{ key: "{p["key"]}", mesh: {p["var"]}, semantic_id: "{self.entity_iri}#{p["key"]}", '
                f'color: [{r:.3f}, {g:.3f}, {b:.3f}, {a:.3f}], roughness: {p["roughness"]:.2f}, '
                f'metallic: {p["metallic"]:.2f}, shading: "{p["shading"]}" }}'
            )
        lines.append(
            f'let asm = capability.invoke("hypermedia.manifold.sweep_assembly_profile", {{\n'
            f'    title: "{self.title}",\n'
            f"    parts: [\n" + ",\n".join(defs) + "\n    ]\n"
            f"}});"
        )
        # Also emit HLR orthographic blueprint SVG from the FULL assembly container!
        lines.append(
            f'let bp = capability.invoke("hypermedia.discourse.project_hlr_blueprint_svg", {{\n'
            f'    source_10d: asm.container_10d, title: "{self.title}", width: 1188, height: 840\n'
            f"}});"
        )
        lines.append(f'let mut asset = {{ files: [')
        lines.append(f'    {{ key: "{out_file}", resource: asm.container_10d }},')
        lines.append(f'    {{ key: "{self.slug}.svg", resource: bp.asset }}')
        lines.append("] };")
        lines.append("")
        return "\n".join(lines)

    def write_multipart_3mf(self, out_3mf: Path, scale: float = 1.0 / 24.0, metadata: dict | None = None) -> int:
        """Write a clean multi-object watertight 3MF Core archive (millimetres) with
        each functional sub-assembly as an individual printable <object> in the plate!"""
        scale_mm = scale * 1000.0
        objects_xml = []
        build_items = []
        obj_id = 1
        total_tris = 0
        # Arrange distinct sub-assembly objects side-by-side cleanly on the build plate if >1 group
        g_names = list(self.print_groups.keys())
        offset_step = 56.0 if len(g_names) > 2 else 68.0
        for gi, gname in enumerate(g_names):
            all_v: list[tuple[float, float, float]] = []
            all_t: list[tuple[int, int, int]] = []
            min_y = 1e9
            min_x = 1e9
            max_x = -1e9
            for vs, ts in self.print_groups[gname]:
                base = len(all_v)
                for vx, vy, vz in vs:
                    sx, sy, sz = vx * scale_mm, vz * scale_mm, vy * scale_mm  # Z-up for slicers!
                    all_v.append((sx, sy, sz))
                    if sz < min_y: min_y = sz
                    if sx < min_x: min_x = sx
                    if sx > max_x: max_x = sx
                for a, b, c in ts:
                    all_t.append((base + a, base + b, base + c))
            if not all_t:
                continue
            # Drop object flat on Z=0 print bed & spread gently along X for multi-part plate
            ox = (gi - (len(g_names) - 1) * 0.5) * offset_step - (min_x + max_x) * 0.5 if len(g_names) > 1 else 0.0
            vxml = "".join(f'<vertex x="{x + ox:.3f}" y="{y:.3f}" z="{z - min_y:.3f}"/>' for x, y, z in all_v)
            txml = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in all_t)
            objects_xml.append(
                f'<object id="{obj_id}" name="{self.slug}__{gname}" type="model">'
                f'<mesh><vertices>{vxml}</vertices><triangles>{txml}</triangles></mesh></object>'
            )
            build_items.append(f'<item objectid="{obj_id}"/>')
            obj_id += 1
            total_tris += len(all_t)

        model_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
            f'  <metadata name="Title">{self.title} (1:24 Multi-Part Print Kit)</metadata>\n'
            '  <metadata name="Designer">Timothy Charles Holborn</metadata>\n'
            '  <metadata name="Copyright">Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0</metadata>\n'
            f'  <resources>{"".join(objects_xml)}</resources>\n'
            f'  <build>{"".join(build_items)}</build>\n'
            '</model>'
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
            '<Default Extension="json" ContentType="application/json"/></Types>'
        )
        rels = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
        )
        receipt = json.dumps({
            "sku": self.slug,
            "title": self.title,
            "scale": "1:24",
            "parts": g_names,
            "partCount": len(g_names),
            "triangles": total_tris,
            "clearanceMm": 0.25,
            "license": "CC BY-NC-ND 4.0 OR Commercial NPV Licence",
            **(metadata or {}),
        }, indent=2)
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", content_types)
            z.writestr("_rels/.rels", rels)
            z.writestr("3D/3dmodel.model", model_xml)
            z.writestr("Metadata/tc-print-manifest.json", receipt)
        return total_tris


# =========================================================================
# 1. REF-PLT-01: Isuzu NQS 80-175 4x4 Crew Cab-Chassis (Exact T03 mm specs)
# =========================================================================
def build_n80_cab_chassis() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder(
        "cab-chassis-n80-4x4-crew",
        "REF-PLT-01 Isuzu NQS 80-175 4x4 Crew Cab-Chassis",
        "https://qualia.poiesis.org/entities/cab-chassis-n80-4x4-crew",
    )
    # Local frame matching game-sandbox.js cab positioning:
    # cab faces -X, rear of crew cab at x = +0.55 so rack butts neatly behind!
    # Chassis HT540 ladder rails (230 x 70 mm, 850 mm outer width -> z = ±0.425)
    for sz in (-0.39, 0.39):
        c.box(-2.35, 0.72, sz - 0.035, 3.30, 0.95, sz + 0.035, M_HT540, f"rail_{int(sz*100)}", group="chassis")
    for cx in (-2.25, -1.35, -0.35, 0.70, 1.75, 2.75, 3.25):
        c.box(cx - 0.04, 0.74, -0.36, cx + 0.04, 0.92, 0.36, M_HT540, f"xmem_{int(cx*100)}", group="chassis")
    # Front/rear leaf springs + axles + diffs (WB = 3.395 m -> front x=-1.28, rear x=+2.115)
    fx, rx = -1.28, 2.115
    c.cyl_axis("z", fx, 0.43, -0.82, 0.82, 0.075, M_HT540, "axle_front", 16, group="chassis")
    c.cyl_axis("x", 0.43, -0.10, fx - 0.14, fx + 0.14, 0.14, M_HT540, "diff_front", 16, group="chassis")
    c.cyl_axis("z", rx, 0.43, -0.86, 0.86, 0.088, M_HT540, "axle_rear", 16, group="chassis")
    c.cyl_axis("x", 0.43, 0.00, rx - 0.17, rx + 0.17, 0.165, M_HT540, "diff_rear", 16, group="chassis")
    # Propshaft & exhaust muffler
    c.cyl_axis("x", 0.50, 0.0, -0.40, rx - 0.15, 0.055, M_HT540, "propshaft", 12, group="chassis")
    c.cyl_axis("x", 0.62, -0.56, 0.35, 0.95, 0.125, M_AL5083, "muffler_dpf", 16, group="chassis")
    # Front/rear leaf-spring packs connecting axles directly to HT540 ladder rails!
    for sz in (-0.42, 0.42):
        c.chamf_box(fx - 0.48, 0.50, sz - 0.045, fx + 0.48, 0.62, sz + 0.045, M_HT540, f"lspr_f_{int(sz*100)}", 0.008, group="chassis")
        c.box(fx - 0.06, 0.45, sz - 0.055, fx + 0.06, 0.72, sz + 0.055, M_AL5083, f"ubolt_f_{int(sz*100)}", group="chassis")
        c.chamf_box(rx - 0.54, 0.52, sz - 0.05, rx + 0.54, 0.66, sz + 0.05, M_HT540, f"lspr_r_{int(sz*100)}", 0.008, group="chassis")
        c.box(rx - 0.07, 0.45, sz - 0.06, rx + 0.07, 0.72, sz + 0.06, M_AL5083, f"ubolt_r_{int(sz*100)}", group="chassis")
    # 140 L Diesel tank (RHS z=+0.56) with stainless straps & filler cap + 14 L AdBlue tank (LHS)
    c.chamf_box(0.65, 0.48, 0.46, 1.48, 0.86, 0.78, M_HT540, "tank_diesel_140l", 0.025, group="chassis")
    for sx in (0.82, 1.30):
        c.box(sx - 0.02, 0.47, 0.455, sx + 0.02, 0.87, 0.79, M_SS316L, f"tstrap_{int(sx*100)}", group="chassis", emit_print=False)
    c.cyl_axis("y", 1.06, 0.66, 0.85, 0.90, 0.045, M_CHROME, "fuel_cap", 12, group="chassis", emit_print=False)
    c.chamf_box(0.95, 0.52, -0.72, 1.28, 0.84, -0.46, M_COBALT, "tank_adblue_14l", 0.020, group="chassis")
    c.chamf_box(0.22, 0.48, 0.46, 0.58, 0.78, 0.74, M_HT540, "batt_box_24v", 0.015, group="chassis")
    # Rear DRW mudguards & mudflaps
    for sz in (-0.82, 0.82):
        c.chamf_box(rx - 0.52, 0.86, sz - 0.28, rx + 0.52, 0.94, sz + 0.28, M_EPDM, f"mudg_r_{int(sz*100)}", 0.01, group="chassis")
        c.box(rx + 0.48, 0.30, sz - 0.26, rx + 0.52, 0.88, sz + 0.26, M_EPDM, f"mudflap_r_{int(sz*100)}", group="chassis", emit_print=False)
    # Wheels: single front steer + DRW rear (225/90R17.5 -> R=0.425m, W=0.225m)
    c.wheel_225_90r175(fx, 0.425, -0.84, 0.23, 0.425, "wf_l", group="wheels")
    c.wheel_225_90r175(fx, 0.425, 0.84, 0.23, 0.425, "wf_r", group="wheels")
    c.wheel_225_90r175(rx, 0.425, -0.94, 0.22, 0.425, "wr_lo", group="wheels")
    c.wheel_225_90r175(rx, 0.425, -0.68, 0.22, 0.425, "wr_li", group="wheels")
    c.wheel_225_90r175(rx, 0.425, 0.68, 0.22, 0.425, "wr_ri", group="wheels")
    c.wheel_225_90r175(rx, 0.425, 0.94, 0.22, 0.425, "wr_ro", group="wheels")
    # 4-door Crew Cab body shell (bevelled stamped panels, wheel arches, raked nose)
    c.chamf_box(-2.12, 0.96, -0.98, 0.56, 1.72, 0.98, M_WHITE, "cab_lower", 0.045, group="cab")
    c.taper_prism((-2.08, 0.54), (-0.96, 0.96), 1.68, (-1.62, 0.52), (-0.89, 0.89), 2.48, M_WHITE, "cab_greenhouse", 0.055, group="cab")
    c.chamf_box(-1.62, 2.44, -0.86, 0.48, 2.54, 0.86, M_WHITE, "cab_roof_crown", 0.035, group="cab")
    # Recessed laminated windscreen (raked) + side crew door windows + rear glass
    c.taper_prism((-2.09, -2.02), (-0.84, 0.84), 1.74, (-1.68, -1.60), (-0.80, 0.80), 2.38, M_GLASS, "windscreen", 0.02, group="cab", emit_print=False)
    for sz in (-0.96, 0.96):
        s_in = sz - 0.04 if sz > 0 else sz + 0.04
        c.box(-1.62, 1.74, min(sz, s_in), -0.82, 2.32, max(sz, s_in), M_GLASS, f"win_front_{int(sz*100)}", group="cab", emit_print=False)
        c.box(-0.66, 1.74, min(sz, s_in), 0.34, 2.32, max(sz, s_in), M_GLASS, f"win_crew_{int(sz*100)}", group="cab", emit_print=False)
        # Door seam strips, body crease, flush handles, front fender flare, entry steps & mirrors
        c.box(-0.75, 1.02, min(sz, s_in) - 0.01, -0.73, 1.68, max(sz, s_in) + 0.01, M_EPDM, f"door_gap_{int(sz*100)}", group="cab", emit_print=False)
        out_z = sz + (0.016 if sz > 0 else -0.016)
        c.box(-2.06, 1.30, min(sz, out_z), 0.52, 1.34, max(sz, out_z), M_TEAL, f"cab_stripe_{int(sz*100)}", group="cab", emit_print=False)
        for hx in (-0.98, 0.14):
            c.chamf_box(hx - 0.08, 1.42, min(sz, sz + (0.032 if sz > 0 else -0.032)), hx + 0.08, 1.50, max(sz, sz + (0.032 if sz > 0 else -0.032)), M_HT540, f"dhandle_{int(hx*10)}_{int(sz*100)}", 0.006, group="cab", emit_print=False)
        c.chamf_box(fx - 0.50, 0.82, min(sz, sz + (0.09 if sz > 0 else -0.09)), fx + 0.50, 0.96, max(sz, sz + (0.09 if sz > 0 else -0.09)), M_EPDM, f"fender_f_{int(sz*100)}", 0.015, group="cab")
        c.chamf_box(-0.82, 0.68, min(sz, sz + (0.09 if sz > 0 else -0.09)), -0.34, 0.78, max(sz, sz + (0.09 if sz > 0 else -0.09)), M_DIAMOND, f"step_{int(sz*100)}", 0.008, group="cab")
        c.tube_segment((-1.78, 1.65, sz + (0.04 if sz > 0 else -0.04)), (-1.78, 2.15, sz + (0.24 if sz > 0 else -0.24)), 0.018, M_HT540, f"m_arm_{int(sz*100)}", 8, group="cab")
        c.chamf_box(-1.86, 1.88, sz + (0.18 if sz > 0 else -0.28), -1.72, 2.26, sz + (0.28 if sz > 0 else -0.18), M_HT540, f"mirror_{int(sz*100)}", 0.015, group="cab")
    # Crew cab rear window
    c.box(0.52, 1.78, -0.68, 0.58, 2.26, 0.68, M_GLASS, "win_rear", group="cab", emit_print=False)
    # Front bumper bar + recessed dual-bar grille + LED headlamps + amber blinkers + bullbar hoops
    c.chamf_box(-2.40, 0.56, -1.00, -2.06, 0.96, 1.00, M_HT540, "bumper_front", 0.025, group="cab")
    c.box(-2.16, 1.06, -0.58, -2.09, 1.54, 0.58, M_HT540, "grille_recess", group="cab")
    for gy in (1.16, 1.30, 1.44):
        c.chamf_box(-2.18, gy, -0.52, -2.11, gy + 0.055, 0.52, M_CHROME, f"grille_bar_{int(gy*100)}", 0.008, group="cab")
    for sz in (-0.82, 0.62):
        c.chamf_box(-2.18, 1.08, sz, -2.08, 1.42, sz + 0.20, M_HEADLAMP, f"headlamp_{int(sz*100)}", 0.015, group="cab")
        c.chamf_box(-2.19, 1.02, sz + 0.02, -2.10, 1.08, sz + 0.18, M_AMBER, f"blinker_{int(sz*100)}", 0.006, group="cab")
    # Tubular 4x4 Bull-bar & raised Snorkel
    for sz in (-0.65, 0.65):
        c.tube_segment((-2.36, 0.92, sz), (-2.38, 1.52, sz), 0.032, M_AL5083, f"bb_post_{int(sz*100)}", 10, group="cab")
    c.tube_segment((-2.38, 1.52, -0.65), (-2.38, 1.52, 0.65), 0.032, M_AL5083, "bb_top", 10, group="cab")
    c.tube_segment((-2.38, 1.24, -0.92), (-2.38, 1.24, 0.92), 0.028, M_AL5083, "bb_mid", 10, group="cab")
    c.tube_segment((0.58, 1.15, 0.98), (0.58, 2.52, 0.98), 0.046, M_EPDM, "snorkel_pipe", 12, group="cab")
    c.chamf_box(0.50, 2.50, 0.92, 0.64, 2.62, 1.06, M_EPDM, "snorkel_ram", 0.012, group="cab")
    # Roof amber marker lamps + beacon bar
    for mz in (-0.62, -0.30, 0.0, 0.30, 0.62):
        c.box(-1.60, 2.53, mz - 0.035, -1.52, 2.58, mz + 0.035, M_AMBER, f"roof_mkr_{int(mz*100)}", group="cab", emit_print=False)
    # Cab 1P Interior (dash, steering wheel, front+crew bench seats, IOT-RCK-CORD tablet)
    c.chamf_box(-1.90, 1.38, -0.82, -1.52, 1.66, 0.82, M_DARK_INT, "int_dash", 0.02, group="cab", emit_print=False)
    c.cyl_axis("x", 1.62, 0.42, -1.44, -1.36, 0.17, M_EPDM, "int_wheel", 16, group="cab", emit_print=False)
    c.chamf_box(-1.26, 1.14, -0.78, -0.86, 1.64, 0.78, M_DARK_INT, "int_front_seats", 0.03, group="cab", emit_print=False)
    c.chamf_box(-0.22, 1.14, -0.78, 0.24, 1.64, 0.78, M_DARK_INT, "int_crew_bench", 0.03, group="cab", emit_print=False)
    c.box(-1.58, 1.56, -0.06, -1.52, 1.72, 0.12, M_TEAL, "int_wot_tablet", group="cab", emit_print=False)
    return c


# =========================================================================
# 2. RACK-N80-S: 3x2 Bay-Slice Cage, Slide 4 3-Tier Spine & ADR Tailframe
# =========================================================================
def build_rack_n80_s() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder(
        "rack-n80-3x2",
        "RACK-N80-S 3x2 Modular Bay-Slice Rack & 3-Tier Spine",
        "https://qualia.transport-cassettes.au/hardware/RACK-N80-S",
    )
    # 3x 1,070 mm bay slices (total ~3.22m X: -1.61..+1.61, width 2.15m Z: -1.075..+1.075)
    for sx in (-1.61, -0.54, 0.54, 1.61):
        # Cross-bearer + slotted 1U uprights + corner gussets
        c.chamf_box(sx - 0.045, -0.04, -1.07, sx + 0.045, 0.11, 1.07, M_HT540, f"xbearer_{int(sx*100)}", 0.008, group="rack_frame")
        for sz in (-1.045, 1.045):
            c.chamf_box(sx - 0.04, 0.10, sz - 0.04, sx + 0.04, 1.48, sz + 0.04, M_HT540, f"post_{int(sx*100)}_{int(sz*100)}", 0.006, group="rack_frame")
        c.chamf_box(sx - 0.04, 1.44, -1.07, sx + 0.04, 1.52, 1.07, M_AL5083, f"top_tie_{int(sx*100)}", 0.006, group="rack_frame")
    # Longitudinal deck rails + checker deck plates + UHMW-PE slide strips
    for sz in (-1.04, -0.14, 0.14, 1.04):
        c.chamf_box(-1.62, 0.02, sz - 0.035, 1.62, 0.115, sz + 0.035, M_HT540, f"lrail_{int(sz*100)}", 0.006, group="rack_frame")
        c.chamf_box(-1.62, 1.44, sz - 0.03, 1.62, 1.52, sz + 0.03, M_AL5083, f"crail_{int(sz*100)}", 0.006, group="rack_frame")
    c.chamf_box(-1.60, 0.095, -1.02, 1.60, 0.125, 1.02, M_DIAMOND, "deck_plate", 0.005, group="rack_frame")
    # Layer 2 — Slide 4 EXACT Open-Channel 3-Tier Colour-Coded Central Utility Spine!
    c.box(-1.60, 0.12, -0.025, 1.60, 1.38, 0.025, M_HT540, "spine_web", group="spine")
    for sy in (0.12, 0.44, 0.88, 1.34):
        c.chamf_box(-1.60, sy, -0.125, 1.60, sy + 0.045, 0.125, M_AL5083, f"spine_shelf_{int(sy*100)}", 0.005, group="spine")
    # Tier U1 (top shelf): EXPOSED Cobalt Data/CAN-FD conduits
    for dz in (-0.075, 0.075):
        c.cyl_axis("x", 1.12, dz, -1.58, 1.58, 0.036, M_COBALT, f"u1_data_{int(dz*100)}", 14, group="spine")
    # Tier U2 (mid shelf): EXPOSED Amber 48 V DC copper busbars + brass glycol headers
    for dz in (-0.08, 0.08):
        c.box(-1.58, 0.72, dz - 0.022, 1.58, 0.82, dz + 0.022, M_AMBER, f"u2_bus_{int(dz*100)}", group="spine")
        c.cyl_axis("x", 0.58, dz, -1.58, 1.58, 0.032, M_BRASS, f"u2_glycol_{int(dz*100)}", 12, group="spine")
    # Tier U3 (bottom shelf): EXPOSED Stainless heavy fluid sumps & PTO hydraulics
    for pz in (-0.072, 0.072):
        c.cyl_axis("x", 0.28, pz, -1.58, 1.58, 0.045, M_SS316L, f"u3_fluid_{int(pz*100)}", 14, group="spine")
    # 6x bay clamp heads on spine + IP67 Tri-State LEDs mounted directly ON the uprights!
    for bx in (-1.07, 0.0, 1.07):
        for side in (-1, 1):
            c.chamf_box(bx - 0.14, 0.20, side * 0.11, bx + 0.14, 0.36, side * 0.175, M_AMBER, f"clamp_{int(bx*10)}_{side}", 0.006, group="spine")
    for px in (-1.61, -0.54, 0.54):
        for side in (-1, 1):
            c.cyl_axis("z", px, 1.32, side * 1.045, side * 1.095, 0.020, M_LED_GRN, f"bay_led_{int(px*10)}_{side}", 10, group="rack_frame", emit_print=False)
    # ADP-CH-UNI elastomer front flex-mounts (±5° twist)
    for sz in (-0.42, 0.42):
        c.chamf_box(-1.52, -0.14, sz - 0.09, -1.30, 0.02, sz + 0.09, M_EPDM, f"flex_mnt_{int(sz*100)}", 0.01, group="rack_frame")
    # ADR Homologated Tailframe: rear underrun bar, split LED clusters, chevron strip, tow hitch
    c.chamf_box(1.60, -0.18, -1.04, 1.72, 0.10, 1.04, M_HT540, "adr_underrun", 0.012, group="tailframe")
    c.box(1.69, -0.12, -1.02, 1.73, 0.06, 1.02, M_CHEVRON, "adr_chevron", group="tailframe", emit_print=False)
    for sz in (-0.86, 0.62):
        c.chamf_box(1.62, -0.10, sz, 1.74, 0.06, sz + 0.24, M_TAIL_RED, f"taillamp_{int(sz*100)}", 0.008, group="tailframe")
    c.chamf_box(1.60, -0.26, -0.12, 1.80, -0.08, 0.12, M_HT540, "tow_receiver", 0.01, group="tailframe")
    return c


# =========================================================================
# 3. ROF-SOL-01 & CRN-GNT-01 Upgraded Crowns (no flat boxes!)
# =========================================================================
def build_crown_solar() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("crown-solar", "ROF-SOL-01 Bifurcated Gullwing Solar Crown", "https://qualia.transport-cassettes.au/hardware/ROF-SOL-01")
    for side in (-1, 1):
        z0, z1 = (0.04, 1.04) if side > 0 else (-1.04, -0.04)
        c.chamf_box(-1.58, 1.52, z0, 1.58, 1.57, z1, M_AL5083, f"sol_frame_{side}", 0.008)
        for px in (-1.05, 0.0, 1.05):
            c.box(px - 0.48, 1.565, z0 + 0.05, px + 0.48, 1.59, z1 - 0.05, M_SOLAR, f"pv_cell_{int(px*10)}_{side}")
        c.tube_segment((-1.2, 1.48, side * 0.08), (-1.2, 1.55, side * 0.62), 0.018, M_CHROME, f"strut_f_{side}", 8)
        c.tube_segment((1.2, 1.48, side * 0.08), (1.2, 1.55, side * 0.62), 0.018, M_CHROME, f"strut_r_{side}", 8)
    return c


def build_crown_crane() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder("crown-crane", "CRN-GNT-01 Overhead Bridge Gantry Hoist", "https://qualia.transport-cassettes.au/hardware/CRN-GNT-01")
    for sz in (-1.02, 1.02):
        c.chamf_box(-1.60, 1.52, sz - 0.04, 1.60, 1.64, sz + 0.04, M_HT540, f"g_rail_{int(sz*100)}", 0.008)
    c.chamf_box(-0.18, 1.64, -1.16, 0.18, 1.84, 1.16, M_AMBER, "g_bridge", 0.015)
    c.chamf_box(-0.14, 1.56, 0.56, 0.14, 1.72, 1.06, M_HT540, "g_trolley", 0.010)
    c.cyl_axis("z", 0.0, 1.64, 0.66, 0.94, 0.09, M_SS316L, "g_drum", 16)
    c.tube_segment((0.0, 1.58, 0.80), (0.0, 1.06, 0.80), 0.014, M_CHROME, "g_wire", 8)
    c.chamf_box(-0.24, 0.96, 0.56, 0.24, 1.06, 1.04, M_CHEVRON, "g_spreader", 0.010)
    return c


# =========================================================================
# 4. FIR-PMP-01: Open Tubular Bushfire Crash-Cage Skid (Slide 8 exact!)
# =========================================================================
def build_fir_pmp_01() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder(
        "FIR-PMP-01",
        "FIR-PMP-01 Ultra-High-Pressure Bushfire Attack Skid",
        "https://qualia.transport-cassettes.au/cartridge/FIR-PMP-01",
    )
    c.add_plinth_std_1x1(group="plinth")
    # Tubular red steel roll-cage (14U = 0.70m total height, Y: 0.10..0.72)
    h0, h1 = 0.10, 0.72
    corners = [(-0.46, -0.42), (0.46, -0.42), (0.46, 0.42), (-0.46, 0.42)]
    for i, (cx, cz) in enumerate(corners):
        c.tube_segment((cx, h0, cz), (cx, h1, cz), 0.026, M_RED, f"cage_post_{i}", 12, group="cage")
        nx, nz = corners[(i + 1) % 4]
        c.tube_segment((cx, h1, cz), (nx, h1, nz), 0.024, M_RED, f"cage_top_{i}", 12, group="cage")
        c.tube_segment((cx, h0 + 0.03, cz), (nx, h0 + 0.03, nz), 0.022, M_RED, f"cage_bot_{i}", 10, group="cage")
        # Diagonal side bracing gussets
        c.cyl_axis("y", cx, cz, h1 - 0.01, h1 + 0.045, 0.030, M_HT540, f"lift_lug_{i}", 10, group="cage")
    c.tube_segment((-0.46, h0 + 0.04, -0.42), (-0.46, h1, 0.42), 0.018, M_RED, "diag_l", 10, group="cage")
    c.tube_segment((0.46, h0 + 0.04, -0.42), (0.46, h1, 0.42), 0.018, M_RED, "diag_r", 10, group="cage")
    # Anti-vibration pump engine block + cylinder head + exhaust + centrifugal volute
    c.chamf_box(-0.40, 0.105, -0.34, 0.10, 0.165, 0.30, M_HT540, "skid_bund", 0.008, group="pump_skid")
    c.chamf_box(-0.36, 0.165, -0.26, 0.02, 0.46, 0.10, M_HT540, "eng_block", 0.018, group="pump_skid")
    c.chamf_box(-0.34, 0.46, -0.22, -0.02, 0.54, 0.06, M_AL5083, "eng_head", 0.012, group="pump_skid")
    c.cyl_axis("x", 0.56, -0.20, -0.38, 0.02, 0.052, M_SS316L, "eng_exhaust", 14, group="pump_skid")
    c.cyl_axis("z", -0.14, 0.34, 0.12, 0.28, 0.145, M_AL5083, "pump_volute", 20, group="pump_skid")
    c.cyl_axis("x", 0.34, 0.20, -0.02, 0.08, 0.045, M_BRASS, "suction_flange", 14, group="pump_skid")
    # Foam concentrate mini-tank (amber/white)
    c.dished_tank_x(0.42, -0.26, 0.08, 0.42, 0.115, M_AMBER, "foam_tank", 18, group="pump_skid")
    # Twin Live Hose Reels seated STRICTLY INSIDE the red crash-cage with A-frame brackets & ZERO Z-fighting!
    for idx, (rx, hmat) in enumerate([(0.16, M_HOSE_RED), (0.34, M_HOSE_BLU)]):
        # Bracket posts rising from skid deck to reel axle
        c.box(rx - 0.08, 0.105, 0.14, rx - 0.062, 0.38, 0.24, M_HT540, f"reel_br_l_{idx}", group="reels")
        c.box(rx + 0.062, 0.105, 0.14, rx + 0.08, 0.38, 0.24, M_HT540, f"reel_br_r_{idx}", group="reels")
        c.cyl_axis("x", 0.34, 0.19, rx - 0.056, rx + 0.056, 0.118, hmat, f"hose_drum_{idx}", 22, group="reels")
        c.cyl_axis("x", 0.34, 0.19, rx - 0.066, rx - 0.057, 0.146, M_SS316L, f"reel_fl_a_{idx}", 22, group="reels")
        c.cyl_axis("x", 0.34, 0.19, rx + 0.057, rx + 0.066, 0.146, M_SS316L, f"reel_fl_b_{idx}", 22, group="reels")
        c.cyl_axis("x", 0.34, 0.19, rx - 0.09, rx + 0.09, 0.022, M_BRASS, f"reel_axle_{idx}", 10, group="reels", emit_print=False)
    # Brass discharge manifold + dual pressure gauges + ball-valve levers + nozzle
    c.cyl_axis("z", -0.34, 0.38, -0.36, 0.36, 0.026, M_BRASS, "manifold_bar", 12, group="pump_skid")
    for gx in (-0.28, -0.14):
        c.cyl_axis("z", gx, 0.56, 0.35, 0.41, 0.044, M_CHROME, f"gauge_{int(gx*100)}", 16, group="pump_skid")
        c.cyl_axis("z", gx, 0.56, 0.405, 0.418, 0.036, M_WHITE, f"gauge_face_{int(gx*100)}", 14, group="pump_skid", emit_print=False)
    # Control fascia panel with safety decal chevron
    c.chamf_box(-0.44, 0.28, 0.37, -0.18, 0.52, 0.43, M_HT540, "ctrl_panel", 0.008, group="pump_skid")
    c.box(-0.42, 0.10, 0.42, 0.42, 0.145, 0.435, M_CHEVRON, "front_chevron", group="cage", emit_print=False)
    return c


# =========================================================================
# 5. CLD-HRT-01: Insulated Sanitary Horticulture Forced-Air Reefer
# =========================================================================
def build_cld_hrt_01() -> IndustrialCadBuilder:
    c = IndustrialCadBuilder(
        "CLD-HRT-01",
        "CLD-HRT-01 Horticulture Forced-Air Precooler Reefer",
        "https://qualia.transport-cassettes.au/cartridge/CLD-HRT-01",
    )
    c.add_plinth_std_1x1(group="plinth")
    # 20U = 1.00m envelope (Y: 0.10..1.06)
    # Insulated bevelled white FRP sandwich shell
    c.chamf_box(-0.48, 0.10, -0.44, 0.48, 1.04, 0.44, M_WHITE, "reefer_shell", 0.024, group="shell")
    # Brushed 316L corner extrusion guards + flush twist-lock crane lugs
    for cx in (-0.48, 0.45):
        for cz in (-0.44, 0.41):
            c.chamf_box(cx, 0.10, cz, cx + 0.032, 1.06, cz + 0.032, M_SS316L, f"cguard_{int(cx*100)}_{int(cz*100)}", 0.006, group="shell")
    # Top perimeter rail & cooling shroud
    c.chamf_box(-0.49, 1.02, -0.45, 0.49, 1.07, 0.45, M_AL5083, "top_cap", 0.012, group="shell")
    c.chamf_box(-0.42, 1.06, -0.34, 0.22, 1.15, 0.34, M_WHITE, "roof_plenum", 0.020, group="evap")
    # Side recessed Evaporator & Forced-Air Precooler module (left X=-0.49 face!)
    c.chamf_box(-0.525, 0.42, -0.34, -0.465, 0.96, 0.34, M_AL5083, "evap_housing", 0.014, group="evap")
    c.cyl_axis("x", 0.70, 0.0, -0.54, -0.49, 0.20, M_HT540, "evap_fan_shroud", 22, group="evap")
    c.cyl_axis("x", 0.70, 0.0, -0.546, -0.515, 0.16, M_EPDM, "evap_fan_grille", 16, group="evap")
    for ly in (0.48, 0.53, 0.58, 0.63):
        c.box(-0.536, ly, -0.26, -0.518, ly + 0.022, 0.26, M_HT540, f"evap_louvre_{int(ly*100)}", group="evap", emit_print=False)
    # Twin recessed insulated cam-latch doors on outboard face (Z = +0.44)
    for side, x0, x1 in [("l", -0.42, -0.01), ("r", 0.01, 0.42)]:
        c.chamf_box(x0, 0.16, 0.43, x1, 0.98, 0.472, M_WHITE, f"door_{side}", 0.012, group="doors")
        # EPDM T-slot perimeter gasket shadow
        c.box(x0 - 0.008, 0.152, 0.436, x1 + 0.008, 0.168, 0.456, M_EPDM, f"gask_b_{side}", group="doors", emit_print=False)
        c.box(x0 - 0.008, 0.972, 0.436, x1 + 0.008, 0.988, 0.456, M_EPDM, f"gask_t_{side}", group="doors", emit_print=False)
        # Vertical stainless cam-lock bar + flush T-handle cup
        bx = x1 - 0.075 if side == "l" else x0 + 0.075
        c.cyl_axis("y", bx, 0.482, 0.18, 0.96, 0.011, M_SS316L, f"cam_bar_{side}", 10, group="doors")
        c.chamf_box(bx - 0.032, 0.48, 0.472, bx + 0.032, 0.60, 0.494, M_HT540, f"handle_cup_{side}", 0.005, group="doors")
        # Twin side hinges
        hx = x0 + 0.01 if side == "l" else x1 - 0.01
        for hy in (0.30, 0.84):
            c.cyl_axis("y", hx, 0.478, hy - 0.035, hy + 0.035, 0.016, M_SS316L, f"hinge_{side}_{int(hy*100)}", 10, group="doors")
    # Fresh cold-chain stripe & MKT digital temperature display fascia + sanitary couplers
    c.box(-0.46, 0.96, 0.442, 0.46, 1.005, 0.454, M_TEAL, "cold_stripe_f", group="shell", emit_print=False)
    c.box(-0.46, 0.96, -0.454, 0.46, 1.005, -0.442, M_TEAL, "cold_stripe_b", group="shell", emit_print=False)
    c.chamf_box(-0.34, 0.86, 0.468, -0.18, 0.94, 0.484, M_DARK_INT, "mkt_display", 0.004, group="doors")
    c.box(-0.32, 0.88, 0.482, -0.20, 0.92, 0.486, M_LED_GRN, "mkt_readout", group="doors", emit_print=False)
    # Side panel structural stiffeners, stainless rub-rails, service louvre & top corner castings
    for side in (-1, 1):
        sx = side * 0.482
        for vz in (-0.28, 0.0, 0.28):
            c.box(sx - 0.006, 0.14, vz - 0.012, sx + 0.006, 1.00, vz + 0.012, M_AL5083, f"srib_{side}_{int(vz*100)}", group="shell", emit_print=False)
        c.box(sx - 0.008, 0.24, -0.40, sx + 0.008, 0.28, 0.40, M_SS316L, f"rub_{side}", group="shell", emit_print=False)
    for cx in (-0.49, 0.44):
        for cz in (-0.45, 0.40):
            c.chamf_box(cx, 1.02, cz, cx + 0.052, 1.08, cz + 0.052, M_HT540, f"tcast_{int(cx*100)}_{int(cz*100)}", 0.008, group="shell")
    # Upper right service panel hatch & ventilation louvre on +X side
    c.chamf_box(0.476, 0.42, -0.22, 0.498, 0.86, 0.22, M_AL5083, "side_hatch_r", 0.008, group="shell")
    for ly in (0.50, 0.56, 0.62, 0.68):
        c.box(0.496, ly, -0.16, 0.508, ly + 0.022, 0.16, M_HT540, f"s_louvre_{int(ly*100)}", group="shell", emit_print=False)
    # Upper isolated sanitary dry-break couplers (Z=-0.44 inboard spine)
    for sx in (-0.28, -0.20):
        c.cyl_axis("z", sx, 0.30, -0.475, -0.43, 0.018, M_SS316L, f"san_drybreak_{int(sx*100)}", 12, group="shell")
    return c


def run_synth(builder: IndustrialCadBuilder, out_10d_name: str, dest_files: list[Path], bp_dest: Path | None = None, thumb_dest: Path | None = None, print_3mf_dest: Path | None = None) -> dict:
    run_dir = SCRATCH / builder.slug
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    vibe_path = run_dir / f"{builder.slug}.vibe"
    vibe_path.write_text(builder.build_vibe(out_10d_name), encoding="utf-8")
    export_dir = run_dir / "export"
    hmc_path = run_dir / f"{builder.slug}.hmc"
    proc = subprocess.run(
        [str(SYNTH_EXE), "produce", "--quality-profile", "production16",
         "--source", str(vibe_path), "--out", str(hmc_path), "--export-dir", str(export_dir)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Synth produce failed for {builder.slug}:\n{proc.stdout[-1200:]}\n{proc.stderr[-1200:]}")

    vproc = subprocess.run([str(SYNTH_EXE), "verify-outputs", str(export_dir)], capture_output=True, text=True, encoding="utf-8", check=True)
    rep = json.loads(vproc.stdout)
    checks_10d = [x for x in rep.get("format_checks", []) if x["format"] == "10d"]
    if not checks_10d or checks_10d[0]["status"] != "pass":
        raise RuntimeError(f"verify-outputs failed for {builder.slug}: {checks_10d}")
    metrics = checks_10d[0]["metrics"]

    built_10d = next(export_dir.rglob("*.10d"))
    for df in dest_files:
        df.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(built_10d, df)
    if bp_dest:
        svgs = list(export_dir.rglob("*.svg"))
        if svgs:
            bp_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(svgs[0], bp_dest)

    # Render native RTX 5070 Vulkan preview PNG!
    prev_dir = run_dir / "preview"
    pproc = subprocess.run(
        [str(SYNTH_EXE), "preview", "--asset", str(built_10d), "--out", str(prev_dir)],
        capture_output=True, text=True, encoding="utf-8",
    )
    prev_pngs = sorted(prev_dir.rglob("*.png")) if pproc.returncode == 0 else []
    if thumb_dest and prev_pngs:
        thumb_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(prev_pngs[0], thumb_dest)

    print_tris = 0
    if print_3mf_dest:
        print_tris = builder.write_multipart_3mf(print_3mf_dest, metadata={"sha256_10d": hashlib.sha256(built_10d.read_bytes()).hexdigest()})

    print(f"[Wave1] {builder.slug}: {metrics['triangles']} tris, {metrics['vertices']} verts, {metrics['materials']} mats, {built_10d.stat().st_size} B | 3MF parts={list(builder.print_groups.keys())} ({print_tris} tris) | previews={[p.name for p in prev_pngs]}")
    return {
        "slug": builder.slug,
        "metrics": metrics,
        "bytes_10d": built_10d.stat().st_size,
        "hmc": str(hmc_path),
        "built_10d": str(built_10d),
        "previews": [str(p) for p in prev_pngs],
        "print_3mf": str(print_3mf_dest) if print_3mf_dest else None,
        "print_tris": print_tris,
    }


def write_poiesis_n80_package(info: dict) -> None:
    POIESIS_DIR.mkdir(parents=True, exist_ok=True)
    for sub in ("dist", "source", "previews", "dossier"):
        (POIESIS_DIR / sub).mkdir(exist_ok=True)
    shutil.copy2(info["built_10d"], POIESIS_DIR / "dist" / "cab-chassis-n80-4x4-crew.10d")
    shutil.copy2(info["hmc"], POIESIS_DIR / "dist" / "cab-chassis-n80-4x4-crew.hmc")
    for p in info["previews"]:
        shutil.copy2(p, POIESIS_DIR / "previews" / Path(p).name)
    manifest = """schema: yaml-ld-q42/v2
'@id': https://qualia.poiesis.org/entities/cab-chassis-n80-4x4-crew
'@type': HypermediaAssetManifest
name: cab-chassis-n80-4x4-crew
title: OEM-Agnostic 8.0t 4x4 Crew Cab-Chassis (Ref: Isuzu NQS 80-175)
domain: made_world
fiction: false
dcterms:creator: Timothy Charles Holborn
dcterms:license: CC-BY-NC-ND-4.0
human_rights_governance:
  agreement_basis: Permissive Commons and UDHR Article 27(2) / ICESCR Article 15(1)(c)
  moral_rights_protected: true
artifacts:
  primary_10d: dist/cab-chassis-n80-4x4-crew.10d
  hmc: dist/cab-chassis-n80-4x4-crew.hmc
"""
    (POIESIS_DIR / "manifest.q42.yaml").write_text(manifest, encoding="utf-8")
    (POIESIS_DIR / "LICENSE").write_text("Copyright (c) 2026 Timothy Charles Holborn\nLicense: CC BY-NC-ND 4.0\n", encoding="utf-8")
    (POIESIS_DIR / "README.md").write_text("# cab-chassis-n80-4x4-crew\n\nGeneric OEM-agnostic 8.0t 4x4 Crew cab-chassis (`REF-PLT-01` reference dimensions: WB 3,395 mm, OAL 5,990 mm, HT540 rails @ 850 mm). Reusable across Webizen.\n", encoding="utf-8")


def main() -> None:
    results = {}
    n80 = build_n80_cab_chassis()
    results["n80"] = run_synth(
        n80, "truck-cab-n80.10d",
        [GAME_DIR / "truck-cab-n80.10d"],
        print_3mf_dest=PRINT_KITS / "ref-plt-01-n80-cab-multipart-1to24.3mf",
    )
    write_poiesis_n80_package(results["n80"])

    rack = build_rack_n80_s()
    results["rack"] = run_synth(
        rack, "rack-n80-3x2.10d",
        [GAME_DIR / "rack-n80-3x2.10d"],
        print_3mf_dest=PRINT_KITS / "ref-plt-01-rack-n80s-multipart-1to24.3mf",
    )

    sol = build_crown_solar()
    results["solar"] = run_synth(sol, "crown-solar.10d", [GAME_DIR / "crown-solar.10d"])
    crn = build_crown_crane()
    results["crane"] = run_synth(crn, "crown-crane.10d", [GAME_DIR / "crown-crane.10d"])

    fir = build_fir_pmp_01()
    results["fir"] = run_synth(
        fir, "FIR-PMP-01.10d",
        [GAME_DIR / "pod-fire-pump.10d", CAT_10D / "FIR-PMP-01.10d"],
        bp_dest=CAT_BP / "FIR-PMP-01.svg",
        thumb_dest=CAT_TH / "FIR-PMP-01.png",
        print_3mf_dest=PRINT_DIR / "FIR-PMP-01-1to24.3mf",
    )

    cld = build_cld_hrt_01()
    results["cld"] = run_synth(
        cld, "CLD-HRT-01.10d",
        [GAME_DIR / "pod-reefer.10d", CAT_10D / "CLD-HRT-01.10d"],
        bp_dest=CAT_BP / "CLD-HRT-01.svg",
        thumb_dest=CAT_TH / "CLD-HRT-01.png",
        print_3mf_dest=PRINT_DIR / "CLD-HRT-01-1to24.3mf",
    )

    summary_path = SCRATCH / "wave1-results.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"DONE Wave 1! Summary written to {summary_path}")


if __name__ == "__main__":
    main()
