#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared Competition-Grade Industrial CAD, MAT5 PBR, HLR SVG & Multi-Part 1:24 .3mf Library
for Transport Cassettes + Generic `poiesis` Host Platforms.

Runtime target: Synth v0.0.41.37 (RTX 5070 Vulkan) -> Holographic .10d v2 -> webizen_world_bg.wasm (0.0.41.8)
Coordinate convention: exact metric metres (+Y up, X longitudinal [-front/+rear], Z transverse [-left/+right]).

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

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SYNTH_EXE = Path(r"C:\Users\Hp\AppData\Local\Programs\Webizen AI Synth\synth.exe")
POIESIS_ROOT = Path(r"C:\github\poiesis")
GAME_DIR = ROOT / "assets" / "game"
HOSTS_DIR = GAME_DIR / "hosts"
CAT_10D = ROOT / "assets" / "catalogue" / "10d"
CAT_BP = ROOT / "assets" / "catalogue" / "blueprints"
CAT_TH = ROOT / "assets" / "catalogue" / "thumbs"
PRINT_DIR = ROOT / "assets" / "print"
PRINT_KITS = PRINT_DIR / "kits"
PRINT_RACKS = PRINT_DIR / "racks"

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
M_LED_RED = ((0.850, 0.050, 0.030, 1.0), 0.14, 0.02)    # Tri-State LED Red / Warning
M_TAG = ((0.760, 0.790, 0.810, 1.0), 0.34, 0.50)        # MAT-15 AprilTag laser-etched plate
M_SOLAR = ((0.018, 0.042, 0.105, 1.0), 0.16, 0.42)      # MAT-17 Walkable N-type solar
M_TEAL = ((0.022, 0.210, 0.285, 1.0), 0.30, 0.22)       # MAT-18 Civics teal accent
M_DARK_INT = ((0.052, 0.058, 0.066, 1.0), 0.76, 0.04)   # Interior trim / dash / seats
M_HOSE_RED = ((0.420, 0.035, 0.030, 1.0), 0.65, 0.02)   # Wound fire hose reel drum
M_HOSE_BLU = ((0.030, 0.140, 0.380, 1.0), 0.65, 0.02)   # Layflat / secondary hose
M_TAIL_RED = ((0.760, 0.035, 0.022, 1.0), 0.18, 0.08)   # Tail lamp lens
M_HEADLAMP = ((0.920, 0.940, 0.980, 1.0), 0.08, 0.15)   # LED headlamp lens
M_CHROME = ((0.820, 0.840, 0.860, 1.0), 0.10, 0.98)     # Mirrors / chrome fasteners / bezels

# Additional palette slots for maritime, air, rail, agriculture, clinical, hazmat, SDG
M_NAVY = ((0.032, 0.072, 0.160, 1.0), 0.38, 0.24)       # Marine steel hull navy
M_ANTIFOUL = ((0.320, 0.032, 0.024, 1.0), 0.68, 0.04)   # Marine hull oxide red antifoul
M_GREEN_AG = ((0.052, 0.245, 0.068, 1.0), 0.32, 0.20)   # Agricultural / Parks green
M_ORANGE_HV = ((0.840, 0.195, 0.012, 1.0), 0.30, 0.12)  # 800 V HV cable/pack safety orange
M_RUST_OX = ((0.275, 0.095, 0.042, 1.0), 0.66, 0.35)    # Corten / rail flatwagon oxide
M_RAIL_STL = ((0.220, 0.245, 0.275, 1.0), 0.38, 0.88)   # Forged rail bogie / coupler steel
M_SLATE = ((0.185, 0.215, 0.245, 1.0), 0.48, 0.56)      # Industrial slate housing
M_CLIN_BLU = ((0.085, 0.360, 0.580, 1.0), 0.26, 0.10)   # Clinical / medical sky blue
M_HAZ_YEL = ((0.820, 0.580, 0.020, 1.0), 0.32, 0.14)    # Hazmat / Class D-EX yellow
M_OLIVE = ((0.165, 0.205, 0.105, 1.0), 0.62, 0.08)      # Field / forestry olive
M_SAND = ((0.580, 0.475, 0.310, 1.0), 0.68, 0.04)       # Outback / relief sand tan
M_PE_BLUE = ((0.040, 0.240, 0.560, 1.0), 0.46, 0.02)    # Potable water HDPE blue
M_PE_GREY = ((0.310, 0.335, 0.360, 1.0), 0.52, 0.02)    # Greywater / septic HDPE
M_SDG_BLUE = ((0.018, 0.380, 0.610, 1.0), 0.30, 0.18)   # UN SDG federation blue
M_SDG_GOLD = ((0.760, 0.540, 0.060, 1.0), 0.28, 0.55)   # UN SDG accent gold
M_PURPLE = ((0.270, 0.095, 0.380, 1.0), 0.34, 0.16)     # Bio / volatile quarantine accent


