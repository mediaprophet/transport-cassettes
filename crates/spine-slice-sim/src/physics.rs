//! 60–120 Hz rigid-body vehicle dynamics, composite 3D CG, SRT rollover prediction,
//! damped pendulum fluid slosh, carcass shear, elastomer subframe twist,
//! marine swell heave, aviation decompression, heli sling sway, rail 4.0g shunting,
//! and bogged 18° cross-slope dead-truck binding.
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use crate::types::{BiomeSpec, CassetteSlot, VehicleSpec};

#[derive(Clone, Debug)]
pub struct PhysicsState {
    pub x: f32,
    pub z: f32,
    pub heading_rad: f32,
    pub speed_ms: f32,
    pub lateral_g: f32,
    pub roll_deg: f32,
    pub pitch_deg: f32,
    pub twist_deg: f32,
    pub slosh_angle: f32,
    pub slosh_vel: f32,
    pub carcass_angle: f32,
    pub carcass_vel: f32,
    pub tyre_kpa: f32,
    pub diff_lock: bool,
    pub bogged: bool,
    pub deadbolt_bound: bool,
    pub rollover: bool,
    pub cg_x_m: f32,
    pub cg_y_m: f32,
    pub cg_z_m: f32,
    pub total_mass_kg: f32,
    pub payload_kg: f32,
    pub front_axle_kg: f32,
    pub rear_axle_kg: f32,
    pub steer_pct: f32,
    pub srt_g: f32,
    pub ambient_pressure_kpa: f32,
    pub wave_heave_m: f32,
    pub wave_roll_deg: f32,
    pub sling_sway_mm: f32,
    pub rail_cant_mm: f32,
    pub rail_shunt_g: f32,
    pub sim_time_s: f32,
}

impl Default for PhysicsState {
    fn default() -> Self {
        Self {
            x: 0.0,
            z: 0.0,
            heading_rad: 0.0,
            speed_ms: 0.0,
            lateral_g: 0.0,
            roll_deg: 0.0,
            pitch_deg: 0.0,
            twist_deg: 0.0,
            slosh_angle: 0.0,
            slosh_vel: 0.0,
            carcass_angle: 0.0,
            carcass_vel: 0.0,
            tyre_kpa: 320.0,
            diff_lock: false,
            bogged: false,
            deadbolt_bound: false,
            rollover: false,
            cg_x_m: 0.0,
            cg_y_m: 0.96,
            cg_z_m: 0.38,
            total_mass_kg: 4650.0,
            payload_kg: 0.0,
            front_axle_kg: 2790.0,
            rear_axle_kg: 1860.0,
            steer_pct: 60.0,
            srt_g: 0.48,
            ambient_pressure_kpa: 101.3,
            wave_heave_m: 0.0,
            wave_roll_deg: 0.0,
            sling_sway_mm: 0.0,
            rail_cant_mm: 0.0,
            rail_shunt_g: 0.0,
            sim_time_s: 0.0,
        }
    }
}

pub fn recompute_mass_cg(state: &mut PhysicsState, veh: &VehicleSpec, slots: &[CassetteSlot]) {
    let mut sum_m = veh.tare_kg;
    let mut sum_mx = 0.0f32;
    let mut sum_my = veh.tare_kg * veh.cg_empty_y_m;
    let mut sum_mz = veh.tare_kg * veh.cg_empty_z_m;
    let mut payload = 0.0f32;

    let half_rows = (veh.rows as f32 - 1.0) * 0.5;
    for s in slots {
        let m = s.dry_mass_kg + s.fluid_mass_kg;
        if m <= 0.0 {
            continue;
        }
        payload += m;
        // Local coordinates relative to rear axle / centerline:
        // X lateral: col 0 -> -0.50 m, col 1 -> +0.50 m
        // Z longitudinal: positive = forward toward front axle
        let lx = if s.col == 0 { -0.50 } else { 0.50 } + (s.cg_offset_x_mm / 1000.0);
        let lz = (half_rows - s.row as f32) * 1.07 + (s.cg_offset_z_mm / 1000.0);
        let h_m = (s.height_u.max(4.0) * 0.04445).clamp(0.25, 1.80);
        let ly = veh.rack_base_y_m + (s.tier as f32 * 0.95) + h_m * 0.5;

        sum_m += m;
        sum_mx += m * lx;
        sum_my += m * ly;
        sum_mz += m * lz;
    }

    state.total_mass_kg = sum_m.max(1.0);
    state.payload_kg = payload;
    state.cg_x_m = sum_mx / state.total_mass_kg;
    state.cg_y_m = sum_my / state.total_mass_kg;
    state.cg_z_m = sum_mz / state.total_mass_kg;

    // Axle load split (CG Z=0 just ahead of rear axle; calibrated for nominal 34–38% steer ADR 80/03)
    let wb = veh.wheelbase_m.max(1.0);
    let front_frac = ((state.cg_z_m + wb * 0.28) / wb).clamp(0.08, 0.85);
    state.front_axle_kg = state.total_mass_kg * front_frac;
    state.rear_axle_kg = state.total_mass_kg - state.front_axle_kg;
    state.steer_pct = front_frac * 100.0;

    // Static Roll Threshold: SRT = (Track / (2 * H_cg)) - Phi_roll_rad
    let h_roll = (state.cg_y_m - 0.30).max(0.42);
    let phi_rad = (state.roll_deg.abs() * std::f32::consts::PI / 180.0) + (state.cg_x_m.abs() / h_roll) * 0.35;
    let base_srt = (veh.track_width_m / (2.0 * h_roll)) - phi_rad;
    state.srt_g = base_srt.clamp(0.05, 1.25);
}

