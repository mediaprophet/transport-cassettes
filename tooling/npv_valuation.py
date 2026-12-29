#!/usr/bin/env python3
"""Reconciled 2027-2036 NPV, Terminal Value & Stage-Gate Day-0 rNPV Calculator.
Zero external dependencies (Python stdlib only).

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 or Commercial NPV Licence
"""

from __future__ import annotations


def calc_npv(rate: float, cf: list[float]) -> float:
    return sum(c / ((1.0 + rate) ** t) for t, c in enumerate(cf))


CFS = {
    "Conservative_AU": [
        -3250000.0, 1830559.98, 1291427.90, 1747675.98, 3985682.27, 6926551.60,
        9995240.80, 13361245.36, 17016271.06, 20206578.94, 20151916.60,
    ],
    "Base_Vocational_AU": [
        -3250000.0, 2540760.55, 3063632.94, 5564786.51, 10610539.52, 17198687.45,
        24121071.92, 29629693.21, 37393620.62, 44957272.55, 51755223.95,
    ],
    "SDG_Open_Federation": [
        -3250000.0, 2942671.51, 4591354.45, 9571622.09, 18688285.38, 29423182.22,
        43367871.97, 59352799.31, 76808195.17, 94678701.24, 111922742.44,
    ],
}


def main() -> None:
    rates = [0.085, 0.10, 0.12, 0.15, 0.25, 0.35]
    print("=== 1. 10-YEAR OPERATING CASH-FLOW NPV (NO TERMINAL VALUE) ===")
    for name, cf in CFS.items():
        row = {f"{r * 100:.1f}%": round(calc_npv(r, cf), 2) for r in rates}
        print(name, row)

    print("\n=== 2. FULL ENTERPRISE NPV INCLUDING TERMINAL VALUE (g = 2.5% after Y10) ===")
    g = 0.025
    for name, cf in CFS.items():
        row_tv = {}
        for r in [0.10, 0.12, 0.15, 0.25, 0.35]:
            npv_10 = calc_npv(r, cf)
            tv_y10 = (cf[-1] * (1.0 + g)) / (r - g)
            pv_tv = tv_y10 / ((1.0 + r) ** 10)
            row_tv[f"{r * 100:.1f}%"] = (
                round(npv_10 / 1e6, 2),
                round(pv_tv / 1e6, 2),
                round((npv_10 + pv_tv) / 1e6, 2),
            )
        print(name, row_tv)

    rdti_y1_refund = 965047.50
    pv_op_cons = calc_npv(0.10, [0.0] + CFS["Conservative_AU"][1:]) - (rdti_y1_refund / 1.10)
    pv_op_base = calc_npv(0.10, [0.0] + CFS["Base_Vocational_AU"][1:]) - (rdti_y1_refund / 1.10)
    pv_op_sdg = calc_npv(0.10, [0.0] + CFS["SDG_Open_Federation"][1:]) - (rdti_y1_refund / 1.10)
    blended_op_pv = 0.40 * pv_op_cons + 0.45 * pv_op_base + 0.15 * pv_op_sdg

    pv_net_rd_total = 3250000.0 - (rdti_y1_refund / 1.10)
    c_g0 = 350000.0
    c_g2 = 450000.0 - (78300.0 / 1.10)
    c_g1 = pv_net_rd_total - c_g0 - c_g2
    p0, p1, p2 = 0.75, 0.65, 0.55
    p_launch = p0 * p1 * p2

    rnpv_day0 = p_launch * blended_op_pv - (c_g0 + p0 * c_g1 + p_launch * c_g2)
    rnpv_post_g0 = (p1 * p2) * blended_op_pv - (c_g1 + (p1 * p2) * c_g2)
    rnpv_post_g1 = p2 * (blended_op_pv - c_g2)
    rnpv_post_g2 = blended_op_pv - c_g2

    expected_staged_cost = c_g0 + p0 * c_g1 + p_launch * c_g2
    rnpv_unstaged = p_launch * blended_op_pv - pv_net_rd_total

    print("\n=== 3. PRE-PROTOTYPE IDEA-STAGE rNPV & STAGE-GATE STEP-UP (@ 10% WACC) ===")
    print(f"Cumulative Launch Probability: {p_launch * 100:.2f}%")
    print(f"Blended Conditional 10-Yr Operating PV: ${blended_op_pv:,.2f}")
    print(f"Expected Staged R&D/Jig Outlay PV: ${expected_staged_cost:,.2f} (vs Unstaged ${pv_net_rd_total:,.2f})")
    print(f"Day 0 rNPV Today:  ${rnpv_day0:,.2f}")
    print(f"Post-Gate 0 rNPV:  ${rnpv_post_g0:,.2f} (Delta: +${rnpv_post_g0 - rnpv_day0:,.2f})")
    print(f"Post-Gate 1 rNPV:  ${rnpv_post_g1:,.2f} (Delta: +${rnpv_post_g1 - rnpv_post_g0:,.2f})")
    print(f"Post-Gate 2 NPV:   ${rnpv_post_g2:,.2f} (Delta: +${rnpv_post_g2 - rnpv_post_g1:,.2f})")
    print(f"Unstaged rNPV:     ${rnpv_unstaged:,.2f}")

    npv_base_30 = calc_npv(0.30, CFS["Base_Vocational_AU"])
    tv_base_30 = (CFS["Base_Vocational_AU"][-1] * 1.025 / (0.30 - 0.025)) / (1.30 ** 10)
    print(f"Base Case @ 30% VC WACC: 10-Yr NPV = ${npv_base_30:,.2f}, + PV(TV) = ${npv_base_30 + tv_base_30:,.2f}")


if __name__ == "__main__":
    main()