class IndustrialCadBuilder:
    """High-detail VibeScript CAD builder emitting bevelled/chamfered solids,
    smooth cylindrical/revolved shells, curved tubular sweeps, recessed frames/panels,
    per-part PBR roughness/metallic shading, HLR SVG blueprints, and multi-part
    watertight 1:24 .3mf print kits."""

    def __init__(self, slug: str, title: str, entity_iri: str):
        self.slug = slug
        self.title = title
        self.entity_iri = entity_iri
        safe_title = title.replace('"', "'")
        self.safe_title = safe_title
        self.lines = [
            f"// Competition-Grade Industrial CAD Recipe: {safe_title}",
            "// Exact metric metres (+Y up, X longitudinal [-front/+rear], Z transverse [-left/+right]).",
            "// Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Commercial NPV Licence",
            "",
            'requires [capability("capability.invoke")];',
            "",
        ]
        self._n = 0
        self.parts: list[dict] = []
        self.print_groups: dict[str, list[tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]]] = {}

    def _id(self, p: str) -> str:
        self._n += 1
        return f"{p}_{self._n}"

    def _rect_ring(self, x0: float, x1: float, y: float, z0: float, z1: float, c: float) -> list[tuple[float, float, float]]:
        c = min(c, max(0.0, (x1 - x0) * 0.42), max(0.0, (z1 - z0) * 0.42))
        if c <= 1e-5:
            return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        return [
            (x0 + c, y, z0), (x1 - c, y, z0),
            (x1, y, z0 + c), (x1, y, z1 - c),
            (x1 - c, y, z1), (x0 + c, y, z1),
            (x0, y, z1 - c), (x0, y, z0 + c),
        ]

    def _emit_loft(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat,
        key: str,
        shading: str = "flat",
        group: str = "main",
        emit_print: bool = True,
        interpolation: str = "linear",
        samples: int = 1,
    ) -> str:
        if len(sections) < 2 or len(sections[0]) < 3:
            return ""
        v = self._id("m")
        rgba, rough, metal = mat
        sec_str = ",\n        ".join(
            "[" + ", ".join(f"[{p[0]:.4f}, {p[1]:.4f}, {p[2]:.4f}]" for p in ring) + "]"
            for ring in sections
        )
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [\n        {sec_str}\n    ],\n"
            f'    interpolation: "{interpolation}", samples: {samples}, caps: true\n'
            f"}});"
        )
        safe_key = key.replace('"', "")
        self.parts.append({
            "var": v, "key": safe_key, "rgba": rgba, "roughness": rough,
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

    def curved_loft(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat,
        key: str,
        samples: int = 4,
        interpolation: str = "cubic",
        shading: str = "smooth",
        group: str = "main",
        emit_print: bool = True,
    ) -> str:
        """Smooth cubic/NURBS multi-station loft through Synth's real CAD curve evaluator."""
        return self._emit_loft(
            sections, mat, key, shading=shading, group=group,
            emit_print=emit_print, interpolation=interpolation, samples=samples,
        )

    def bevel_mesh(self, mesh_var: str, width: float = 0.025, segments: int = 2) -> str:
        v = self._id("bv")
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.bevel", {{\n'
            f"    mesh: {mesh_var}, width: {width:.4f}, segments: {segments}\n"
            f"}});"
        )
        return v

    def subd_box(
        self,
        x0: float, y0: float, z0: float, x1: float, y1: float, z1: float,
        mat, key: str, levels: int = 1, crease: float = 0.45,
        group: str = "main", emit_print: bool = True,
    ) -> str:
        """Catmull-Clark subdivided solid via Synth's native subdivision surface morphism."""
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        raw = self._id("sb_raw")
        v = self._id("sb")
        rgba, rough, metal = mat
        c = min((x1 - x0) * 0.15, (z1 - z0) * 0.15)
        r0 = self._rect_ring(x0, x1, y0, z0, z1, c)
        r1 = self._rect_ring(x0, x1, (y0 + y1) * 0.5, z0, z1, c)
        r2 = self._rect_ring(x0, x1, y1, z0, z1, c)
        sec_str = ",\n        ".join(
            "[" + ", ".join(f"[{p[0]:.4f}, {p[1]:.4f}, {p[2]:.4f}]" for p in ring) + "]"
            for ring in (r0, r1, r2)
        )
        self.lines.append(
            f'let {raw} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [\n        {sec_str}\n    ],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});\n"
            f'let {v} = capability.invoke("hypermedia.manifold.subdivide_catmull_clark", {{\n'
            f"    mesh: {raw}, levels: {max(1, min(2, levels))}, crease: {crease:.2f}\n"
            f"}});"
        )
        safe_key = key.replace('"', "")
        self.parts.append({
            "var": v, "key": safe_key, "rgba": rgba, "roughness": rough,
            "metallic": metal, "shading": "smooth",
        })
        if emit_print:
            # Record clean manifold box proxy into print group
            verts = []
            tris = []
            n_ring = len(r0)
            for ring in (r0, r1, r2):
                verts.extend(ring)
            for s in range(2):
                a0, b0 = s * n_ring, (s + 1) * n_ring
                for i in range(n_ring):
                    j = (i + 1) % n_ring
                    tris.append((a0 + i, a0 + j, b0 + j))
                    tris.append((a0 + i, b0 + j, b0 + i))
            bc = tuple(sum(p[k] for p in r0) / n_ring for k in range(3))
            tc = tuple(sum(p[k] for p in r2) / n_ring for k in range(3))
            ib = len(verts); verts.append(bc)
            it = len(verts); verts.append(tc)
            t0 = 2 * n_ring
            for i in range(n_ring):
                j = (i + 1) % n_ring
                tris.append((ib, j, i))
                tris.append((it, t0 + i, t0 + j))
            self.print_groups.setdefault(group, []).append((verts, tris))
        return v

    def curved_wheel_arch(
        self, cx: float, cy: float, z0: float, z1: float,
        r_inner: float, r_outer: float, mat, key: str,
        segs: int = 14, group: str = "cab",
    ) -> None:
        """True semicircular sweeping fender flare arch curving concentrically around the wheel."""
        for i in range(segs):
            a0 = -0.10 * math.pi + (i / segs) * (1.20 * math.pi)
            a1 = -0.10 * math.pi + ((i + 1) / segs) * (1.20 * math.pi)
            # Loft a curved radial wedge between angle a0 and a1
            p_in0 = (cx + math.cos(a0) * r_inner, cy + math.sin(a0) * r_inner)
            p_out0 = (cx + math.cos(a0) * r_outer, cy + math.sin(a0) * r_outer)
            p_in1 = (cx + math.cos(a1) * r_inner, cy + math.sin(a1) * r_inner)
            p_out1 = (cx + math.cos(a1) * r_outer, cy + math.sin(a1) * r_outer)
            sec0 = [(p_in0[0], p_in0[1], z0), (p_out0[0], p_out0[1], z0), (p_out0[0], p_out0[1], z1), (p_in0[0], p_in0[1], z1)]
            sec1 = [(p_in1[0], p_in1[1], z0), (p_out1[0], p_out1[1], z0), (p_out1[0], p_out1[1], z1), (p_in1[0], p_in1[1], z1)]
            self._emit_loft([sec0, sec1], mat, f"{key}_{i}", shading="smooth", group=group, emit_print=(i % 2 == 0))

    def i_beam_x(self, x0: float, x1: float, cy: float, cz: float, h: float, w: float, t: float, mat, key: str, group: str = "main") -> None:
        self.box(x0, cy - h * 0.5, cz - t * 0.5, x1, cy + h * 0.5, cz + t * 0.5, mat, f"{key}_web", group)
        self.box(x0, cy + h * 0.5 - t, cz - w * 0.5, x1, cy + h * 0.5, cz + w * 0.5, mat, f"{key}_tf", group)
        self.box(x0, cy - h * 0.5, cz - w * 0.5, x1, cy - h * 0.5 + t, cz + w * 0.5, mat, f"{key}_bf", group)

    def i_beam_y(self, cx: float, cz: float, y0: float, y1: float, d: float, w: float, t: float, mat, key: str, group: str = "main") -> None:
        self.box(cx - d * 0.5, y0, cz - t * 0.5, cx + d * 0.5, y1, cz + t * 0.5, mat, f"{key}_web", group)
        self.box(cx - d * 0.5, y0, cz - w * 0.5, cx - d * 0.5 + t, y1, cz + w * 0.5, mat, f"{key}_fl", group)
        self.box(cx + d * 0.5 - t, y0, cz - w * 0.5, cx + d * 0.5, y1, cz + w * 0.5, mat, f"{key}_fr", group)

    def chamf_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, mat, key: str, ch: float = 0.012, group: str = "main", emit_print: bool = True) -> str:
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
            return ""
        dy = min(ch, (y1 - y0) * 0.32)
        c = min(ch, (x1 - x0) * 0.32, (z1 - z0) * 0.32)
        s0 = self._rect_ring(x0 + c, x1 - c, y0, z0 + c, z1 - c, c * 0.7)
        s1 = self._rect_ring(x0, x1, y0 + dy, z0, z1, c)
        s2 = self._rect_ring(x0, x1, y1 - dy, z0, z1, c)
        s3 = self._rect_ring(x0 + c, x1 - c, y1, z0 + c, z1 - c, c * 0.7)
        return self._emit_loft([s0, s1, s2, s3], mat, key, "flat", group, emit_print)

    def box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, mat, key: str, group: str = "main", emit_print: bool = True) -> str:
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
            return ""
        return self._emit_loft([
            [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        ], mat, key, "flat", group, emit_print)

    def taper_prism(self, bot_x: tuple[float, float], bot_z: tuple[float, float], y0: float, top_x: tuple[float, float], top_z: tuple[float, float], y1: float, mat, key: str, ch: float = 0.025, group: str = "main", emit_print: bool = True) -> str:
        r0 = self._rect_ring(bot_x[0], bot_x[1], y0, bot_z[0], bot_z[1], ch)
        r1 = self._rect_ring(top_x[0], top_x[1], y1, top_z[0], top_z[1], ch)
        return self._emit_loft([r0, r1], mat, key, "flat", group, emit_print)

    def cyl_axis(self, axis: str, c1: float, c2: float, a0: float, a1: float, r: float, mat, key: str, segs: int = 18, group: str = "main", emit_print: bool = True) -> str:
        a0, a1 = min(a0, a1), max(a0, a1)
        if a1 - a0 < 1e-4 or r < 1e-4:
            return ""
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

    def cone_axis(self, axis: str, c1: float, c2: float, a0: float, a1: float, r0: float, r1: float, mat, key: str, segs: int = 18, group: str = "main", emit_print: bool = True) -> str:
        s0, s1 = [], []
        for i in range(segs):
            ang = (i / segs) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            if axis == "y":
                s0.append((c1 + ca * r0, a0, c2 + sa * r0)); s1.append((c1 + ca * r1, a1, c2 + sa * r1))
            elif axis == "x":
                s0.append((a0, c1 + ca * r0, c2 + sa * r0)); s1.append((a1, c1 + ca * r1, c2 + sa * r1))
            else:
                s0.append((c1 + ca * r0, c2 + sa * r0, a0)); s1.append((c1 + ca * r1, c2 + sa * r1, a1))
        return self._emit_loft([s0, s1], mat, key, "smooth", group, emit_print)

    def dished_tank_x(self, cy: float, cz: float, x0: float, x1: float, r: float, mat, key: str, segs: int = 24, group: str = "main") -> str:
        cap_l = min(r * 0.36, (x1 - x0) * 0.24)
        radii = [r * 0.36, r * 0.78, r, r, r * 0.78, r * 0.36]
        xs = [x0, x0 + cap_l * 0.42, x0 + cap_l, x1 - cap_l, x1 - cap_l * 0.42, x1]
        secs = [[(xv, cy + math.sin(i / segs * math.tau) * rv, cz + math.cos(i / segs * math.tau) * rv) for i in range(segs)] for xv, rv in zip(xs, radii)]
        return self.curved_loft(secs, mat, key, samples=3, interpolation="cubic", shading="smooth", group=group)

    def dished_tank_y(self, cx: float, cz: float, y0: float, y1: float, r: float, mat, key: str, segs: int = 24, group: str = "main") -> str:
        cap_l = min(r * 0.32, (y1 - y0) * 0.24)
        radii = [r * 0.40, r * 0.80, r, r, r * 0.80, r * 0.40]
        ys = [y0, y0 + cap_l * 0.42, y0 + cap_l, y1 - cap_l, y1 - cap_l * 0.42, y1]
        secs = [[(cx + math.cos(i / segs * math.tau) * rv, yv, cz + math.sin(i / segs * math.tau) * rv) for i in range(segs)] for yv, rv in zip(ys, radii)]
        return self.curved_loft(secs, mat, key, samples=3, interpolation="cubic", shading="smooth", group=group)

    def sphere_like(self, cx: float, cy: float, cz: float, rx: float, ry: float, rz: float, mat, key: str, segs: int = 22, group: str = "main") -> str:
        lats = [-0.92, -0.64, -0.26, 0.26, 0.64, 0.92]
        secs = []
        for s in lats:
            rr = math.sqrt(max(0.04, 1.0 - s * s))
            yv = cy + s * ry
            secs.append([(cx + math.cos(i / segs * math.tau) * rx * rr, yv, cz + math.sin(i / segs * math.tau) * rz * rr) for i in range(segs)])
        return self.curved_loft(secs, mat, key, samples=3, interpolation="cubic", shading="smooth", group=group)

    def tube_segment(self, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, mat, key: str, segs: int = 10, group: str = "main", emit_print: bool = True) -> str:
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
        return self._emit_loft([s0, s1], mat, key, "smooth", group, emit_print)

    def louvre_panel(self, face: str, pos: float, y0: float, y1: float, a0: float, a1: float, count: int, mat, key: str, group: str = "main") -> None:
        step = (y1 - y0) / max(1, count)
        for i in range(count):
            ly = y0 + i * step + step * 0.25
            lh = max(0.012, step * 0.42)
            if face == "z+":
                self.box(a0, ly, pos, a1, ly + lh, pos + 0.014, mat, f"{key}_{i}", group, emit_print=False)
            elif face == "z-":
                self.box(a0, ly, pos - 0.014, a1, ly + lh, pos, mat, f"{key}_{i}", group, emit_print=False)
            elif face == "x+":
                self.box(pos, ly, a0, pos + 0.014, ly + lh, a1, mat, f"{key}_{i}", group, emit_print=False)
            else:
                self.box(pos - 0.014, ly, a0, pos, ly + lh, a1, mat, f"{key}_{i}", group, emit_print=False)

    def wheel_225_90r175(self, cx: float, cy: float, z_center: float, width: float, r_outer: float, key: str, group: str = "wheels", studs: int = 8) -> None:
        """High-smoothness 10-station cubic-lofted commercial tyre with curved sidewall bulge,
        concave stamped steel wheel dish, brake drum, hub cap & chrome lug nuts.
        NOTE: pass cy == r_outer so contact patch touches EXACT Y = 0.000 m!"""
        z0, z1 = z_center - width * 0.5, z_center + width * 0.5
        # Smooth tyre profile: bead -> curved sidewall bulge -> rounded shoulder -> crown
        profile = [
            (z0 + width * 0.04, r_outer * 0.59),
            (z0 - width * 0.03, r_outer * 0.72),
            (z0 - width * 0.05, r_outer * 0.84),
            (z0 + width * 0.02, r_outer * 0.96),
            (z0 + width * 0.14, r_outer * 1.00),
            (z1 - width * 0.14, r_outer * 1.00),
            (z1 - width * 0.02, r_outer * 0.96),
            (z1 + width * 0.05, r_outer * 0.84),
            (z1 + width * 0.03, r_outer * 0.72),
            (z1 - width * 0.04, r_outer * 0.59),
        ]
        segs = 28
        secs = [[(cx + math.cos(i / segs * math.tau) * rv, cy + math.sin(i / segs * math.tau) * rv, zv) for i in range(segs)] for zv, rv in profile]
        self.curved_loft(secs, M_TYRE, f"{key}_tyre", samples=3, interpolation="cubic", shading="smooth", group=group)
        # Concave steel wheel dish + inner brake drum + outer hub & lug ring
        self.cyl_axis("z", cx, cy, z0 + width * 0.14, z1 - width * 0.14, r_outer * 0.60, M_AL5083, f"{key}_rim", 24, group)
        self.cyl_axis("z", cx, cy, z0 + width * 0.08, z1 - width * 0.08, r_outer * 0.48, M_HT540, f"{key}_dish", 20, group, emit_print=False)
        hub_z0 = z0 - 0.026 if z_center < 0 else z1 - 0.02
        hub_z1 = z0 + 0.02 if z_center < 0 else z1 + 0.026
        self.cyl_axis("z", cx, cy, hub_z0, hub_z1, r_outer * 0.25, M_HT540, f"{key}_hub", 16, group)
        cap_z = z0 - 0.022 if z_center < 0 else z1 + 0.022
        self.cyl_axis("z", cx, cy, cap_z - 0.010, cap_z + 0.010, r_outer * 0.18, M_SS316L, f"{key}_cap", 14, group, emit_print=False)
        nut_z = z0 - 0.012 if z_center < 0 else z1 + 0.012
        for i in range(studs):
            ang = i / float(studs) * math.tau
            self.cyl_axis("z", cx + math.cos(ang) * r_outer * 0.36, cy + math.sin(ang) * r_outer * 0.36, nut_z - 0.012, nut_z + 0.012, 0.014, M_CHROME, f"{key}_n{i}", 6, group, emit_print=False)

    def rail_wheel_flanged(self, cx: float, cy: float, z_center: float, r_tread: float, key: str, group: str = "bogies") -> None:
        """Flanged forged steel rail wheel for skeletal flatwagons."""
        in_z = z_center - 0.065 if z_center > 0 else z_center + 0.065
        out_z = z_center + 0.065 if z_center > 0 else z_center - 0.065
        self.cyl_axis("z", cx, cy, min(in_z, out_z), max(in_z, out_z), r_tread, M_RAIL_STL, f"{key}_tread", 20, group)
        fl_z0, fl_z1 = (in_z - 0.024, in_z) if z_center > 0 else (in_z, in_z + 0.024)
        self.cyl_axis("z", cx, cy, fl_z0, fl_z1, r_tread + 0.036, M_RAIL_STL, f"{key}_flange", 20, group)
        self.cyl_axis("z", cx, cy, z_center - 0.085, z_center + 0.085, r_tread * 0.32, M_HT540, f"{key}_hub", 12, group)

    def sculpt_cabover_shell(
        self,
        *,
        x_front: float,
        x_back: float,
        half_w: float,
        y_floor: float,
        y_belt: float,
        y_roof: float,
        paint_mat=M_WHITE,
        accent_mat=M_TEAL,
        crew: bool = False,
        aero_ev: bool = False,
        bullbar: bool = False,
        snorkel: bool = False,
        roof_deflector: bool = False,
        wheel_x: float = -1.28,
        r_wheel: float = 0.425,
        group: str = "cab",
    ) -> None:
        """TRUE Curved Automotive Cab-Over Sculpt via Synth cubic-interpolated lofting:
        aerodynamic tapered nose, rounded A-pillars & roof brow, semicircular concentric
        wheel-arch flares, recessed EPDM-framed glazing, deep air-dam bumper, LED fogs/
        headlamps, chrome grille slats, twin curved mirrors & Cab 1P interior."""
        rake = 0.56 if aero_ev else 0.40
        # Unified 7-station smooth curved body shell (sill -> cheek -> belt crease -> pillar -> brow -> crown)
        cab_secs = [
            self._rect_ring(x_front + 0.08, x_back, y_floor - 0.02, -half_w + 0.06, half_w - 0.06, 0.14),
            self._rect_ring(x_front + 0.01, x_back, y_floor + 0.16, -half_w, half_w, 0.16),
            self._rect_ring(x_front + 0.00, x_back, y_belt - 0.10, -half_w + 0.005, half_w - 0.005, 0.16),
            self._rect_ring(x_front + 0.05, x_back, y_belt + 0.03, -half_w + 0.02, half_w - 0.02, 0.16),
            self._rect_ring(x_front + rake * 0.62, x_back - 0.02, y_belt + (y_roof - y_belt) * 0.64, -half_w + 0.065, half_w - 0.065, 0.18),
            self._rect_ring(x_front + rake + 0.04, x_back - 0.05, y_roof - 0.05, -half_w + 0.12, half_w - 0.12, 0.20),
            self._rect_ring(x_front + rake + 0.18, x_back - 0.12, y_roof + 0.05, -half_w + 0.19, half_w - 0.19, 0.22),
        ]
        self.curved_loft(cab_secs, paint_mat, "cab_shell_smooth", samples=4, interpolation="cubic", shading="smooth", group=group)
        # Sculpted EPDM windscreen surround + smooth raked panoramic laminated glass
        ws_b = x_front + 0.04
        ws_t = x_front + rake * 0.90 + 0.02
        self.curved_loft([
            self._rect_ring(ws_b - 0.025, ws_b + 0.05, y_belt + 0.03, -half_w + 0.13, half_w - 0.13, 0.04),
            self._rect_ring(ws_t - 0.025, ws_t + 0.05, y_roof - 0.09, -half_w + 0.18, half_w - 0.18, 0.04),
        ], M_EPDM, "ws_bezel", samples=2, interpolation="cubic", shading="smooth", group=group, emit_print=False)
        self.curved_loft([
            self._rect_ring(ws_b - 0.032, ws_b + 0.04, y_belt + 0.07, -half_w + 0.16, half_w - 0.16, 0.035),
            self._rect_ring(ws_t - 0.032, ws_t + 0.04, y_roof - 0.12, -half_w + 0.21, half_w - 0.21, 0.035),
        ], M_GLASS, "windscreen", samples=2, interpolation="cubic", shading="smooth", group=group, emit_print=False)
        # Subtle twin windscreen wipers
        for wz in (-0.38, 0.26):
            self.tube_segment((ws_b - 0.035, y_belt + 0.06, wz), (ws_b + 0.09, y_belt + 0.34, wz + 0.16), 0.008, M_HT540, f"wiper_{int(wz*100)}", 6, group, emit_print=False)
        # Smooth curved aerodynamic roof wind deflector (heavy / EV cabs)
        if roof_deflector:
            d_secs = [
                self._rect_ring(x_front + rake + 0.20, x_back - 0.10, y_roof + 0.02, -half_w + 0.19, half_w - 0.19, 0.14),
                self._rect_ring(x_front + rake + 0.42, x_back - 0.08, y_roof + 0.30, -half_w + 0.21, half_w - 0.21, 0.14),
                self._rect_ring(x_back - 0.40, x_back - 0.08, y_roof + 0.56, -half_w + 0.23, half_w - 0.23, 0.14),
            ]
            self.curved_loft(d_secs, paint_mat, "aero_deflector", samples=3, interpolation="cubic", shading="smooth", group=group)
            self.box(x_back - 0.34, y_roof + 0.25, -half_w + 0.30, x_back - 0.12, y_roof + 0.30, half_w - 0.30, accent_mat, "aero_accent", group, emit_print=False)
        # Side glazing, clean pillars, curved wheel-arch flares, entry steps & wing mirrors
        for side in (-1, 1):
            sz = side * (half_w - 0.02)
            s_out = sz + side * 0.018
            s_in = sz - side * 0.065
            if crew:
                split_x = (x_front + rake + x_back) * 0.48
                # Black EPDM window recess trims + glazed panes
                self.box(x_front + rake + 0.12, y_belt + 0.05, min(s_out, s_in), split_x - 0.06, y_roof - 0.16, max(s_out, s_in), M_EPDM, f"wf_b_{side}", group, emit_print=False)
                self.box(x_front + rake + 0.15, y_belt + 0.08, min(s_out + side * 0.005, s_in), split_x - 0.09, y_roof - 0.19, max(s_out + side * 0.005, s_in), M_GLASS, f"win_f_{side}", group, emit_print=False)
                self.box(split_x + 0.06, y_belt + 0.05, min(s_out, s_in), x_back - 0.16, y_roof - 0.16, max(s_out, s_in), M_EPDM, f"wc_b_{side}", group, emit_print=False)
                self.box(split_x + 0.09, y_belt + 0.08, min(s_out + side * 0.005, s_in), x_back - 0.19, y_roof - 0.19, max(s_out + side * 0.005, s_in), M_GLASS, f"win_c_{side}", group, emit_print=False)
                self.box(split_x - 0.012, y_floor + 0.10, min(sz, s_out + side * 0.006), split_x + 0.012, y_belt - 0.01, max(sz, s_out + side * 0.006), M_EPDM, f"dgap_{side}", group, emit_print=False)
                for hx in (split_x - 0.22, x_back - 0.28):
                    self.chamf_box(hx - 0.075, y_floor + 0.44, min(sz, s_out + side * 0.016), hx + 0.075, y_floor + 0.51, max(sz, s_out + side * 0.016), M_HT540, f"dh_{side}_{int(hx*10)}", 0.006, group, emit_print=False)
            else:
                self.box(x_front + rake + 0.14, y_belt + 0.05, min(s_out, s_in), x_back - 0.18, y_roof - 0.16, max(s_out, s_in), M_EPDM, f"wf_b_{side}", group, emit_print=False)
                self.box(x_front + rake + 0.17, y_belt + 0.08, min(s_out + side * 0.005, s_in), x_back - 0.21, y_roof - 0.19, max(s_out + side * 0.005, s_in), M_GLASS, f"win_f_{side}", group, emit_print=False)
                self.chamf_box(x_back - 0.44, y_floor + 0.44, min(sz, s_out + side * 0.016), x_back - 0.29, y_floor + 0.51, max(sz, s_out + side * 0.016), M_HT540, f"dh_{side}", 0.006, group, emit_print=False)
            # Crisp side livery crease stripe
            self.box(x_front + 0.14, y_floor + 0.30, min(sz, s_out + side * 0.008), x_back - 0.10, y_floor + 0.355, max(sz, s_out + side * 0.008), accent_mat, f"stripe_{side}", group, emit_print=False)
            # TRUE semicircular concentric wheel-arch flare over the front tyre!
            fz0, fz1 = (half_w - 0.10, half_w + 0.09) if side > 0 else (-half_w - 0.09, -half_w + 0.10)
            self.curved_wheel_arch(wheel_x, r_wheel, fz0, fz1, r_wheel + 0.06, r_wheel + 0.15, M_EPDM, f"farch_{side}", segs=12, group=group)
            # Integrated entry step recess behind wheel arch
            step_x0 = max(wheel_x + r_wheel + 0.14, x_front + 0.16)
            step_x1 = min(step_x0 + 0.46, x_back - 0.12)
            if step_x1 > step_x0 + 0.15:
                self.chamf_box(step_x0, y_floor - 0.24, min(sz, s_out + side * 0.06), step_x1, y_floor - 0.14, max(sz, s_out + side * 0.06), M_DIAMOND, f"step_{side}", 0.008, group)
            # Wing mirrors / aero camera pods
            self.tube_segment((x_front + 0.26, y_belt - 0.02, sz + side * 0.04), (x_front + 0.26, y_belt + 0.36, sz + side * 0.24), 0.018, M_HT540, f"marm_{side}", 8, group)
            if aero_ev:
                self.subd_box(x_front + 0.18, y_belt + 0.29, sz + (0.16 if side > 0 else -0.29), x_front + 0.31, y_belt + 0.41, sz + (0.29 if side > 0 else -0.16), M_COBALT, f"ecam_{side}", levels=1, crease=0.35, group=group)
            else:
                self.subd_box(x_front + 0.18, y_belt + 0.14, sz + (0.18 if side > 0 else -0.29), x_front + 0.32, y_belt + 0.52, sz + (0.29 if side > 0 else -0.18), M_HT540, f"mir_{side}", levels=1, crease=0.40, group=group)
        # Rear cab window
        self.box(x_back - 0.03, y_belt + 0.06, -half_w * 0.68, x_back + 0.015, y_roof - 0.18, half_w * 0.68, M_EPDM, "win_rear_b", group, emit_print=False)
        self.box(x_back - 0.025, y_belt + 0.09, -half_w * 0.64, x_back + 0.022, y_roof - 0.21, half_w * 0.64, M_GLASS, "win_rear", group, emit_print=False)
        # Sculpted wrap-around front bumper with curved end cheeks + recessed air dam + fog lamps
        bumper_mat = paint_mat if aero_ev else M_HT540
        bmp_secs = [
            self._rect_ring(x_front - 0.18, x_front + 0.12, y_floor - 0.34, -half_w + 0.04, half_w - 0.04, 0.12),
            self._rect_ring(x_front - 0.24, x_front + 0.10, y_floor - 0.20, -half_w - 0.02, half_w + 0.02, 0.14),
            self._rect_ring(x_front - 0.20, x_front + 0.08, y_floor + 0.02, -half_w - 0.01, half_w + 0.01, 0.14),
        ]
        self.curved_loft(bmp_secs, bumper_mat, "bumper_smooth", samples=3, interpolation="cubic", shading="smooth", group=group)
        # Recessed lower air intake + fog lights
        self.box(x_front - 0.245, y_floor - 0.28, -half_w * 0.44, x_front - 0.16, y_floor - 0.12, half_w * 0.44, M_EPDM, "air_dam", group, emit_print=False)
        for fz in (-half_w * 0.68, half_w * 0.68):
            self.cyl_axis("x", y_floor - 0.20, fz, x_front - 0.252, x_front - 0.18, 0.055, M_HEADLAMP, f"fog_{int(fz*100)}", 12, group, emit_print=False)
        # Grille aperture + horizontal slats / EV flush visor lightbar
        if aero_ev:
            self.curved_loft([
                self._rect_ring(x_front - 0.03, x_front + 0.04, y_floor + 0.12, -half_w * 0.60, half_w * 0.60, 0.06),
                self._rect_ring(x_front - 0.02, x_front + 0.05, y_belt - 0.12, -half_w * 0.58, half_w * 0.58, 0.06),
            ], M_COBALT, "ev_flush_grille", samples=2, interpolation="cubic", shading="smooth", group=group)
            self.box(x_front - 0.042, y_floor + 0.30, -half_w * 0.72, x_front - 0.01, y_floor + 0.345, half_w * 0.72, M_HEADLAMP, "ev_lightbar", group, emit_print=False)
        else:
            self.box(x_front - 0.035, y_floor + 0.10, -half_w * 0.54, x_front + 0.04, y_belt - 0.12, half_w * 0.54, M_EPDM, "grille_recess", group)
            for gy in (y_floor + 0.19, y_floor + 0.31, y_floor + 0.43):
                if gy < y_belt - 0.14:
                    self.chamf_box(x_front - 0.055, gy, -half_w * 0.49, x_front + 0.01, gy + 0.048, half_w * 0.49, M_CHROME, f"gbar_{int(gy*100)}", 0.010, group)
        for sz in (-half_w + 0.16, half_w - 0.34):
            self.chamf_box(x_front - 0.052, y_floor + 0.12, sz, x_front + 0.04, y_floor + 0.36, sz + 0.18, M_HEADLAMP, f"hl_{int(sz*100)}", 0.018, group)
            self.chamf_box(x_front - 0.056, y_floor + 0.07, sz + 0.02, x_front + 0.03, y_floor + 0.11, sz + 0.16, M_AMBER, f"bl_{int(sz*100)}", 0.008, group)
        if bullbar:
            for sz in (-half_w * 0.58, half_w * 0.58):
                self.tube_segment((x_front - 0.24, y_floor - 0.02, sz), (x_front - 0.26, y_floor + 0.54, sz), 0.032, M_AL5083, f"bbp_{int(sz*100)}", 12, group)
            self.tube_segment((x_front - 0.26, y_floor + 0.54, -half_w * 0.58), (x_front - 0.26, y_floor + 0.54, half_w * 0.58), 0.032, M_AL5083, "bb_top", 12, group)
            self.tube_segment((x_front - 0.26, y_floor + 0.28, -half_w * 0.84), (x_front - 0.26, y_floor + 0.28, half_w * 0.84), 0.028, M_AL5083, "bb_mid", 12, group)
        if snorkel:
            self.tube_segment((x_back + 0.02, y_floor + 0.22, half_w), (x_back + 0.02, y_roof + 0.04, half_w), 0.044, M_EPDM, "snorkel_p", 12, group)
            self.subd_box(x_back - 0.06, y_roof + 0.02, half_w - 0.06, x_back + 0.08, y_roof + 0.15, half_w + 0.08, M_EPDM, "snorkel_ram", levels=1, crease=0.35, group=group)
        # Roof amber marker lamps
        for mz in (-half_w * 0.60, -half_w * 0.30, 0.0, half_w * 0.30, half_w * 0.60):
            self.box(x_front + rake + 0.18, y_roof + 0.04, mz - 0.032, x_front + rake + 0.25, y_roof + 0.085, mz + 0.032, M_AMBER, f"rmk_{int(mz*100)}", group, emit_print=False)
        # Cab 1P Interior
        self.chamf_box(x_front + 0.24, y_belt - 0.30, -half_w + 0.20, x_front + 0.56, y_belt - 0.02, half_w - 0.20, M_DARK_INT, "int_dash", 0.02, group, emit_print=False)
        self.cyl_axis("x", y_belt - 0.06, half_w * 0.44, x_front + 0.60, x_front + 0.68, 0.16, M_EPDM, "int_wheel", 14, group, emit_print=False)
        self.chamf_box(x_front + 0.80, y_floor + 0.18, -half_w + 0.22, x_front + 1.18, y_belt - 0.06, half_w - 0.22, M_DARK_INT, "int_seats_f", 0.03, group, emit_print=False)
        if crew:
            self.chamf_box(x_back - 0.72, y_floor + 0.18, -half_w + 0.22, x_back - 0.28, y_belt - 0.06, half_w - 0.22, M_DARK_INT, "int_seats_c", 0.03, group, emit_print=False)
        self.box(x_front + 0.50, y_belt - 0.12, -0.06, x_front + 0.56, y_belt + 0.04, 0.12, M_TEAL, "int_wot_tablet", group, emit_print=False)

    def add_plinth_std_1x1(self, group: str = "plinth", scale_x: float = 1.0, scale_z: float = 1.0) -> None:
        """Exact PLINTH-STD-1X1 (1,000 x 920 x 100 mm / 2U) datum base (supports 2x1 / 1x2 scaled footprints)."""
        hx = 0.50 * scale_x
        hz = 0.46 * scale_z
        self.chamf_box(-hx, 0.00, -hz, hx, 0.024, hz, M_AL5083, "plinth_floor", 0.008, group)
        self.chamf_box(-hx, 0.080, -hz, hx, 0.102, hz, M_DIAMOND, "plinth_top_deck", 0.008, group)
        # Side skirt rails w/ forklift tunnel notches
        for sx in (-hx + 0.005, hx - 0.035):
            self.box(sx, 0.022, -hz + 0.005, sx + 0.030, 0.082, -hz + 0.15, M_AL5083, f"prx_a_{int(sx*100)}", group)
            self.box(sx, 0.022, -0.14, sx + 0.030, 0.082, 0.14, M_AL5083, f"prx_m_{int(sx*100)}", group)
            self.box(sx, 0.022, hz - 0.15, sx + 0.030, 0.082, hz - 0.005, M_AL5083, f"prx_b_{int(sx*100)}", group)
        for sz in (-hz + 0.005, hz - 0.035):
            self.box(-hx + 0.02, 0.022, sz, -hx + 0.20, 0.082, sz + 0.030, M_AL5083, f"pzl_{int(sz*100)}", group)
            self.box(-0.14, 0.022, sz, 0.14, 0.082, sz + 0.030, M_AL5083, f"pzm_{int(sz*100)}", group)
            self.box(hx - 0.20, 0.022, sz, hx - 0.02, 0.082, sz + 0.030, M_AL5083, f"pzr_{int(sz*100)}", group)
        # Dark recessed tunnel sleeves
        for cz in (-0.225, 0.225):
            self.box(-hx + 0.02, 0.024, cz - 0.075, hx - 0.02, 0.078, cz + 0.075, M_HT540, f"ftun_{int(cz*100)}", group, emit_print=False)
        # 4x hardened corner castings + Ø24mm shear-pin bushes
        for cx in (-hx + 0.045, hx - 0.045):
            for cz in (-hz + 0.045, hz - 0.045):
                self.chamf_box(cx - 0.048, -0.002, cz - 0.048, cx + 0.048, 0.106, cz + 0.048, M_HT540, f"cc_{int(cx*100)}_{int(cz*100)}", 0.008, group)
                self.cyl_axis("y", cx, cz, -0.006, 0.022, 0.018, M_SS316L, f"sb_{int(cx*100)}_{int(cz*100)}", 10, group)
        # Gather-cone receivers (inboard spine Z=-hz)
        for gx in (-hx + 0.12, hx - 0.12):
            self.cyl_axis("z", gx, 0.052, -hz - 0.018, -hz + 0.015, 0.024, M_SS316L, f"gc_{int(gx*100)}", 12, group)
        # BLK-PRI-IP68 + INT-SAC-ELC electrical ZIF window
        self.chamf_box(-0.12, 0.09, -hz - 0.012, 0.12, 0.215, -hz + 0.018, M_HT540, "blk_pri", 0.006, group)
        self.box(-0.08, 0.11, -hz - 0.016, 0.08, 0.195, -hz - 0.002, M_AMBER, "sac_elc", group)
        for px in (-0.055, -0.018, 0.018, 0.055):
            self.cyl_axis("z", px, 0.152, -hz - 0.026, -hz - 0.008, 0.008, M_BRASS, f"zp_{int(px*1000)}", 8, group, emit_print=False)
        # INT-SAC-FLD dry-break fluid plate
        self.box(0.16, 0.10, -hz - 0.014, 0.32, 0.19, -hz + 0.008, M_COBALT, "sac_fld", group)
        for fx in (0.20, 0.24, 0.28):
            self.cyl_axis("z", fx, 0.145, -hz - 0.028, -hz - 0.008, 0.012, M_BRASS, f"fn_{int(fx*100)}", 8, group, emit_print=False)
        # Outboard AprilTags, static pad & Tri-State LED
        for tx in (-hx + 0.11, hx - 0.11):
            self.box(tx - 0.036, 0.030, hz - 0.004, tx + 0.036, 0.084, hz + 0.008, M_TAG, f"tag_{int(tx*100)}", group, emit_print=False)
        self.cyl_axis("z", 0.0, 0.056, hz - 0.006, hz + 0.014, 0.034, M_BRASS, "static_pad", 14, group)
        self.cyl_axis("z", 0.0, 0.056, hz - 0.008, hz + 0.004, 0.044, M_CHEVRON, "static_ring", 14, group, emit_print=False)
        self.cyl_axis("z", -hx + 0.18, 0.056, hz - 0.006, hz + 0.014, 0.016, M_LED_GRN, "led_tri", 10, group, emit_print=False)
        # Retractable ULD roller strips
        for rz in (-hz + 0.095, hz - 0.095):
            self.box(-hx + 0.08, -0.008, rz - 0.022, hx - 0.08, 0.006, rz + 0.022, M_SS316L, f"uld_{int(rz*100)}", group, emit_print=False)

    def build_vibe(self, out_file: str, emit_blueprint: bool = True) -> str:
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
            f'    title: "{self.safe_title}",\n'
            f"    parts: [\n" + ",\n".join(defs) + "\n    ]\n"
            f"}});"
        )
        files = [f'    {{ key: "{out_file}", resource: asm.container_10d }}']
        if emit_blueprint:
            lines.append(
                f'let bp = capability.invoke("hypermedia.discourse.project_hlr_blueprint_svg", {{\n'
                f'    source_10d: asm.container_10d, title: "{self.safe_title}", width: 1188, height: 840\n'
                f"}});"
            )
            files.append(f'    {{ key: "{self.slug}.svg", resource: bp.asset }}')
        lines.append("let mut asset = { files: [\n" + ",\n".join(files) + "\n] };")
        lines.append("")
        return "\n".join(lines)

    def write_multipart_3mf(self, out_3mf: Path, scale: float = 1.0 / 24.0, metadata: dict | None = None) -> tuple[int, list[str]]:
        """Write a clean multi-object watertight 3MF Core archive (millimetres) with
        each functional sub-assembly as an individual printable <object> laid flat on Z=0."""
        scale_mm = scale * 1000.0
        objects_xml = []
        build_items = []
        obj_id = 1
        total_tris = 0
        emitted_names: list[str] = []
        # Compute plate stride from widest sub-assembly X span so parts never overlap
        raw_groups: list[tuple[str, list[tuple[float, float, float]], list[tuple[int, int, int]], float, float, float]] = []
        for gname, chunks in self.print_groups.items():
            all_v: list[tuple[float, float, float]] = []
            all_t: list[tuple[int, int, int]] = []
            min_z = 1e9
            min_x = 1e9
            max_x = -1e9
            for vs, ts in chunks:
                base = len(all_v)
                for vx, vy, vz in vs:
                    sx, sy, sz = vx * scale_mm, vz * scale_mm, vy * scale_mm  # Z-up for slicers
                    all_v.append((sx, sy, sz))
                    if sz < min_z:
                        min_z = sz
                    if sx < min_x:
                        min_x = sx
                    if sx > max_x:
                        max_x = sx
                for a, b, c in ts:
                    all_t.append((base + a, base + b, base + c))
            if not all_t:
                continue
            raw_groups.append((gname, all_v, all_t, min_x, max_x, min_z))

        # Place multi-part sub-assemblies cleanly along X with 6 mm margin
        cursor_x = 0.0
        total_w = sum((g[4] - g[3]) + 6.0 for g in raw_groups) - (6.0 if raw_groups else 0.0)
        cursor_x = -total_w * 0.5
        for gname, all_v, all_t, min_x, max_x, min_z in raw_groups:
            w = max_x - min_x
            ox = cursor_x - min_x if len(raw_groups) > 1 else 0.0
            cursor_x += w + 6.0
            vxml = "".join(f'<vertex x="{x + ox:.3f}" y="{y:.3f}" z="{z - min_z:.3f}"/>' for x, y, z in all_v)
            txml = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in all_t)
            objects_xml.append(
                f'<object id="{obj_id}" name="{self.slug}__{gname}" type="model">'
                f'<mesh><vertices>{vxml}</vertices><triangles>{txml}</triangles></mesh></object>'
            )
            build_items.append(f'<item objectid="{obj_id}"/>')
            obj_id += 1
            total_tris += len(all_t)
            emitted_names.append(gname)

        safe_xml_title = self.safe_title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        model_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
            f'  <metadata name="Title">{safe_xml_title} (1:24 Multi-Part Print Kit)</metadata>\n'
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
            "parts": emitted_names,
            "partCount": len(emitted_names),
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
        return total_tris, emitted_names


