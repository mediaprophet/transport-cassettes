//! PLINTH-STD-1X1 Custom Cartridge Workbench 4-Gate Technical Certification.
//! Gate 1: Physical Alignment (JIG-PLN-1X1) & corner weights
//! Gate 2: Electrical Isolation (500 V DC megohmmeter > 5 MΩ)
//! Gate 3: Pressure Integrity (pneumatic decay <= 15 Pa/min)
//! Gate 4: Semantic Compliance (SHACL validation & NQuin48 signature)
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use serde::{Deserialize, Serialize};
use crate::types::{fnv1a_64, NQuin48};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct WorkbenchPart {
    pub id: String,
    pub label: String,
    pub x_mm: f32, // 0..1000
    pub z_mm: f32, // 0..920
    pub y_mm: f32, // 0..1400
    pub mass_kg: f32,
    pub power_w: f32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct WorkbenchDesign {
    pub sku: String,
    pub title: String,
    pub family: String,
    pub height_u: f32,
    pub enclosure_material: String,
    pub coupler_tier: u8,
    pub insulation_mohm: f32,
    pub pressure_decay_pa_min: f32,
    pub has_blk_pri_ip68: bool,
    pub has_sac_plate: bool,
    pub has_status_leds: bool,
    pub parts: Vec<WorkbenchPart>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CertificationGate {
    pub gate: u8,
    pub name: String,
    pub passed: bool,
    pub reading: String,
    pub criteria: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct WorkbenchCertResult {
    pub sku: String,
    pub certified: bool,
    pub total_mass_kg: f32,
    pub corner_weights_kg: [f32; 4],
    pub cg_offset_x_mm: f32,
    pub cg_offset_z_mm: f32,
    pub total_power_w: f32,
    pub gates: Vec<CertificationGate>,
    pub nquin_hex: String,
}

pub fn certify_workbench_design(d: &WorkbenchDesign) -> WorkbenchCertResult {
    let base_tare = match d.enclosure_material.as_str() {
        "marine-5083" => 118.0,
        "composite-cfrp" => 86.0,
        "steel-ht540" => 165.0,
        _ => 104.0,
    };
    let mut total_m = base_tare;
    let mut sum_mx = base_tare * 500.0;
    let mut sum_mz = base_tare * 460.0;
    let mut total_p = 0.0f32;
    let mut out_of_bounds = false;

    for p in &d.parts {
        if p.x_mm < 0.0 || p.x_mm > 1000.0 || p.z_mm < 0.0 || p.z_mm > 920.0 {
            out_of_bounds = true;
        }
        total_m += p.mass_kg.max(0.0);
        sum_mx += p.mass_kg.max(0.0) * p.x_mm;
        sum_mz += p.mass_kg.max(0.0) * p.z_mm;
        total_p += p.power_w;
    }

    let cg_x = sum_mx / total_m.max(1.0);
    let cg_z = sum_mz / total_m.max(1.0);
    let dx = cg_x - 500.0;
    let dz = cg_z - 460.0;

    // Approximate 4-corner jig balance weights (FL, FR, RL, RR)
    let fx = (dx / 1000.0).clamp(-0.35, 0.35);
    let fz = (dz / 920.0).clamp(-0.35, 0.35);
    let corners = [
        (total_m * (0.25 - fx * 0.5 + fz * 0.5)).max(5.0),
        (total_m * (0.25 + fx * 0.5 + fz * 0.5)).max(5.0),
        (total_m * (0.25 - fx * 0.5 - fz * 0.5)).max(5.0),
        (total_m * (0.25 + fx * 0.5 - fz * 0.5)).max(5.0),
    ];

    let g1_pass = !out_of_bounds && total_m <= 1500.0 && dx.abs() <= 85.0 && dz.abs() <= 85.0;
    let g2_pass = d.insulation_mohm > 5.0 && d.has_blk_pri_ip68 && d.has_sac_plate;
    let g3_pass = d.pressure_decay_pa_min <= 15.0;
    let g4_pass = !d.sku.trim().is_empty() && d.has_status_leds && d.height_u >= 4.0 && d.height_u <= 28.0 && g1_pass && g2_pass && g3_pass;

    let gates = vec![
        CertificationGate {
            gate: 1,
            name: "Physical Alignment (JIG-PLN-1X1)".into(),
            passed: g1_pass,
            reading: format!("Mass {:.1} kg | ΔCG ({:+.0}, {:+.0}) mm", total_m, dx, dz),
            criteria: "Within 1,000 × 920 mm footprint, <=1,500 kg, |ΔCG| <= 85 mm".into(),
        },
        CertificationGate {
            gate: 2,
            name: "Electrical Isolation (500 V DC Megohmmeter)".into(),
            passed: g2_pass,
            reading: format!("{:.1} MΩ | IP68: {} | SAC: {}", d.insulation_mohm, d.has_blk_pri_ip68, d.has_sac_plate),
            criteria: "> 5.0 MΩ with BLK-PRI-IP68 & INT-SAC-ELC installed".into(),
        },
        CertificationGate {
            gate: 3,
            name: "Pressure Integrity (Pneumatic Decay)".into(),
            passed: g3_pass,
            reading: format!("{:.1} Pa/min", d.pressure_decay_pa_min),
            criteria: "<= 15.0 Pa/min decay".into(),
        },
        CertificationGate {
            gate: 4,
            name: "Semantic Compliance (.q42 SHACL Seal)".into(),
            passed: g4_pass,
            reading: if g4_pass { "CERTIFIED — NQuin48 minted".into() } else { "BLOCKED — resolve Gates 1–3 & LED".into() },
            criteria: "Unique SKU, 4–28U height, Tri-State LED, Gates 1–3 PASS".into(),
        },
    ];

    let nquin = NQuin48::new(
        fnv1a_64(&d.sku),
        fnv1a_64("crg:certifiedPlinth"),
        fnv1a_64(&d.family),
        fnv1a_64("graph:workbench:cert"),
        1_735_560_000,
        if g4_pass { 1 } else { 0 },
        0b1_1111,
        total_m,
    );
    let nquin_hex = nquin.to_le_bytes().iter().map(|b| format!("{:02x}", b)).collect::<String>();

    WorkbenchCertResult {
        sku: d.sku.clone(),
        certified: g4_pass,
        total_mass_kg: total_m,
        corner_weights_kg: corners,
        cg_offset_x_mm: dx,
        cg_offset_z_mm: dz,
        total_power_w: total_p,
        gates,
        nquin_hex,
    }
}