#[allow(clippy::too_many_arguments)]
pub fn step_physics(
    state: &mut PhysicsState,
    veh: &VehicleSpec,
    biome: &BiomeSpec,
    slots: &[CassetteSlot],
    host_id: &str,
    weather: &str,
    throttle: f32,
    steer: f32,
    brake: f32,
    dt: f32,
    battery_soc_pct: f32,
) {
    let dt = dt.clamp(0.001, 0.05);
    state.sim_time_s += dt;

    recompute_mass_cg(state, veh, slots);

    // Weather modifier on grip
    let weather_grip = match weather {
        "rain" | "monsoon" => 0.68,
        "ice" | "snow" => 0.42,
        "duststorm" => 0.78,
        "cyclone" => 0.52,
        _ => 1.0,
    };

    // Tyre pressure deflection: 120 kPa improves soft-soil footprint, 420 kPa lowers rolling resistance
    let tyre_norm = ((state.tyre_kpa - 120.0) / 300.0).clamp(0.0, 1.0);
    let soft_soil = biome.id == "outback" || biome.id == "archipelago" || biome.id == "coastal";
    let tyre_grip_mult = if soft_soil {
        1.18 - 0.28 * tyre_norm
    } else {
        0.92 + 0.10 * tyre_norm
    };
    let diff_mult = if state.diff_lock { 1.22 } else { 1.0 };
    let eff_grip = (biome.base_grip * weather_grip * tyre_grip_mult * diff_mult).clamp(0.18, 1.25);

    // Bogged/deadlock check
    let mut accel_ms2 = 0.0f32;
    if !state.bogged && !state.rollover {
        let power_w = veh.max_power_kw * 1000.0 * if veh.is_electric && battery_soc_pct < 2.0 { 0.05 } else { 1.0 };
        let max_force = (power_w / state.speed_ms.abs().max(2.6)).min(state.total_mass_kg * eff_grip * 9.81);
        let drive_f = throttle.clamp(-1.0, 1.0) * max_force;
        let brake_f = brake.clamp(0.0, 1.0) * state.total_mass_kg * eff_grip * 8.5 * state.speed_ms.signum();
        let roll_res_f = state.total_mass_kg * 9.81 * (biome.rolling_res * (0.85 + 0.35 * (1.0 - tyre_norm))) * state.speed_ms.signum();
        let aero_f = 0.5 * 1.225 * 0.72 * 5.8 * state.speed_ms * state.speed_ms.abs();
        accel_ms2 = (drive_f - brake_f - roll_res_f - aero_f) / state.total_mass_kg.max(1.0);
        state.speed_ms = (state.speed_ms + accel_ms2 * dt).clamp(-8.0, 28.0);
        if throttle.abs() < 0.02 && brake > 0.1 && state.speed_ms.abs() < 0.35 {
            state.speed_ms = 0.0;
        }
    } else {
        state.speed_ms *= 0.85;
    }

    // Steering kinematics based on turning circle
    let min_radius = (veh.turn_circle_m * 0.5).max(3.5);
    let curvature = (steer.clamp(-1.0, 1.0) / min_radius) * (1.0 / (1.0 + state.speed_ms.abs() * 0.08));
    let yaw_rate = state.speed_ms * curvature;
    state.heading_rad += yaw_rate * dt;
    state.x += state.heading_rad.sin() * state.speed_ms * dt;
    state.z += state.heading_rad.cos() * state.speed_ms * dt;

    // Lateral acceleration & damped fluid slosh / carcass pendulum
    state.lateral_g = (state.speed_ms * yaw_rate) / 9.81;

    let has_unbaffled_fluid = slots.iter().any(|s| s.is_fluid && s.fluid_mass_kg > 20.0 && !s.is_baffled);
    let has_baffled_fluid = slots.iter().any(|s| s.is_fluid && s.fluid_mass_kg > 20.0 && s.is_baffled);
    let omega_slosh = if has_unbaffled_fluid { 3.2 } else { 5.8 };
    let zeta_slosh = if has_unbaffled_fluid { 0.16 } else { 0.65 };
    if has_unbaffled_fluid || has_baffled_fluid {
        let drive = state.lateral_g * 0.55;
        let slosh_acc = -omega_slosh * omega_slosh * state.slosh_angle
            - 2.0 * zeta_slosh * omega_slosh * state.slosh_vel
            + omega_slosh * omega_slosh * drive;
        state.slosh_vel += slosh_acc * dt;
        state.slosh_angle = (state.slosh_angle + state.slosh_vel * dt).clamp(-0.65, 0.65);
    } else {
        state.slosh_angle *= 0.90;
        state.slosh_vel = 0.0;
    }

    let has_carcass = slots.iter().any(|s| s.is_hanging_carcass);
    if has_carcass {
        let omega_c = 2.6;
        let zeta_c = 0.22;
        let c_acc = -omega_c * omega_c * state.carcass_angle
            - 2.0 * zeta_c * omega_c * state.carcass_vel
            + omega_c * omega_c * state.lateral_g * 0.72;
        state.carcass_vel += c_acc * dt;
        state.carcass_angle = (state.carcass_angle + state.carcass_vel * dt).clamp(-0.55, 0.55);
    } else {
        state.carcass_angle *= 0.90;
        state.carcass_vel = 0.0;
    }

    // Chassis roll & pitch + elastomer subframe torsion (±5 deg)
    let cross_slope = biome.cross_slope_deg * (if state.bogged { 1.35 } else { 0.45 });
    let target_roll = state.lateral_g * 14.0
        + state.slosh_angle.to_degrees() * 0.25
        + state.carcass_angle.to_degrees() * 0.30
        + cross_slope * 0.5;
    state.roll_deg += (target_roll - state.roll_deg) * (dt * 6.0).min(1.0);
    let target_pitch = -accel_ms2 * 1.4;
    state.pitch_deg += (target_pitch - state.pitch_deg) * (dt * 6.0).min(1.0);
    let twist_target = (biome.cross_slope_deg * 0.32 * (state.sim_time_s * 0.7).sin()
        + if state.bogged { 4.8 } else { 0.0 })
        .clamp(-veh.elastomer_max_deg, veh.elastomer_max_deg);
    state.twist_deg += (twist_target - state.twist_deg) * (dt * 4.5).min(1.0);

    // Recompute SRT including dynamic roll
    recompute_mass_cg(state, veh, slots);
    if state.srt_g < 0.28 && (state.lateral_g.abs() > 0.24 || biome.cross_slope_deg > 16.0) {
        state.rollover = true;
        state.deadbolt_bound = true;
    }

    // Intermodal host environmental dynamics
    match host_id {
        "HST-MAR-TRW" | "HST-MAR-BRG" => {
            let amp = if weather == "cyclone" || weather == "monsoon" { 32.0 } else { 18.0 };
            state.wave_heave_m = (state.sim_time_s * 0.85).sin() * if weather == "cyclone" { 1.65 } else { 0.72 };
            state.wave_roll_deg = (state.sim_time_s * 0.62).sin() * amp;
            state.ambient_pressure_kpa = 101.3;
            state.sling_sway_mm = 0.0;
            state.rail_cant_mm = 0.0;
            state.rail_shunt_g = 0.0;
        }
        "HST-AIR-ULD" => {
            // Cruise cabin decompression profile 101.3 kPa -> 18.5 kPa
            let wave = 0.5 - 0.5 * (state.sim_time_s * 0.12).cos();
            state.ambient_pressure_kpa = 101.3 - wave * 82.8;
            state.wave_heave_m = 0.0;
            state.wave_roll_deg = 0.0;
        }
        "HST-AIR-HEL" => {
            let max_cg_err = slots
                .iter()
                .map(|s| s.cg_offset_x_mm.abs().max(s.cg_offset_z_mm.abs()))
                .fold(0.0f32, f32::max);
            state.sling_sway_mm = max_cg_err + (state.sim_time_s * 1.4).sin().abs() * 14.0;
            state.ambient_pressure_kpa = 92.0;
        }
        "HST-RAL-FLR" => {
            state.rail_cant_mm = (state.sim_time_s * 0.25).sin() * 150.0;
            state.rail_shunt_g = if (state.sim_time_s as u32) % 14 == 0 { 4.0 } else { 0.3 };
            state.ambient_pressure_kpa = 101.3;
        }
        _ => {
            state.ambient_pressure_kpa = if biome.id == "alpine" { 86.0 } else { 101.3 };
            state.wave_heave_m = 0.0;
            state.wave_roll_deg = 0.0;
            state.sling_sway_mm = 0.0;
            state.rail_cant_mm = 0.0;
            state.rail_shunt_g = 0.0;
        }
    }
}

pub fn trigger_bogged_recovery_test(state: &mut PhysicsState) {
    state.bogged = true;
    state.deadbolt_bound = true;
    state.roll_deg = 18.0;
    state.twist_deg = 5.0;
    state.speed_ms = 0.0;
}