def _save_lean_thumb(src_png: Path, dest_png: Path, max_px: int = 384) -> int:
    """Convert raw 2048x2048 RGBA Vulkan preview into a crisp 384x384 RGB PNG (~25-45 KB)
    so 218 thumbnails total ~8 MiB instead of 1+ GiB."""
    im = Image.open(src_png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (226, 232, 240, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB")
    comp.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
    dest_png.parent.mkdir(parents=True, exist_ok=True)
    comp.save(dest_png, format="PNG", optimize=True)
    return dest_png.stat().st_size


def run_synth(
    builder: IndustrialCadBuilder,
    out_10d_name: str,
    dest_files: list[Path],
    *,
    scratch_root: Path,
    bp_dest: Path | None = None,
    thumb_dest: Path | None = None,
    print_3mf_dest: Path | None = None,
    thumb_max_px: int = 384,
    emit_blueprint: bool = True,
    render_preview: bool = True,
    keep_raw_previews: bool = False,
) -> dict:
    run_dir = scratch_root / builder.slug
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    vibe_path = run_dir / f"{builder.slug}.vibe"
    vibe_path.write_text(builder.build_vibe(out_10d_name, emit_blueprint=emit_blueprint), encoding="utf-8")
    export_dir = run_dir / "export"
    hmc_path = run_dir / f"{builder.slug}.hmc"
    proc = subprocess.run(
        [
            str(SYNTH_EXE), "produce", "--quality-profile", "production16",
            "--source", str(vibe_path), "--out", str(hmc_path), "--export-dir", str(export_dir),
        ],
        capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Synth produce failed for {builder.slug}:\n{proc.stdout[-1200:]}\n{proc.stderr[-1200:]}")

    vproc = subprocess.run(
        [str(SYNTH_EXE), "verify-outputs", str(export_dir)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    rep = json.loads(vproc.stdout)
    checks_10d = [x for x in rep.get("format_checks", []) if x["format"] == "10d"]
    if not checks_10d or checks_10d[0]["status"] != "pass":
        raise RuntimeError(f"verify-outputs failed for {builder.slug}: {checks_10d}")
    metrics = checks_10d[0]["metrics"]

    built_10d = next(export_dir.rglob("*.10d"))
    raw_10d_bytes = built_10d.read_bytes()
    sha = hashlib.sha256(raw_10d_bytes).hexdigest()
    for df in dest_files:
        df.parent.mkdir(parents=True, exist_ok=True)
        df.write_bytes(raw_10d_bytes)
    if bp_dest and emit_blueprint:
        svgs = list(export_dir.rglob("*.svg"))
        if svgs:
            bp_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(svgs[0], bp_dest)

    prev_pngs: list[Path] = []
    if render_preview:
        prev_dir = run_dir / "preview"
        pproc = subprocess.run(
            [str(SYNTH_EXE), "preview", "--asset", str(built_10d), "--out", str(prev_dir)],
            capture_output=True, text=True, encoding="utf-8",
        )
        if pproc.returncode == 0:
            prev_pngs = sorted(prev_dir.rglob("*.png"))
            hero_png = next((p for p in prev_pngs if "three-quarter" in p.name), prev_pngs[0] if prev_pngs else None)
            if thumb_dest and hero_png:
                _save_lean_thumb(hero_png, thumb_dest, max_px=thumb_max_px)

    print_tris = 0
    print_parts: list[str] = []
    if print_3mf_dest:
        print_tris, print_parts = builder.write_multipart_3mf(
            print_3mf_dest, metadata={"sha256_10d": sha},
        )

    result = {
        "slug": builder.slug,
        "metrics": metrics,
        "bytes_10d": len(raw_10d_bytes),
        "sha256": sha,
        "hmc": str(hmc_path),
        "built_10d": str(built_10d),
        "previews": [str(p) for p in prev_pngs],
        "print_3mf": str(print_3mf_dest) if print_3mf_dest else None,
        "print_tris": print_tris,
        "print_parts": print_parts,
    }
    if not keep_raw_previews and render_preview and prev_pngs:
        for p in prev_pngs:
            try:
                p.unlink()
            except OSError:
                pass
        result["previews"] = []
    return result


def write_poiesis_package(slug: str, title: str, summary: str, info: dict) -> None:
    """Publish a generic real-world vehicle/host to C:/github/poiesis/<slug>/ (CC BY-NC-ND 4.0)."""
    pdir = POIESIS_ROOT / slug
    pdir.mkdir(parents=True, exist_ok=True)
    for sub in ("dist", "source", "previews", "dossier"):
        (pdir / sub).mkdir(exist_ok=True)
    shutil.copy2(info["built_10d"], pdir / "dist" / f"{slug}.10d")
    shutil.copy2(info["hmc"], pdir / "dist" / f"{slug}.hmc")
    for p in info["previews"]:
        pp = Path(p)
        if pp.exists():
            shutil.copy2(pp, pdir / "previews" / pp.name)
    safe_title = title.replace('"', "'")
    manifest = (
        "schema: yaml-ld-q42/v2\n"
        f"'@id': https://qualia.poiesis.org/entities/{slug}\n"
        "'@type': HypermediaAssetManifest\n"
        f"name: {slug}\n"
        f'title: "{safe_title}"\n'
        "domain: made_world\n"
        "fiction: false\n"
        "dcterms:creator: Timothy Charles Holborn\n"
        "dcterms:license: CC-BY-NC-ND-4.0\n"
        "human_rights_governance:\n"
        "  agreement_basis: Permissive Commons and UDHR Article 27(2) / ICESCR Article 15(1)(c)\n"
        "  moral_rights_protected: true\n"
        "artifacts:\n"
        f"  primary_10d: dist/{slug}.10d\n"
        f"  hmc: dist/{slug}.hmc\n"
    )
    (pdir / "manifest.q42.yaml").write_text(manifest, encoding="utf-8")
    (pdir / "LICENSE").write_text(
        "Copyright (c) 2026 Timothy Charles Holborn\n"
        "https://www.linkedin.com/in/ubiquitous/ | timothy.holborn@gmail.com\n"
        "License: Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)\n",
        encoding="utf-8",
    )
    (pdir / "README.md").write_text(f"# {slug}\n\n{summary}\n\nLicensed under CC BY-NC-ND 4.0.\n", encoding="utf-8")
