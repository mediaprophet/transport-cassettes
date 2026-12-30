#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate high-detail multi-material VibeScript (.vibe) CAD recipes (Phase 2)
for the Transport Cassettes Pure-QualiaDB WASM 3D Sandbox (WebGPU + WebGL2)
using Synth's native `hypermedia.manifold.sweep_assembly_profile` morphism.

Outputs (33 custom pure .10d v2 assets + 3 .hmc bundles, zero .glb):
  - recipes/game/trucks_and_racks.vibe  (5 dedicated sculpted cabs, 5 racks, 4 Layer-4 crowns/gates)
  - recipes/game/cassettes_kit.vibe     (12 detailed hero cassette archetypes on PLINTH-STD-1X1)
  - recipes/game/environments_kit.vibe  (7 environment setpieces incl. moored trawler, eucalypts, fire pad)

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
"""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "recipes" / "game"


class VibeAssemblyBuilder:
    def __init__(self, header_comment: str):
        self.lines = [
            f"// {header_comment}",
            "// Real-scale metres (+Y up, X longitudinal, Z transverse).",
            "// Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons",
            "",
            'requires [capability("capability.invoke")];',
            "",
        ]
        self._n = 0
        self._exports: list[tuple[str, str]] = []
        self._parts: list[dict] = []

    def _id(self, prefix: str) -> str:
        self._n += 1
        return f"{prefix}_{self._n}"

    def begin_asset(self) -> None:
        self._parts = []

    def _add_part(self, var: str, key: str, rgba: tuple[float, float, float, float], roughness: float, metallic: float, shading: str = "flat") -> None:
        self._parts.append({
            "var": var,
            "key": key,
            "rgba": rgba,
            "roughness": roughness,
            "metallic": metallic,
            "shading": shading,
        })

    def box(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        color: tuple[float, float, float, float],
        roughness: float = 0.55,
        metallic: float = 0.15,
        part_key: str | None = None,
    ) -> str:
        v = self._id("bx")
        k = part_key or v
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [\n"
            f"        [[{x0:.4f}, {y0:.4f}, {z0:.4f}], [{x1:.4f}, {y0:.4f}, {z0:.4f}], [{x1:.4f}, {y0:.4f}, {z1:.4f}], [{x0:.4f}, {y0:.4f}, {z1:.4f}]],\n"
            f"        [[{x0:.4f}, {y1:.4f}, {z0:.4f}], [{x1:.4f}, {y1:.4f}, {z0:.4f}], [{x1:.4f}, {y1:.4f}, {z1:.4f}], [{x0:.4f}, {y1:.4f}, {z1:.4f}]]\n"
            f'    ], interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(v, k, color, roughness, metallic, "flat")
        return v

    def taper_box(
        self,
        bot: tuple[float, float, float, float, float],
        top: tuple[float, float, float, float, float],
        color: tuple[float, float, float, float],
        roughness: float = 0.45,
        metallic: float = 0.2,
        part_key: str | None = None,
    ) -> str:
        bx0, bx1, by, bz0, bz1 = bot
        tx0, tx1, ty, tz0, tz1 = top
        v = self._id("tp")
        k = part_key or v
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [\n"
            f"        [[{bx0:.4f}, {by:.4f}, {bz0:.4f}], [{bx1:.4f}, {by:.4f}, {bz0:.4f}], [{bx1:.4f}, {by:.4f}, {bz1:.4f}], [{bx0:.4f}, {by:.4f}, {bz1:.4f}]],\n"
            f"        [[{tx0:.4f}, {ty:.4f}, {tz0:.4f}], [{tx1:.4f}, {ty:.4f}, {tz0:.4f}], [{tx1:.4f}, {ty:.4f}, {tz1:.4f}], [{tx0:.4f}, {ty:.4f}, {tz1:.4f}]]\n"
            f'    ], interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(v, k, color, roughness, metallic, "flat")
        return v

    def cyl_y(
        self,
        cx: float, cz: float, y0: float, y1: float, r: float,
        color: tuple[float, float, float, float],
        roughness: float = 0.4,
        metallic: float = 0.65,
        segs: int = 12,
        part_key: str | None = None,
    ) -> str:
        pts0, pts1 = [], []
        for i in range(segs):
            a = (i / segs) * math.tau
            px, pz = cx + math.cos(a) * r, cz + math.sin(a) * r
            pts0.append(f"[{px:.4f}, {y0:.4f}, {pz:.4f}]")
            pts1.append(f"[{px:.4f}, {y1:.4f}, {pz:.4f}]")
        v = self._id("cy")
        k = part_key or v
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [[{', '.join(pts0)}], [{', '.join(pts1)}]],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(v, k, color, roughness, metallic, "smooth")
        return v

    def cyl_x(
        self,
        cy: float, cz: float, x0: float, x1: float, r: float,
        color: tuple[float, float, float, float],
        roughness: float = 0.4,
        metallic: float = 0.55,
        segs: int = 14,
        part_key: str | None = None,
    ) -> str:
        pts0, pts1 = [], []
        for i in range(segs):
            a = (i / segs) * math.tau
            py, pz = cy + math.sin(a) * r, cz + math.cos(a) * r
            pts0.append(f"[{x0:.4f}, {py:.4f}, {pz:.4f}]")
            pts1.append(f"[{x1:.4f}, {py:.4f}, {pz:.4f}]")
        v = self._id("cx")
        k = part_key or v
        self.lines.append(
            f'let {v} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [[{', '.join(pts0)}], [{', '.join(pts1)}]],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(v, k, color, roughness, metallic, "smooth")
        return v

    def wheel_z(
        self,
        cx: float, cy: float, z0: float, z1: float, r: float,
        tire_color: tuple[float, float, float, float] = (0.07, 0.07, 0.08, 1.0),
        hub_color: tuple[float, float, float, float] = (0.76, 0.78, 0.82, 1.0),
        segs: int = 16,
        part_key: str | None = None,
    ) -> None:
        pts0, pts1, h0, h1 = [], [], [], []
        hr = r * 0.54
        for i in range(segs):
            a = (i / segs) * math.tau
            px, py = cx + math.cos(a) * r, cy + math.sin(a) * r
            hx, hy = cx + math.cos(a) * hr, cy + math.sin(a) * hr
            pts0.append(f"[{px:.4f}, {py:.4f}, {z0:.4f}]")
            pts1.append(f"[{px:.4f}, {py:.4f}, {z1:.4f}]")
            h0.append(f"[{hx:.4f}, {hy:.4f}, {z0 - 0.015:.4f}]")
            h1.append(f"[{hx:.4f}, {hy:.4f}, {z1 + 0.015:.4f}]")
        vt, vh = self._id("tr"), self._id("hb")
        pk = part_key or vt
        self.lines.append(
            f'let {vt} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [[{', '.join(pts0)}], [{', '.join(pts1)}]],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(vt, f"{pk}_tyre", tire_color, 0.88, 0.0, "smooth")
        self.lines.append(
            f'let {vh} = capability.invoke("hypermedia.manifold.loft", {{\n'
            f"    sections: [[{', '.join(h0)}], [{', '.join(h1)}]],\n"
            f'    interpolation: "linear", samples: 1, caps: true\n'
            f"}});"
        )
        self._add_part(vh, f"{pk}_hub", hub_color, 0.28, 0.86, "smooth")

    def seal_asset(self, slug: str, title: str) -> None:
        asm_var = f"asm_{slug.replace('-', '_')}"
        defs = []
        for p in self._parts:
            r, g, b, a = p["rgba"]
            defs.append(
                f'        {{ key: "{p["key"]}", mesh: {p["var"]}, semantic_id: "{slug}#{p["key"]}", '
                f'color: [{r:.3f}, {g:.3f}, {b:.3f}, {a:.3f}], roughness: {p["roughness"]:.2f}, '
                f'metallic: {p["metallic"]:.2f}, shading: "{p["shading"]}" }}'
            )
        self.lines.append(
            f'let {asm_var} = capability.invoke("hypermedia.manifold.sweep_assembly_profile", {{\n'
            f'    title: "{title}",\n'
            f"    parts: [\n" + ",\n".join(defs) + "\n    ]\n"
            f"}});"
        )
        self.lines.append("")
        self._exports.append((f"{slug}.10d", f"{asm_var}.container_10d"))
        self._parts = []

    def text(self) -> str:
        out = list(self.lines)
        out.append("let mut asset = { files: [")
        for i, (fname, res) in enumerate(self._exports):
            comma = "," if i < len(self._exports) - 1 else ""
            out.append(f'    {{ key: "{fname}", resource: {res} }}{comma}')
        out.append("] };")
        out.append("")
        return "\n".join(out)


# Reusable PBR linear colour palette
C_WHITE = (0.93, 0.94, 0.96, 1.0)
C_PEARL = (0.87, 0.90, 0.93, 1.0)
C_SLATE = (0.28, 0.32, 0.38, 1.0)
C_DARK = (0.11, 0.12, 0.15, 1.0)
C_STEEL = (0.52, 0.56, 0.62, 1.0)
C_ALUM = (0.74, 0.77, 0.82, 1.0)
C_GLASS = (0.09, 0.22, 0.34, 1.0)
C_YELLOW = (0.95, 0.74, 0.12, 1.0)
C_ORANGE = (0.92, 0.44, 0.08, 1.0)
C_RED = (0.82, 0.18, 0.14, 1.0)
C_BLUE = (0.16, 0.46, 0.78, 1.0)
C_NAVY = (0.10, 0.24, 0.42, 1.0)
C_WATER = (0.18, 0.62, 0.86, 1.0)
C_SOLAR = (0.09, 0.18, 0.42, 1.0)
C_GREEN = (0.16, 0.60, 0.36, 1.0)
C_EUCALYPT = (0.24, 0.39, 0.26, 1.0)
C_EUCALYPT_LT = (0.31, 0.47, 0.31, 1.0)
C_BARK = (0.38, 0.31, 0.25, 1.0)
C_OLIVE = (0.34, 0.44, 0.30, 1.0)
C_TEAL = (0.14, 0.52, 0.56, 1.0)
C_TARMAC = (0.22, 0.24, 0.27, 1.0)
C_CONCRETE = (0.62, 0.63, 0.60, 1.0)
C_DIRT = (0.56, 0.42, 0.30, 1.0)
C_TIMBER = (0.48, 0.33, 0.20, 1.0)
C_ROOF_GN = (0.16, 0.32, 0.22, 1.0)
C_GOLD = (0.88, 0.68, 0.18, 1.0)
C_LAMP = (1.0, 0.96, 0.82, 1.0)
C_HULL = (0.12, 0.30, 0.48, 1.0)


def build_trucks_and_racks() -> str:
    vb = VibeAssemblyBuilder("Transport Cassettes Game Phase 2 — 5 Dedicated Sculpted Cabs, 5 Racks & 4 Layer-4 Crowns")

    def add_cab(
        slug: str,
        title: str,
        cab_len: float,
        cab_w: float,
        cab_h: float,
        rail_len: float,
        rail_w: float,
        wheel_r: float,
        axles_x: list[float],
        cab_col: tuple,
        is_crew: bool = False,
        has_snorkel: bool = False,
        dual_rear_stack: bool = False,
    ):
        vb.begin_asset()
        hw, rhw = cab_w * 0.5, rail_w * 0.5
        ay = wheel_r
        # Longitudinal chassis rails flush under full rack length (cab rear bulkhead sits at x=0.00)
        vb.box(-cab_len - 0.04, ay + 0.17, -rhw - 0.07, rail_len, ay + 0.36, -rhw + 0.07, C_DARK, 0.65, 0.48, "rail_l")
        vb.box(-cab_len - 0.04, ay + 0.17, rhw - 0.07, rail_len, ay + 0.36, rhw + 0.07, C_DARK, 0.65, 0.48, "rail_r")
        xms = [-cab_len + 0.20, -0.18, rail_len * 0.5, rail_len - 0.22]
        for idx, cx in enumerate(xms):
            vb.box(cx - 0.08, ay + 0.16, -rhw - 0.05, cx + 0.08, ay + 0.38, rhw + 0.05, C_SLATE, 0.62, 0.48, f"xmem_{idx}")

        # Lower cab body flush at x = 0.00 (ZERO gap to rack!)
        cb = ay + 0.34
        vb.box(-cab_len, cb, -hw, 0.00, cb + cab_h * 0.52, hw, cab_col, 0.30, 0.18, "cab_lower")
        # Gently tapered upper greenhouse
        vb.taper_box(
            (-cab_len, 0.00, cb + cab_h * 0.49, -hw + 0.03, hw - 0.03),
            (-cab_len + 0.32, -0.02, cb + cab_h, -hw + 0.11, hw - 0.11),
            cab_col, 0.30, 0.18, "cab_upper",
        )
        # Windscreen glazing & side windows (crew cab gets rear quarter windows)
        vb.taper_box(
            (-cab_len - 0.02, -cab_len + 0.10, cb + cab_h * 0.53, -hw + 0.11, hw - 0.11),
            (-cab_len + 0.26, -cab_len + 0.36, cb + cab_h * 0.90, -hw + 0.17, hw - 0.17),
            C_GLASS, 0.10, 0.35, "windscreen",
        )
        side_rear = -0.14 if is_crew else -cab_len * 0.34
        vb.box(-cab_len + 0.26, cb + cab_h * 0.54, -hw + 0.01, side_rear, cb + cab_h * 0.87, hw - 0.01, C_GLASS, 0.10, 0.35, "side_glass")
        if is_crew:
            # Door pillar divider
            vb.box(-cab_len * 0.52, cb + cab_h * 0.52, -hw - 0.01, -cab_len * 0.46, cb + cab_h * 0.89, hw + 0.01, cab_col, 0.30, 0.18, "b_pillar")

        # Radiator grille slats
        vb.box(-cab_len - 0.04, cb + 0.08, -hw * 0.58, -cab_len + 0.02, cb + cab_h * 0.42, hw * 0.58, C_DARK, 0.55, 0.45, "grille")
        for gi in range(3):
            gy = cb + 0.14 + gi * 0.12
            vb.box(-cab_len - 0.055, gy, -hw * 0.50, -cab_len - 0.02, gy + 0.04, hw * 0.50, C_ALUM, 0.28, 0.82, f"slat_{gi}")

        # Twin-hoop heavy bullbar, bumper & headlights
        vb.box(-cab_len - 0.20, cb - 0.09, -hw + 0.03, -cab_len + 0.04, cb + 0.22, hw - 0.03, C_ALUM, 0.28, 0.86, "bumper")
        vb.box(-cab_len - 0.21, cb + 0.20, -hw * 0.62, -cab_len - 0.13, cb + 0.68, -hw * 0.50, C_ALUM, 0.26, 0.88, "bull_l")
        vb.box(-cab_len - 0.21, cb + 0.20, hw * 0.50, -cab_len - 0.13, cb + 0.68, hw * 0.62, C_ALUM, 0.26, 0.88, "bull_r")
        vb.box(-cab_len - 0.21, cb + 0.58, -hw * 0.64, -cab_len - 0.13, cb + 0.68, hw * 0.64, C_ALUM, 0.26, 0.88, "bull_top")
        vb.box(-cab_len - 0.06, cb + 0.12, -hw + 0.12, -cab_len + 0.02, cb + 0.29, -hw + 0.42, C_LAMP, 0.18, 0.10, "lamp_l")
        vb.box(-cab_len - 0.06, cb + 0.12, hw - 0.42, -cab_len + 0.02, cb + 0.29, hw - 0.12, C_LAMP, 0.18, 0.10, "lamp_r")
        vb.box(-cab_len - 0.06, cb + 0.14, -hw + 0.03, -cab_len + 0.02, cb + 0.27, -hw + 0.13, C_ORANGE, 0.22, 0.10, "ind_l")
        vb.box(-cab_len - 0.06, cb + 0.14, hw - 0.13, -cab_len + 0.02, cb + 0.27, hw - 0.03, C_ORANGE, 0.22, 0.10, "ind_r")

        # Side mirrors on twin stalks
        mx = -cab_len + 0.18
        my = cb + cab_h * 0.68
        vb.box(mx - 0.04, my - 0.03, -hw - 0.20, mx + 0.04, my + 0.03, -hw + 0.02, C_DARK, 0.5, 0.5, "mir_arm_l")
        vb.box(mx - 0.05, my - 0.18, -hw - 0.24, mx + 0.05, my + 0.14, -hw - 0.15, C_DARK, 0.45, 0.3, "mir_l")
        vb.box(mx - 0.04, my - 0.03, hw - 0.02, mx + 0.04, my + 0.03, hw + 0.20, C_DARK, 0.5, 0.5, "mir_arm_r")
        vb.box(mx - 0.05, my - 0.18, hw + 0.15, mx + 0.05, my + 0.14, hw + 0.24, C_DARK, 0.45, 0.3, "mir_r")

        # Cab entry steps
        vb.box(-cab_len + 0.32, ay + 0.04, -hw - 0.06, -cab_len + 0.86, ay + 0.13, -hw + 0.12, C_ALUM, 0.4, 0.78, "step_l")
        vb.box(-cab_len + 0.32, ay + 0.04, hw - 0.12, -cab_len + 0.86, ay + 0.13, hw + 0.06, C_ALUM, 0.4, 0.78, "step_r")

        # Optional 4x4 snorkel & heavy exhaust stacks behind cab
        if has_snorkel:
            vb.cyl_y(-0.10, hw + 0.06, cb + 0.18, cb + cab_h + 0.26, 0.055, C_DARK, 0.65, 0.2, 10, "snorkel")
            vb.box(-0.20, cb + cab_h + 0.20, hw - 0.02, -0.02, cb + cab_h + 0.34, hw + 0.14, C_DARK, 0.6, 0.2, "snorkel_head")
        if dual_rear_stack:
            vb.cyl_y(-0.08, -hw + 0.14, cb + 0.20, cb + cab_h + 0.52, 0.065, C_ALUM, 0.26, 0.88, 10, "stack_l")
            vb.cyl_y(-0.08, hw - 0.14, cb + 0.20, cb + cab_h + 0.52, 0.065, C_ALUM, 0.26, 0.88, 10, "stack_r")

        # Fuel tank & 48 V chassis auxiliary box between front and rear axles
        tx0 = min(-0.08, axles_x[0] + wheel_r + 0.30)
        vb.box(tx0 - 0.45, ay + 0.02, -hw, tx0 + 0.35, ay + 0.38, -rhw - 0.06, C_STEEL, 0.42, 0.68, "fuel_tank")
        vb.box(tx0 - 0.45, ay + 0.02, rhw + 0.06, tx0 + 0.35, ay + 0.38, hw, C_YELLOW, 0.38, 0.22, "aux_bat")

        # Roof aero fairing & amber LED beacon bar
        vb.taper_box(
            (-cab_len + 0.46, -0.08, cb + cab_h - 0.02, -hw * 0.64, hw * 0.64),
            (-cab_len + 0.72, -0.10, cb + cab_h + 0.18, -hw * 0.56, hw * 0.56),
            C_SLATE, 0.38, 0.28, "roof_fairing",
        )
        vb.box(-cab_len + 0.48, cb + cab_h + 0.15, -hw * 0.48, -cab_len + 0.72, cb + cab_h + 0.26, hw * 0.48, C_ORANGE, 0.20, 0.10, "beacon_bar")

        # Wheel arches & axles/wheels
        for idx, ax in enumerate(axles_x):
            vb.cyl_x(ay, 0.0, ax - 0.07, ax + 0.07, 0.09, C_DARK, 0.6, 0.6, 8, f"axle_{idx}")
            vb.box(ax - 0.07, ay - 0.07, -hw + 0.06, ax + 0.07, ay + 0.07, hw - 0.06, C_DARK, 0.6, 0.6, f"axbar_{idx}")
            vb.wheel_z(ax, ay, -hw - 0.10, -hw + 0.24, wheel_r, part_key=f"whl_l_{idx}")
            vb.wheel_z(ax, ay, hw - 0.24, hw + 0.10, wheel_r, part_key=f"whl_r_{idx}")
            # Rear axle mudguards for neatness
            if ax > 0.2:
                vb.box(ax - wheel_r - 0.06, ay + wheel_r - 0.02, -hw - 0.10, ax + wheel_r + 0.06, ay + wheel_r + 0.07, -hw + 0.26, C_DARK, 0.65, 0.25, f"fnd_l_{idx}")
                vb.box(ax - wheel_r - 0.06, ay + wheel_r - 0.02, hw - 0.26, ax + wheel_r + 0.06, ay + wheel_r + 0.07, hw + 0.10, C_DARK, 0.65, 0.25, f"fnd_r_{idx}")

        vb.seal_asset(slug, title)

    # 5 dedicated cabs with rear bulkhead at X=0.00 flush against rack front edge
    add_cab("truck-cab-n45", "Urban Light 4x2 Cab-Chassis (RACK-N45)", 1.65, 1.84, 1.62, 2.12, 0.72, 0.36, [-0.88, 1.56], C_WHITE)
    add_cab("truck-cab-n80", "Tactical 4x4 Crew Cab-Chassis (REF-PLT-01)", 2.25, 2.06, 1.82, 3.18, 0.85, 0.44, [-1.18, 2.26], C_WHITE, is_crew=True, has_snorkel=True)
    add_cab("truck-cab-f140", "Medium Vocational 4x2 Cab-Chassis (RACK-F140-M)", 2.10, 2.26, 1.94, 4.24, 0.84, 0.48, [-1.08, 3.12], C_PEARL, has_snorkel=True)
    add_cab("truck-cab-f240", "Heavy Intermodal 6x4 Cab-Chassis (RACK-F240-L)", 2.25, 2.38, 2.08, 6.38, 0.84, 0.50, [-1.16, 4.20, 5.50], C_PEARL, dual_rear_stack=True)
    add_cab("truck-cab-fy320", "Twin-Steer Flagship 8x4 Cab-Chassis (RACK-FY320-XL)", 2.40, 2.42, 2.16, 8.52, 0.84, 0.50, [-1.52, -0.32, 6.10, 7.42], (0.84, 0.88, 0.92, 1.0), dual_rear_stack=True)

    # 5 scalable modular rear-tray racks (centered at X=0, deck bottom Y=0.00, deck top Y=0.13)
    def add_rack(slug: str, title: str, cols: int, width_m: float):
        vb.begin_asset()
        pitch = 1.07
        total_l = cols * pitch + 0.10
        hl, hw = total_l * 0.5, width_m * 0.5
        vb.box(-hl, 0.00, -hw, hl, 0.13, hw, C_STEEL, 0.48, 0.65, "deck")
        vb.box(-hl + 0.05, 0.13, -0.11, hl - 0.05, 1.24, 0.11, C_YELLOW, 0.38, 0.25, "spine_bus")
        vb.box(-hl + 0.04, 1.22, -0.125, hl - 0.04, 1.32, 0.125, C_DARK, 0.50, 0.55, "spine_cap")
        for i in range(cols + 1):
            px = -cols * pitch * 0.5 + i * pitch
            vb.box(px - 0.045, 0.12, -hw + 0.02, px + 0.045, 1.40, -hw + 0.11, C_ALUM, 0.36, 0.72, f"post_l_{i}")
            vb.box(px - 0.045, 0.12, hw - 0.11, px + 0.045, 1.40, hw - 0.02, C_ALUM, 0.36, 0.72, f"post_r_{i}")
        vb.box(-hl, 1.38, -hw, hl, 1.48, -hw + 0.14, C_SLATE, 0.42, 0.60, "crown_l")
        vb.box(-hl, 1.38, hw - 0.14, hl, 1.48, hw, C_SLATE, 0.42, 0.60, "crown_r")
        vb.box(-hl, 1.18, -hw + 0.02, -hl + 0.10, 1.40, hw - 0.02, C_SLATE, 0.44, 0.55, "headboard")
        vb.box(hl - 0.08, -0.18, -hw + 0.06, hl + 0.06, 0.06, hw - 0.06, C_DARK, 0.60, 0.55, "underrun")
        vb.box(hl + 0.01, -0.02, -hw + 0.08, hl + 0.08, 0.11, -hw + 0.36, C_RED, 0.25, 0.10, "tail_l")
        vb.box(hl + 0.01, -0.02, hw - 0.36, hl + 0.08, 0.11, hw - 0.08, C_RED, 0.25, 0.10, "tail_r")
        vb.seal_asset(slug, title)

    add_rack("rack-n45-2x2", "RACK-N45 2x2 Modular Rear-Tray", 2, 1.95)
    add_rack("rack-n80-3x2", "RACK-N80-S 3x2 Modular Rear-Tray", 3, 2.16)
    add_rack("rack-f140-4x2", "RACK-F140-M 4x2 Modular Rear-Tray", 4, 2.45)
    add_rack("rack-f240-6x2", "RACK-F240-L 6x2 ISO-20ft Rear-Tray", 6, 2.48)
    add_rack("rack-fy320-8x2", "RACK-FY320-XL 8x2 Twin-Steer Rear-Tray", 8, 2.48)

    # Layer-4 Crown & Handling attachments
    vb.begin_asset()
    vb.box(-1.62, 1.46, -1.08, 1.62, 1.54, 1.08, C_ALUM, 0.32, 0.80, "frame")
    vb.box(-1.50, 1.54, -1.00, 1.50, 1.62, -0.08, C_SOLAR, 0.18, 0.30, "panel_l")
    vb.box(-1.50, 1.54, 0.08, 1.50, 1.62, 1.00, C_SOLAR, 0.18, 0.30, "panel_r")
    vb.seal_asset("crown-solar", "ROF-SOL-01 Gullwing Solar Canopy")

    vb.begin_asset()
    vb.box(-1.56, 1.48, -1.10, 1.56, 1.60, -0.96, C_ORANGE, 0.38, 0.55, "rail_l")
    vb.box(-1.56, 1.48, 0.96, 1.56, 1.60, 1.10, C_ORANGE, 0.38, 0.55, "rail_r")
    vb.box(-0.18, 1.52, -1.12, 0.18, 2.16, -0.94, C_YELLOW, 0.36, 0.50, "mast_l")
    vb.box(-0.18, 1.52, 0.94, 0.18, 2.16, 1.12, C_YELLOW, 0.36, 0.50, "mast_r")
    vb.box(-0.22, 2.02, -1.16, 0.22, 2.24, 1.16, C_YELLOW, 0.36, 0.50, "bridge")
    vb.box(-0.32, 1.76, -0.26, 0.32, 2.02, 0.26, C_DARK, 0.50, 0.65, "trolley")
    vb.cyl_y(0.0, 0.0, 1.46, 1.78, 0.04, C_ALUM, 0.35, 0.85, 8, "hook_cable")
    vb.seal_asset("crown-crane", "CRN-GNT-01 Overhead Telescopic Gantry")

    vb.begin_asset()
    vb.box(-1.66, 1.49, -1.14, 1.66, 1.61, -1.00, C_RED, 0.35, 0.55, "bar_l")
    vb.box(-1.66, 1.49, 1.00, 1.66, 1.61, 1.14, C_RED, 0.35, 0.55, "bar_r")
    vb.box(-1.68, 1.49, -1.14, -1.54, 1.61, 1.14, C_ALUM, 0.28, 0.85, "nozzle_f")
    vb.box(1.54, 1.49, -1.14, 1.68, 1.61, 1.14, C_ALUM, 0.28, 0.85, "nozzle_r")
    vb.cyl_y(0.0, 0.0, 1.42, 1.78, 0.16, C_RED, 0.32, 0.45, 12, "manifold")
    vb.seal_asset("crown-spray", "ROF-SPR-01 Bushfire Ember-Deluge Crown")

    vb.begin_asset()
    vb.box(1.56, 0.06, -1.14, 1.74, 1.54, -0.94, C_DARK, 0.55, 0.55, "post_l")
    vb.box(1.56, 0.06, 0.94, 1.74, 1.54, 1.14, C_DARK, 0.55, 0.55, "post_r")
    vb.box(1.54, 1.42, -1.16, 1.78, 1.62, 1.16, C_YELLOW, 0.36, 0.40, "header")
    vb.box(1.66, -0.22, -1.10, 2.02, 0.10, -0.94, C_YELLOW, 0.36, 0.40, "arm_l")
    vb.box(1.66, -0.22, 0.94, 2.02, 0.10, 1.10, C_YELLOW, 0.36, 0.40, "arm_r")
    vb.box(1.96, -0.34, -1.04, 2.52, -0.22, 1.04, C_STEEL, 0.50, 0.65, "ramp")
    vb.seal_asset("gate-straddle", "CYC-GAT-AFT Straddle Drop-Gate")

    return vb.text()


def build_cassettes_kit() -> str:
    vb = VibeAssemblyBuilder("Transport Cassettes Game Phase 2 — 12 Detailed Hero Cassette Archetypes")

    def add_plinth():
        vb.box(-0.50, 0.00, -0.46, 0.50, 0.10, 0.46, C_STEEL, 0.46, 0.72, "plinth_deck")
        vb.box(-0.52, 0.00, -0.48, 0.52, 0.14, -0.39, C_ALUM, 0.38, 0.80, "skid_n")
        vb.box(-0.52, 0.00, 0.39, 0.52, 0.14, 0.48, C_ALUM, 0.38, 0.80, "skid_s")
        vb.box(-0.18, 0.06, 0.44, 0.18, 0.24, 0.51, C_ORANGE, 0.36, 0.20, "zif_bulkhead")

    # 1. pod-reefer (corner bumpers, rear lock bars, condenser grille)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 1.06, 0.44, C_WHITE, 0.28, 0.08, "box")
    vb.box(-0.51, 1.04, -0.46, 0.51, 1.13, 0.46, C_BLUE, 0.34, 0.15, "cap")
    vb.box(-0.38, 0.70, -0.52, 0.38, 1.00, -0.42, C_SLATE, 0.45, 0.55, "condenser")
    vb.box(-0.32, 0.76, -0.535, 0.32, 0.84, -0.50, C_DARK, 0.60, 0.45, "louvre_1")
    vb.box(-0.32, 0.88, -0.535, 0.32, 0.96, -0.50, C_DARK, 0.60, 0.45, "louvre_2")
    vb.box(-0.49, 0.20, -0.45, 0.49, 0.32, 0.45, C_BLUE, 0.36, 0.15, "stripe")
    vb.box(-0.14, 0.16, -0.465, -0.10, 0.98, -0.43, C_ALUM, 0.28, 0.86, "lock_l")
    vb.box(0.10, 0.16, -0.465, 0.14, 0.98, -0.43, C_ALUM, 0.28, 0.86, "lock_r")
    vb.seal_asset("pod-reefer", "Cold-Chain Reefer Cassette (CLD-*)")

    # 2. pod-tank (16-seg barrel, stainless straps, fill dome & sight glass)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.42, 0.10, -0.38, -0.26, 0.44, 0.38, C_SLATE, 0.55, 0.55, "cradle_l")
    vb.box(0.26, 0.10, -0.38, 0.42, 0.44, 0.38, C_SLATE, 0.55, 0.55, "cradle_r")
    vb.cyl_x(0.54, 0.0, -0.46, 0.46, 0.37, C_WATER, 0.26, 0.28, 16, "tank_body")
    vb.cyl_x(0.54, 0.0, -0.30, -0.24, 0.385, C_ALUM, 0.24, 0.88, 16, "strap_l")
    vb.cyl_x(0.54, 0.0, 0.24, 0.30, 0.385, C_ALUM, 0.24, 0.88, 16, "strap_r")
    vb.cyl_y(0.0, 0.0, 0.86, 1.04, 0.17, C_ALUM, 0.26, 0.84, 12, "fill_dome")
    vb.cyl_y(0.0, -0.39, 0.28, 0.80, 0.03, C_WHITE, 0.18, 0.25, 8, "sight_glass")
    vb.seal_asset("pod-tank", "Baffled Fluid Tank Plinth (TNK-*/SDG-WTR-*)")

    # 3. pod-fire-pump (FIXED: 4 solid vertical corner stanchions + discharge valves & gauge!)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.46, 0.10, -0.42, 0.02, 0.78, 0.42, C_RED, 0.30, 0.20, "foam_tank")
    vb.box(0.02, 0.10, -0.34, 0.44, 0.42, 0.34, C_ALUM, 0.30, 0.80, "pump_block")
    vb.cyl_x(0.62, -0.21, 0.08, 0.44, 0.21, C_DARK, 0.65, 0.25, 14, "reel_l")
    vb.cyl_x(0.62, 0.21, 0.08, 0.44, 0.21, C_DARK, 0.65, 0.25, 14, "reel_r")
    # 4 vertical yellow roll-cage corner stanchions anchoring top rails solidly to plinth!
    for i, (sx, sz) in enumerate([(-0.44, -0.39), (0.44, -0.39), (-0.44, 0.39), (0.44, 0.39)]):
        vb.box(sx - 0.035, 0.10, sz - 0.035, sx + 0.035, 0.90, sz + 0.035, C_YELLOW, 0.36, 0.40, f"post_{i}")
    vb.box(-0.48, 0.84, -0.44, 0.48, 0.92, -0.34, C_YELLOW, 0.36, 0.40, "cage_l")
    vb.box(-0.48, 0.84, 0.34, 0.48, 0.92, 0.44, C_YELLOW, 0.36, 0.40, "cage_r")
    vb.box(-0.48, 0.84, -0.36, -0.38, 0.92, 0.36, C_YELLOW, 0.36, 0.40, "cage_f")
    vb.box(0.38, 0.84, -0.36, 0.48, 0.92, 0.36, C_YELLOW, 0.36, 0.40, "cage_b")
    vb.cyl_y(0.28, -0.36, 0.38, 0.56, 0.055, C_ALUM, 0.24, 0.88, 10, "valve_1")
    vb.cyl_y(0.14, -0.36, 0.38, 0.52, 0.045, C_RED, 0.30, 0.35, 10, "gauge_cap")
    vb.seal_asset("pod-fire-pump", "48V Rapid-Attack Bushfire Pump (FIR-*)")

    # 4. pod-workshop (drawers, silver handles, vice & work light)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 0.56, 0.44, C_SLATE, 0.46, 0.50, "lower_chest")
    vb.box(-0.46, 0.56, -0.40, 0.46, 0.84, 0.24, C_SLATE, 0.46, 0.50, "upper_chest")
    vb.box(-0.42, 0.22, -0.46, 0.42, 0.32, -0.40, C_YELLOW, 0.35, 0.30, "drawer_1")
    vb.box(-0.42, 0.38, -0.46, 0.42, 0.48, -0.40, C_YELLOW, 0.35, 0.30, "drawer_2")
    vb.box(-0.18, 0.26, -0.475, 0.18, 0.29, -0.45, C_ALUM, 0.28, 0.86, "hdl_1")
    vb.box(-0.18, 0.42, -0.475, 0.18, 0.45, -0.45, C_ALUM, 0.28, 0.86, "hdl_2")
    vb.box(-0.50, 0.52, -0.48, 0.50, 0.59, 0.46, C_TIMBER, 0.68, 0.0, "benchtop")
    vb.box(0.24, 0.59, -0.42, 0.40, 0.72, -0.26, C_RED, 0.40, 0.55, "bench_vice")
    vb.box(-0.36, 0.84, -0.34, 0.36, 0.90, -0.24, C_LAMP, 0.18, 0.10, "work_light")
    vb.seal_asset("pod-workshop", "Municipal Workshop & Tool Bay (WRK-*)")

    # 5. pod-clinical (dual-sided red cross emblem, step, awning & HVAC)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 1.18, 0.44, C_WHITE, 0.26, 0.05, "shell")
    vb.box(-0.30, 1.18, -0.32, 0.30, 1.34, 0.32, C_ALUM, 0.36, 0.68, "hvac")
    vb.box(-0.52, 1.14, -0.47, 0.52, 1.22, 0.47, C_TEAL, 0.34, 0.20, "trim")
    vb.box(-0.09, 0.62, -0.46, 0.09, 0.94, -0.42, C_RED, 0.30, 0.10, "cross_vf")
    vb.box(-0.25, 0.72, -0.46, 0.25, 0.84, -0.42, C_RED, 0.30, 0.10, "cross_hf")
    vb.box(-0.46, 0.62, -0.09, -0.42, 0.94, 0.09, C_RED, 0.30, 0.10, "cross_vs")
    vb.box(-0.46, 0.72, -0.25, -0.42, 0.84, 0.25, C_RED, 0.30, 0.10, "cross_hs")
    vb.box(-0.42, 0.06, -0.54, 0.42, 0.12, -0.42, C_ALUM, 0.36, 0.78, "entry_step")
    vb.seal_asset("pod-clinical", "Outreach Clinical & Vaccine Pod (MED-*)")

    # 6. pod-battery (heatsinks, terminals & SOC bar)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 0.48, 0.44, C_DARK, 0.44, 0.55, "enclosure")
    vb.box(-0.44, 0.48, -0.38, -0.24, 0.58, 0.38, C_GOLD, 0.28, 0.80, "fin_1")
    vb.box(-0.10, 0.48, -0.38, 0.10, 0.58, 0.38, C_GOLD, 0.28, 0.80, "fin_2")
    vb.box(0.24, 0.48, -0.38, 0.44, 0.58, 0.38, C_GOLD, 0.28, 0.80, "fin_3")
    vb.box(-0.42, 0.24, -0.46, 0.42, 0.32, -0.40, C_GREEN, 0.22, 0.10, "soc_bar")
    vb.cyl_y(-0.34, 0.28, 0.48, 0.64, 0.045, C_RED, 0.30, 0.35, 10, "pos_term")
    vb.cyl_y(0.34, 0.28, 0.48, 0.64, 0.045, C_DARK, 0.40, 0.50, 10, "neg_term")
    vb.seal_asset("pod-battery", "16S LiFePO4 48V Power Plinth (PWR-BAT-*)")

    # 7. pod-comms-mast (sector antennas + radome)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.46, 0.10, -0.42, 0.46, 0.56, 0.42, C_SLATE, 0.44, 0.45, "shelter")
    vb.cyl_y(0.0, 0.0, 0.56, 1.72, 0.08, C_ALUM, 0.30, 0.86, 12, "mast")
    vb.cyl_y(0.0, 0.0, 1.24, 1.32, 0.15, C_YELLOW, 0.36, 0.35, 10, "collar")
    vb.cyl_y(0.0, 0.0, 1.70, 1.90, 0.28, C_WHITE, 0.22, 0.10, 16, "radome")
    vb.box(-0.22, 1.20, -0.22, -0.10, 1.56, -0.10, C_WHITE, 0.30, 0.20, "sector_1")
    vb.box(0.10, 1.20, 0.10, 0.22, 1.56, 0.22, C_WHITE, 0.30, 0.20, "sector_2")
    vb.box(-0.36, 0.56, -0.34, -0.16, 0.94, -0.14, C_WATER, 0.34, 0.30, "radio_unit")
    vb.seal_asset("pod-comms-mast", "Open-RAN & HaLow Comms Mesh (COM-*/SDG-COM-*)")

    # 8. pod-cds-recycling (canopy posts, solar cap, twin chutes)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 0.86, 0.44, C_GREEN, 0.36, 0.15, "kiosk")
    vb.box(-0.46, 0.10, -0.46, -0.39, 0.88, -0.39, C_ALUM, 0.32, 0.82, "post_l")
    vb.box(0.39, 0.10, -0.46, 0.46, 0.88, -0.39, C_ALUM, 0.32, 0.82, "post_r")
    vb.taper_box(
        (-0.48, 0.48, 0.86, -0.48, 0.44),
        (-0.46, 0.46, 1.06, -0.26, 0.42),
        C_GREEN, 0.36, 0.15, "hood",
    )
    vb.box(-0.40, 1.03, -0.22, 0.40, 1.09, 0.36, C_SOLAR, 0.20, 0.30, "solar_cap")
    vb.box(-0.36, 0.50, -0.52, -0.06, 0.78, -0.40, C_YELLOW, 0.36, 0.20, "chute_l")
    vb.box(0.06, 0.50, -0.52, 0.36, 0.78, -0.40, C_WATER, 0.36, 0.20, "chute_r")
    vb.seal_asset("pod-cds-recycling", "Brigade 10c CDS Recycling Pod (CMP-CDS-*)")

    # 9. pod-vacuum-septic
    vb.begin_asset()
    add_plinth()
    vb.box(-0.42, 0.10, -0.38, -0.24, 0.44, 0.38, C_DARK, 0.58, 0.55, "saddle_l")
    vb.box(0.24, 0.10, -0.38, 0.42, 0.44, 0.38, C_DARK, 0.58, 0.55, "saddle_r")
    vb.cyl_x(0.56, 0.0, -0.46, 0.46, 0.36, C_OLIVE, 0.44, 0.38, 16, "vac_drum")
    vb.cyl_y(0.0, 0.0, 0.86, 1.02, 0.14, C_STEEL, 0.42, 0.65, 10, "hatch")
    vb.box(-0.44, 0.90, -0.10, 0.46, 1.03, 0.10, C_DARK, 0.65, 0.30, "hose_boom")
    vb.box(0.42, 0.44, -0.12, 0.52, 0.58, 0.12, C_ALUM, 0.30, 0.82, "rear_valve")
    vb.seal_asset("pod-vacuum-septic", "Septic & Vacuum Pod (CMP-VAC-*/PIP-VAC-*)")

    # 10. pod-volatile-vault
    vb.begin_asset()
    add_plinth()
    vb.box(-0.48, 0.10, -0.44, 0.48, 0.96, 0.44, C_ORANGE, 0.36, 0.35, "vault")
    vb.box(-0.51, 0.28, -0.47, 0.51, 0.38, 0.47, C_DARK, 0.52, 0.55, "band_lo")
    vb.box(-0.51, 0.66, -0.47, 0.51, 0.76, 0.47, C_YELLOW, 0.36, 0.30, "band_hi")
    vb.box(-0.18, 0.20, -0.46, 0.18, 0.86, -0.42, C_DARK, 0.50, 0.60, "blast_door")
    vb.cyl_y(0.22, -0.18, 0.96, 1.28, 0.10, C_ALUM, 0.30, 0.84, 12, "vent_stack")
    vb.seal_asset("pod-volatile-vault", "IECEx Class D-EX Containment Vault (VOL-*)")

    # 11. pod-intermodal-frame (8 ISO corner castings + spreader)
    vb.begin_asset()
    add_plinth()
    for i, (cx, cz) in enumerate([(-0.44, -0.40), (0.44, -0.40), (-0.44, 0.40), (0.44, 0.40)]):
        vb.box(cx - 0.05, 0.10, cz - 0.05, cx + 0.05, 0.90, cz + 0.05, C_BLUE, 0.38, 0.55, f"col_{i}")
        vb.box(cx - 0.075, 0.82, cz - 0.075, cx + 0.075, 0.96, cz + 0.075, C_YELLOW, 0.36, 0.45, f"iso_top_{i}")
    vb.box(-0.50, 0.82, -0.46, 0.50, 0.92, -0.32, C_YELLOW, 0.38, 0.50, "top_n")
    vb.box(-0.50, 0.82, 0.32, 0.50, 0.92, 0.46, C_YELLOW, 0.38, 0.50, "top_s")
    vb.box(-0.34, 0.10, -0.30, 0.34, 0.58, 0.30, C_TIMBER, 0.72, 0.0, "crate")
    vb.seal_asset("pod-intermodal-frame", "ISO/IATA Intermodal Spreader Frame (INT-*)")

    # 12. pod-amr-ugv (contoured rover, LiDAR puck, camera bar, bumpers)
    vb.begin_asset()
    add_plinth()
    vb.box(-0.44, 0.14, -0.36, 0.44, 0.42, 0.36, C_GREEN, 0.32, 0.25, "chassis")
    vb.box(-0.47, 0.18, -0.34, -0.40, 0.28, 0.34, C_YELLOW, 0.34, 0.25, "bumper_f")
    vb.box(0.40, 0.18, -0.34, 0.47, 0.28, 0.34, C_YELLOW, 0.34, 0.25, "bumper_r")
    vb.taper_box(
        (-0.32, 0.32, 0.42, -0.26, 0.26),
        (-0.20, 0.20, 0.56, -0.18, 0.18),
        C_DARK, 0.32, 0.45, "turret",
    )
    vb.cyl_y(0.0, 0.0, 0.56, 0.68, 0.10, C_ALUM, 0.22, 0.85, 12, "lidar_puck")
    vb.box(-0.36, 0.34, -0.22, -0.28, 0.42, 0.22, C_GLASS, 0.12, 0.35, "cam_bar")
    vb.wheel_z(-0.26, 0.15, -0.45, -0.33, 0.15, part_key="wh_fl")
    vb.wheel_z(0.26, 0.15, -0.45, -0.33, 0.15, part_key="wh_rl")
    vb.wheel_z(-0.26, 0.15, 0.33, 0.45, 0.15, part_key="wh_fr")
    vb.wheel_z(0.26, 0.15, 0.33, 0.45, 0.15, part_key="wh_rr")
    vb.seal_asset("pod-amr-ugv", "Autonomous AMR Turtle / Mower Rover (MOB-*/CMP-MOW-01)")

    return vb.text()


def build_environments_kit() -> str:
    vb = VibeAssemblyBuilder("Transport Cassettes Game Phase 2 — 7 Rich Environment Setpieces")

    def add_eucalypt(cx: float, cz: float, h: float, idx: int):
        vb.cyl_y(cx, cz, 0.0, h * 0.62, 0.20, C_BARK, 0.90, 0.0, 10, f"trunk_{idx}")
        vb.cyl_y(cx, cz, h * 0.55, h * 0.82, 1.55, C_EUCALYPT, 0.85, 0.0, 12, f"canopy_a_{idx}")
        vb.cyl_y(cx + 0.55, cz - 0.35, h * 0.68, h * 0.96, 1.15, C_EUCALYPT_LT, 0.85, 0.0, 12, f"canopy_b_{idx}")
        vb.cyl_y(cx - 0.45, cz + 0.40, h * 0.72, h * 1.02, 0.95, C_EUCALYPT, 0.85, 0.0, 10, f"canopy_c_{idx}")

    # 1. env-ground-pad
    vb.begin_asset()
    vb.box(-22.0, -0.30, -22.0, 22.0, 0.00, 22.0, C_TARMAC, 0.88, 0.0, "asphalt")
    vb.box(-18.0, 0.002, -0.16, 18.0, 0.02, 0.16, C_YELLOW, 0.60, 0.0, "centerline")
    vb.box(-18.0, 0.002, -4.60, 18.0, 0.02, -4.38, C_WHITE, 0.65, 0.0, "edge_l")
    vb.box(-18.0, 0.002, 4.38, 18.0, 0.02, 4.60, C_WHITE, 0.65, 0.0, "edge_r")
    vb.seal_asset("env-ground-pad", "Regional Yard Apron Pad")

    # 2. env-asr-rack (+ green DEP-CHG-01 48 V shore charger pillar)
    vb.begin_asset()
    for i, px in enumerate([-2.32, 0.0, 2.32]):
        vb.box(px - 0.10, 0.0, -0.62, px + 0.10, 3.64, -0.44, C_BLUE, 0.42, 0.55, f"post_n_{i}")
        vb.box(px - 0.10, 0.0, 0.44, px + 0.10, 3.64, 0.62, C_BLUE, 0.42, 0.55, f"post_s_{i}")
    for i, py in enumerate([0.36, 1.96, 3.48]):
        vb.box(-2.46, py, -0.70, 2.46, py + 0.16, 0.70, C_ORANGE, 0.40, 0.40, f"beam_{i}")
    vb.box(2.58, 0.0, -0.35, 3.04, 1.56, 0.35, C_GREEN, 0.38, 0.25, "charger_pillar")
    vb.seal_asset("env-asr-rack", "DEP-ASR-CELL High-Bay Cassette Rack & DEP-CHG-01")

    # 3. env-depot-gantry
    vb.begin_asset()
    for i, (px, pz) in enumerate([(-3.95, -4.35), (-3.95, 4.35), (3.95, -4.35), (3.95, 4.35)]):
        vb.box(px - 0.22, 0.0, pz - 0.22, px + 0.22, 5.55, pz + 0.22, C_STEEL, 0.45, 0.65, f"leg_{i}")
    vb.box(-4.30, 5.15, -4.64, 4.30, 5.66, -4.06, C_YELLOW, 0.36, 0.45, "runway_n")
    vb.box(-4.30, 5.15, 4.06, 4.30, 5.66, 4.64, C_YELLOW, 0.36, 0.45, "runway_s")
    vb.box(-0.46, 5.42, -4.76, 0.46, 6.08, 4.76, C_YELLOW, 0.36, 0.45, "bridge")
    vb.box(-0.58, 4.86, -0.60, 0.58, 5.48, 0.60, C_DARK, 0.50, 0.65, "hoist")
    vb.seal_asset("env-depot-gantry", "DEP-SHT-01 Bridge Crane Portal")

    # 4. env-port-quay (+ moored coastal fishing trawler hull & wheelhouse beside quay!)
    vb.begin_asset()
    vb.box(-14.0, -1.60, -14.0, 16.0, 0.04, -5.20, C_CONCRETE, 0.85, 0.0, "quay_slab")
    vb.box(-14.0, 0.00, -14.20, 16.0, 0.26, -13.60, C_YELLOW, 0.55, 0.10, "quay_kerb")
    for i, bx in enumerate([-8.0, -1.0, 6.0, 13.0]):
        vb.cyl_y(bx, -13.2, 0.16, 0.78, 0.22, C_DARK, 0.55, 0.65, 10, f"bollard_{i}")
    vb.box(2.0, 0.04, -10.80, 8.06, 2.58, -8.36, C_BLUE, 0.48, 0.35, "iso_lower")
    vb.box(2.2, 2.58, -10.70, 8.26, 5.12, -8.46, C_RED, 0.48, 0.35, "iso_upper")
    # Moored coastal trawler alongside the quay wall (INT-MAR-DCK demo)
    vb.taper_box(
        (-11.8, -3.2, -0.95, -20.2, -16.4),
        (-12.6, -2.4, 0.85, -20.6, -16.0),
        C_HULL, 0.48, 0.25, "trawler_hull",
    )
    vb.box(-11.2, 0.85, -19.5, -8.2, 2.95, -17.1, C_WHITE, 0.32, 0.12, "trawler_cabin")
    vb.box(-11.3, 1.85, -19.4, -8.1, 2.60, -17.2, C_GLASS, 0.12, 0.35, "trawler_glass")
    vb.cyl_y(-6.0, -18.3, 0.85, 4.40, 0.12, C_YELLOW, 0.36, 0.55, 10, "trawler_mast")
    vb.box(-6.6, 0.85, -19.1, -4.6, 1.75, -17.5, C_ORANGE, 0.42, 0.20, "deck_pod")
    vb.seal_asset("env-port-quay", "Port Wharf Quay, ISO-20ft Stack & Moored Trawler")

    # 5. env-camp-pad (+ picnic table, septic vault & 3 multi-tier Australian eucalypts!)
    vb.begin_asset()
    vb.box(-3.80, -0.10, -2.80, 3.80, 0.12, 2.80, C_CONCRETE, 0.90, 0.0, "pad")
    for i, (px, pz) in enumerate([(-2.70, -1.80), (2.70, -1.80), (-2.70, 1.80), (2.70, 1.80)]):
        vb.box(px - 0.12, 0.12, pz - 0.12, px + 0.12, 2.48, pz + 0.12, C_TIMBER, 0.78, 0.0, f"post_{i}")
    vb.taper_box(
        (-3.24, 3.24, 2.40, -2.32, 2.32),
        (-3.14, 3.14, 2.98, -0.35, 0.35),
        C_ROOF_GN, 0.55, 0.20, "shelter_roof",
    )
    vb.box(-1.10, 0.70, -0.55, 1.10, 0.82, 0.55, C_TIMBER, 0.75, 0.0, "picnic_top")
    vb.box(4.20, -0.10, -1.20, 6.20, 0.20, 1.20, C_STEEL, 0.70, 0.25, "septic_vault")
    add_eucalypt(-6.2, -2.2, 5.8, 0)
    add_eucalypt(7.8, -3.4, 6.4, 1)
    add_eucalypt(-5.0, 5.2, 4.9, 2)
    vb.seal_asset("env-camp-pad", "Campground Shelter, Septic Vault & Eucalypt Grove")

    # 6. env-fire-pad (NEW 7th setpiece: RFS staging pad, water standpipe arm, relief plinth & eucalypts)
    vb.begin_asset()
    vb.box(-5.5, -0.12, -3.8, 5.5, 0.08, 3.8, C_DIRT, 0.92, 0.0, "gravel_pad")
    vb.box(-2.4, 0.08, -2.6, 2.4, 0.22, 0.8, C_CONCRETE, 0.85, 0.0, "plinth_pad")
    vb.cyl_y(4.2, -2.2, 0.08, 3.85, 0.14, C_RED, 0.32, 0.55, 12, "standpipe")
    vb.box(2.2, 3.45, -2.32, 4.35, 3.68, -2.08, C_ALUM, 0.28, 0.85, "fill_arm")
    vb.box(-4.6, 0.08, -2.8, -3.4, 0.96, -1.6, C_NAVY, 0.45, 0.45, "hose_locker")
    add_eucalypt(-7.4, -3.5, 6.2, 0)
    add_eucalypt(7.5, -4.2, 5.4, 1)
    vb.seal_asset("env-fire-pad", "Rural Fire Shed Staging Pad & Outback Relief Base")

    # 7. env-zone-beacon
    vb.begin_asset()
    vb.box(-0.42, 0.0, -0.42, 0.42, 0.22, 0.42, C_DARK, 0.55, 0.45, "base")
    vb.cyl_y(0.0, 0.0, 0.22, 2.24, 0.12, C_ALUM, 0.35, 0.80, 10, "pole")
    vb.box(-0.32, 2.24, -0.32, 0.32, 2.74, 0.32, C_GREEN, 0.20, 0.10, "beacon_head")
    vb.seal_asset("env-zone-beacon", "Active Job Zone Beacon")

    return vb.text()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "trucks_and_racks.vibe": build_trucks_and_racks(),
        "cassettes_kit.vibe": build_cassettes_kit(),
        "environments_kit.vibe": build_environments_kit(),
    }
    for name, body in files.items():
        path = OUT_DIR / name
        path.write_text(body, encoding="utf-8")
        print(f"Wrote {path} ({len(body)} chars)")


if __name__ == "__main__":
    main()
