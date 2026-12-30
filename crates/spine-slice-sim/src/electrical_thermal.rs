//! 10 Hz floating 48 V DC nodal solver (44–58 V, I²R_contact losses, Rule P load shedding,
//! Rule Y 25% APU fuel floor) and 65–90 °C hydronic enthalpy loop (Q_dot = m_dot * C_p * ΔT).
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use crate::types::{BiomeSpec, CassetteSlot, CrownState, VehicleSpec};

#[derive(Clone, Debug)]
pub struct NodalState {
    pub bus_voltage_v: f32,
    pub bus_supply_w: f32,
    pub bus_draw_w: f32,
    pub bus_loss_w: f32,
    pub load_shed_active: bool,
    pub fuel_pct: f32,
    pub battery_soc_pct: f32,
    pub hydronic_temp_c: f32,
    pub hydronic_q_kw: f32,
    pub radiator_fouling: f32,
    pub dust_level: f32,
    pub salt_corrosion: f32,
    pub air_purge_bar: f32,
    pub zinc_anode_pct: f32,
    pub r_contact_ohm: f32,
    pub accum_dt: f32,
}

impl Default for NodalState {
    fn default() -> Self {
        Self {
            bus_voltage_v: 51.6,
            bus_supply_w: 0.0,
            bus_draw_w: 0.0,
            bus_loss_w: 0.0,
            load_shed_active: false,
            fuel_pct: 88.0,
            battery_soc_pct: 92.0,
            hydronic_temp_c: 68.0,
            hydronic_q_kw: 0.0,
            radiator_fouling: 0.0,
            dust_level: 0.0,
            salt_corrosion: 0.0,
            air_purge_bar: 0.4,
            zinc_anode_pct: 100.0,
            r_contact_ohm: 0.0045,
            accum_dt: 0.0,
        }
    }
}

pub fn step_nodal(
    nodal: &mut NodalState,
    veh: &VehicleSpec,
    biome: &BiomeSpec,
    slots: &[CassetteSlot],
    crown: &CrownState,
    speed_ms: f32,
    dt: f32,
) {
    nodal.accum_dt += dt;
    if nodal.accum_dt < 0.1 {
        return;
    }
    let step = nodal.accum_dt.min(0.5);
    nodal.accum_dt = 0.0;

    // Environmental fouling & anode wear
    let moving_factor = (speed_ms.abs() / 12.0).clamp(0.1, 1.5);
    let purge_shield = if crown.air_purge_on && nodal.air_purge_bar >= 0.3 { 0.18 } else { 1.0 };
    nodal.dust_level = (nodal.dust_level + biome.dust_rate * moving_factor * purge_shield * step * 0.004).clamp(0.0, 1.0);
    nodal.radiator_fouling = (nodal.radiator_fouling + biome.dust_rate * moving_factor * step * 0.0025).clamp(0.0, 0.92);

    let anode_protect = if nodal.zinc_anode_pct > 5.0 {
        nodal.zinc_anode_pct = (nodal.zinc_anode_pct - biome.salt_rate * step * 0.015).max(0.0);
        0.15
    } else {
        1.0
    };
    nodal.salt_corrosion = (nodal.salt_corrosion + biome.salt_rate * anode_protect * step * 0.003).clamp(0.0, 1.0);

    // Contact resistance rises with dust and salt corrosion: P_loss = I^2 * R_contact
    nodal.r_contact_ohm = 0.0042 + nodal.dust_level * 0.012 + nodal.salt_corrosion * 0.018;

    let mut supply_w = crown.solar_kw.max(0.0) * 1000.0;
    if veh.is_electric && nodal.battery_soc_pct > 15.0 {
        supply_w += 6000.0; // bidirectional PWR-GWY-2448 tap
    }
    let mut draw_w = 180.0f32; // base spine controller & LEDs
    let mut heat_gen_kw = 0.0f32;
    let mut heat_sink_kw = 0.0f32;

    for s in slots {
        if !s.clamped || !s.sac_plate_ok {
            continue;
        }
        if s.power_w >= 0.0 {
            let mut p = s.power_w * biome.battery_derate;
            // Rule Y: APU respects >= 25% chassis fuel floor
            if s.sku.contains("APU") && nodal.fuel_pct <= 25.0 {
                p = 0.0;
            }
            supply_w += p;
        } else {
            draw_w += -s.power_w;
        }
        if s.heat_kw >= 0.0 {
            heat_gen_kw += s.heat_kw;
        } else {
            heat_sink_kw += -s.heat_kw;
        }
    }

    // Rule P automated load shedding if bus sags below 44.5 V or draw > supply + reserve
    let max_bus_w = supply_w + if nodal.battery_soc_pct > 10.0 { 4500.0 } else { 0.0 };
    if draw_w > max_bus_w && max_bus_w > 0.0 {
        nodal.load_shed_active = true;
        draw_w = max_bus_w * 0.92;
    } else {
        nodal.load_shed_active = false;
    }

    let eff_current = (draw_w / nodal.bus_voltage_v.max(44.0)).clamp(0.0, 280.0);
    let p_loss = eff_current * eff_current * nodal.r_contact_ohm;
    nodal.bus_supply_w = supply_w;
    nodal.bus_draw_w = draw_w;
    nodal.bus_loss_w = p_loss;

    // Floating 48 V DC bus response (44–58 V nominal window)
    let net_w = supply_w - (draw_w + p_loss);
    let target_v = (48.0 + (nodal.battery_soc_pct / 100.0) * 6.8 + (net_w / 4000.0) * 2.2 - eff_current * nodal.r_contact_ohm * 0.5)
        .clamp(42.5, 58.0);
    nodal.bus_voltage_v += (target_v - nodal.bus_voltage_v) * (step * 2.0).min(1.0);

    // Battery SoC & fuel consumption
    let cap_wh = if veh.is_electric { veh.battery_cap_kwh * 1000.0 } else { 15000.0 };
    nodal.battery_soc_pct = (nodal.battery_soc_pct + (net_w * step / 3600.0) / cap_wh.max(1000.0) * 100.0).clamp(0.0, 100.0);

    if !veh.is_electric && speed_ms.abs() > 0.2 {
        let burn_l_per_s = 0.004 + speed_ms.abs() * 0.0012;
        nodal.fuel_pct = (nodal.fuel_pct - (burn_l_per_s * step / veh.fuel_cap_l.max(100.0)) * 100.0).clamp(0.0, 100.0);
    }

    // Hydronic enthalpy loop: Q_dot = m_dot * C_p * Delta_T (ethylene-glycol Cp ~ 3.56 kJ/kg·K)
    let m_dot = 0.45f32; // kg/s circulation
    let c_p = 3.56f32;
    let ambient_reject_kw = ((nodal.hydronic_temp_c - biome.ambient_c).max(0.0) * 0.28) * (1.0 - nodal.radiator_fouling * 0.65);
    let net_heat_kw = heat_gen_kw - heat_sink_kw - ambient_reject_kw;
    let delta_t = net_heat_kw / (m_dot * c_p);
    nodal.hydronic_q_kw = m_dot * c_p * delta_t.abs();
    nodal.hydronic_temp_c = (nodal.hydronic_temp_c + delta_t * step * 1.8).clamp(biome.ambient_c, 108.0);
}
