//! SPINE & SLICE — Rust/WASM multi-physics, 48 V DC nodal, hydronic enthalpy,
//! 36-rule SHACL/N3Logic sentinel, A* puzzle-deck cycler, and 4-gate workbench crate.
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

pub mod cycler_astar;
pub mod economy;
pub mod electrical_thermal;
pub mod physics;
pub mod rules_shacl;
pub mod types;
pub mod workbench;

use wasm_bindgen::prelude::*;
use cycler_astar::run_astar_cycler;
use economy::EconomyState;
use electrical_thermal::{step_nodal, NodalState};
use physics::{step_physics, trigger_bogged_recovery_test, PhysicsState};
use rules_shacl::{build_inspection_profile, evaluate_all_rules};
use types::{
    BiomeSpec, CassetteSlot, CrownState, HostSpec, NQuin48, RuleResult, TelemetrySnapshot,
    VehicleSpec,
};
use workbench::{certify_workbench_design, WorkbenchDesign};

#[wasm_bindgen]
pub struct SpineSliceSim {
    vehicles: Vec<VehicleSpec>,
    hosts: Vec<HostSpec>,
    veh_idx: usize,
    host_idx: usize,
    biome: BiomeSpec,
    weather: String,
    assist_mode: String,
    slots: Vec<CassetteSlot>,
    crown: CrownState,
    phys: PhysicsState,
    nodal: NodalState,
    econ: EconomyState,
    last_rules: Vec<RuleResult>,
    nquin_ledger: Vec<NQuin48>,
    black_box: Vec<(f32, f32, f32, f32)>, // (t, srt, bus_v, hydronic_c)
    tick: u64,
    active_status: String,
}

#[wasm_bindgen]
impl SpineSliceSim {
    #[wasm_bindgen(constructor)]
    pub fn new() -> SpineSliceSim {
        let vehicles = VehicleSpec::catalog();
        let hosts = HostSpec::catalog();
        let biome = BiomeSpec::by_id("coastal");
        let mut sim = SpineSliceSim {
            vehicles,
            hosts,
            veh_idx: 1, // VEH-N80-4X4 starter flagship
            host_idx: 8, // HST-DEP-ASR
            biome,
            weather: "clear".into(),
            assist_mode: "assisted".into(),
            slots: vec![],
            crown: CrownState {
                solar_kw: 2.4,
                has_gantry: true,
                has_spray_crown: false,
                has_aft_gate: true,
                gullwings_open: false,
                outriggers_down: false,
                air_purge_on: true,
                hi_rail_catenary_mode: false,
                flight_mode_active: false,
                hoist_height_m: 0.0,
            },
            phys: PhysicsState::default(),
            nodal: NodalState::default(),
            econ: EconomyState::default(),
            last_rules: vec![],
            nquin_ledger: vec![],
            black_box: vec![],
            tick: 0,
            active_status: "Ready at Depot Apron".into(),
        };
        sim.recompute_rules();
        sim
    }

    pub fn set_vehicle(&mut self, vehicle_id: &str) {
        if let Some(i) = self.vehicles.iter().position(|v| v.id == vehicle_id || v.rack_id == vehicle_id) {
            self.veh_idx = i;
            self.active_status = format!("Active platform: {}", self.vehicles[i].id);
            physics::recompute_mass_cg(&mut self.phys, &self.vehicles[i], &self.slots);
            self.recompute_rules();
        }
    }

    pub fn set_host(&mut self, host_id: &str) {
        if let Some(i) = self.hosts.iter().position(|h| h.id == host_id) {
            self.host_idx = i;
            self.crown.flight_mode_active = host_id == "HST-AIR-ULD";
            self.active_status = format!("Intermodal host: {}", self.hosts[i].id);
            self.recompute_rules();
        }
    }

    pub fn set_biome(&mut self, biome_id: &str) {
        self.biome = BiomeSpec::by_id(biome_id);
        self.active_status = format!("Biome switched: {}", self.biome.label);
        self.recompute_rules();
    }

    pub fn set_weather(&mut self, weather: &str) {
        self.weather = weather.to_string();
        self.active_status = format!("Weather: {}", weather);
    }

    pub fn set_assist_mode(&mut self, mode: &str) {
        self.assist_mode = if mode == "engineering" { "engineering".into() } else { "assisted".into() };
    }

    pub fn set_driving_helpers(&mut self, diff_lock: bool, tyre_kpa: f32) {
        self.phys.diff_lock = diff_lock;
        self.phys.tyre_kpa = tyre_kpa.clamp(120.0, 420.0);
    }

    pub fn set_pose(&mut self, x: f32, z: f32, heading_rad: f32, speed_ms: f32) {
        self.phys.x = x;
        self.phys.z = z;
        self.phys.heading_rad = heading_rad;
        self.phys.speed_ms = speed_ms;
    }

    pub fn set_slots_json(&mut self, json: &str) {
        if let Ok(parsed) = serde_json::from_str::<Vec<CassetteSlot>>(json) {
            self.slots = parsed;
            physics::recompute_mass_cg(&mut self.phys, &self.vehicles[self.veh_idx], &self.slots);
            self.recompute_rules();
        }
    }

    pub fn set_crown_json(&mut self, json: &str) {
        if let Ok(parsed) = serde_json::from_str::<CrownState>(json) {
            self.crown = parsed;
            self.recompute_rules();
        }
    }

    pub fn step(&mut self, throttle: f32, steer: f32, brake: f32, dt: f32) -> String {
        self.tick += 1;
        let veh = &self.vehicles[self.veh_idx];
        step_physics(
            &mut self.phys,
            veh,
            &self.biome,
            &self.slots,
            &self.hosts[self.host_idx].id,
            &self.weather,
            throttle,
            steer,
            brake,
            dt,
            self.nodal.battery_soc_pct,
        );
        step_nodal(
            &mut self.nodal,
            veh,
            &self.biome,
            &self.slots,
            &self.crown,
            self.phys.speed_ms,
            dt,
        );

        // 10 Hz black-box ring buffer (9000 samples = 15 min @ 10 Hz; keep 600 latest in browser)
        if self.tick % 6 == 0 {
            if self.black_box.len() >= 600 {
                self.black_box.remove(0);
            }
            self.black_box.push((
                self.phys.sim_time_s,
                self.phys.srt_g,
                self.nodal.bus_voltage_v,
                self.nodal.hydronic_temp_c,
            ));
            self.recompute_rules();
        }

        serde_json::to_string(&self.snapshot()).unwrap_or_else(|_| "{}".into())
    }

    pub fn get_telemetry_json(&self) -> String {
        serde_json::to_string(&self.snapshot()).unwrap_or_else(|_| "{}".into())
    }

    pub fn get_rules_json(&self) -> String {
        serde_json::to_string(&self.last_rules).unwrap_or_else(|_| "[]".into())
    }

    pub fn get_vehicles_json(&self) -> String {
        serde_json::to_string(&self.vehicles).unwrap_or_else(|_| "[]".into())
    }

    pub fn get_hosts_json(&self) -> String {
        serde_json::to_string(&self.hosts).unwrap_or_else(|_| "[]".into())
    }

    pub fn get_black_box_json(&self) -> String {
        serde_json::to_string(&self.black_box).unwrap_or_else(|_| "[]".into())
    }

    pub fn get_inspection_profile_json(&self, profile: &str) -> String {
        let view = build_inspection_profile(
            profile,
            &self.vehicles[self.veh_idx],
            &self.hosts[self.host_idx],
            &self.phys,
            &self.nodal,
            &self.last_rules,
            &self.nquin_ledger,
            self.black_box.len(),
        );
        serde_json::to_string(&view).unwrap_or_else(|_| "{}".into())
    }

    pub fn run_cycler_json(&self) -> String {
        let veh = &self.vehicles[self.veh_idx];
        let plan = run_astar_cycler(&self.slots, veh.rows, veh.cols);
        serde_json::to_string(&plan).unwrap_or_else(|_| "{}".into())
    }

    pub fn certify_workbench_json(&self, design_json: &str) -> String {
        match serde_json::from_str::<WorkbenchDesign>(design_json) {
            Ok(d) => serde_json::to_string(&certify_workbench_design(&d)).unwrap_or_else(|_| "{}".into()),
            Err(e) => format!(r#"{{"certified":false,"error":"{}"}}"#, e.to_string().replace('"', "'")),
        }
    }

    pub fn perform_service_action(&mut self, action: &str) -> String {
        let msg = match action {
            "swap_sac_plate" => {
                if self.econ.spare_sac_plates > 0 {
                    self.econ.spare_sac_plates -= 1;
                }
                for s in &mut self.slots {
                    s.sac_plate_ok = true;
                    s.isolation_mohm = 48.0;
                }
                "17 mm spanner: INT-SAC-ELC shear plate swapped & megohm check PASS (48 MΩ)."
            }
            "relief_cam_bolt" => {
                self.phys.deadbolt_bound = false;
                self.phys.twist_deg = 0.6;
                "19 mm eccentric cam-jacking bolt relieved deadbolt binding."
            }
            "winch_extract" => {
                self.phys.bogged = false;
                self.phys.rollover = false;
                self.phys.deadbolt_bound = false;
                self.phys.roll_deg = 0.0;
                self.phys.twist_deg = 0.0;
                "25 kN winch extracted chassis & cleared rollover state."
            }
            "replace_seal" => {
                if self.econ.spare_seals > 0 {
                    self.econ.spare_seals -= 1;
                }
                for s in &mut self.slots {
                    s.decay_pa_min = 4.2;
                    s.breather_ok = true;
                }
                "RPR-SEL-SIL silicone seal installed — decay 4.2 Pa/min (<= 15 Pa/min)."
            }
            "replace_anode" => {
                if self.econ.spare_anodes > 0 {
                    self.econ.spare_anodes -= 1;
                }
                self.nodal.zinc_anode_pct = 100.0;
                self.nodal.salt_corrosion = 0.0;
                "Sacrificial zinc anode replaced (100%)."
            }
            "purge_dust" => {
                self.nodal.dust_level = 0.0;
                self.nodal.radiator_fouling = 0.0;
                self.nodal.air_purge_bar = 0.42;
                "Radiator core blown out & 0.42 bar air purge verified."
            }
            "cip_wash" => {
                for s in &mut self.slots {
                    s.is_cip_dirty = false;
                }
                "DEP-CIP-01 80 °C sanitisation complete — Rule R cleared."
            }
            "refuel_recharge" => {
                self.nodal.fuel_pct = 100.0;
                self.nodal.battery_soc_pct = 100.0;
                "Fuel tank & 48 V / 800 V packs restored to 100%."
            }
            "simulate_bogged" => {
                trigger_bogged_recovery_test(&mut self.phys);
                "Test fault: truck bogged on 18° cross-slope — deadbolts bound!"
            }
            "simulate_shear_fault" => {
                if let Some(s) = self.slots.first_mut() {
                    s.sac_plate_ok = false;
                    s.isolation_mohm = 1.2;
                }
                "Test fault: INT-SAC-ELC connector plate sheared on Bay 1."
            }
            "earth_static_wand" => {
                for s in &mut self.slots {
                    s.earthing_ok = true;
                    s.flight_pin_ok = true;
                }
                "Rotorcraft static discharged to (500, 920, 220) strike pad."
            }
            "toggle_rf_inhibit" => {
                let any_active = self.slots.iter().any(|s| !s.rf_inhibited);
                for s in &mut self.slots {
                    s.rf_inhibited = any_active;
                }
                if any_active { "Dual-Trigger Flight-Mode RF-Inhibit ARMED." } else { "RF emitters active." }
            }
            _ => "Service action acknowledged.",
        };
        self.active_status = msg.to_string();
        self.recompute_rules();
        msg.to_string()
    }

    pub fn settle_mission_json(
        &mut self,
        mission_id: &str,
        base_rate: f64,
        sla_bonus: f64,
        sdg_yield: f64,
        fuel_cost: f64,
        consumables: f64,
        wear_cost: f64,
        fines: f64,
        sdg_credits: u32,
    ) -> String {
        let receipt = self.econ.settle_mission(
            mission_id, base_rate, sla_bonus, sdg_yield, fuel_cost, consumables, wear_cost, fines, sdg_credits,
        );
        self.active_status = format!("Mission {} settled: +${:.0} AUD", mission_id, receipt.net_payout_aud);
        serde_json::to_string(&receipt).unwrap_or_else(|_| "{}".into())
    }

    pub fn buy_upgrade(&mut self, upgrade_id: &str, cost_aud: f64) -> bool {
        self.econ.buy_upgrade(upgrade_id, cost_aud)
    }

    pub fn get_economy_json(&self) -> String {
        serde_json::to_string(&self.econ).unwrap_or_else(|_| "{}".into())
    }

    pub fn export_nquin_ledger_bytes(&self) -> Vec<u8> {
        let mut buf = Vec::with_capacity(self.nquin_ledger.len() * 48);
        for q in &self.nquin_ledger {
            buf.extend_from_slice(&q.to_le_bytes());
        }
        buf
    }

    fn recompute_rules(&mut self) {
        let ts = 1_735_560_000u32.wrapping_add((self.tick / 60) as u32);
        self.last_rules = evaluate_all_rules(
            &self.vehicles[self.veh_idx],
            &self.hosts[self.host_idx],
            &self.slots,
            &self.crown,
            &self.phys,
            &self.nodal,
            &mut self.nquin_ledger,
            ts,
        );
    }

    fn snapshot(&self) -> TelemetrySnapshot {
        let veh = &self.vehicles[self.veh_idx];
        let rules_pass = self.last_rules.iter().filter(|r| r.status == "PASS").count();
        let rules_warn = self.last_rules.iter().filter(|r| r.status == "WARN").count();
        let rules_fail = self.last_rules.iter().filter(|r| r.status == "FAIL").count();
        TelemetrySnapshot {
            tick: self.tick,
            vehicle_id: veh.id.clone(),
            host_id: self.hosts[self.host_idx].id.clone(),
            biome_id: self.biome.id.clone(),
            weather: self.weather.clone(),
            assist_mode: self.assist_mode.clone(),
            total_mass_kg: self.phys.total_mass_kg,
            payload_kg: self.phys.payload_kg,
            front_axle_kg: self.phys.front_axle_kg,
            rear_axle_kg: self.phys.rear_axle_kg,
            steer_pct: self.phys.steer_pct,
            cg_x_m: self.phys.cg_x_m,
            cg_y_m: self.phys.cg_y_m,
            cg_z_m: self.phys.cg_z_m,
            srt_g: self.phys.srt_g,
            roll_deg: self.phys.roll_deg,
            pitch_deg: self.phys.pitch_deg,
            twist_deg: self.phys.twist_deg,
            slosh_deg: self.phys.slosh_angle.to_degrees(),
            carcass_sway_deg: self.phys.carcass_angle.to_degrees(),
            speed_ms: self.phys.speed_ms,
            x: self.phys.x,
            z: self.phys.z,
            heading_rad: self.phys.heading_rad,
            tyre_kpa: self.phys.tyre_kpa,
            diff_lock: self.phys.diff_lock,
            bogged: self.phys.bogged,
            deadbolt_bound: self.phys.deadbolt_bound,
            rollover: self.phys.rollover,
            fuel_pct: self.nodal.fuel_pct,
            bus_voltage_v: self.nodal.bus_voltage_v,
            bus_supply_w: self.nodal.bus_supply_w,
            bus_draw_w: self.nodal.bus_draw_w,
            bus_loss_w: self.nodal.bus_loss_w,
            load_shed_active: self.nodal.load_shed_active,
            battery_soc_pct: self.nodal.battery_soc_pct,
            hydronic_temp_c: self.nodal.hydronic_temp_c,
            hydronic_q_kw: self.nodal.hydronic_q_kw,
            radiator_fouling: self.nodal.radiator_fouling,
            dust_level: self.nodal.dust_level,
            salt_corrosion: self.nodal.salt_corrosion,
            ambient_pressure_kpa: self.phys.ambient_pressure_kpa,
            wave_heave_m: self.phys.wave_heave_m,
            wave_roll_deg: self.phys.wave_roll_deg,
            sling_sway_mm: self.phys.sling_sway_mm,
            rail_cant_mm: self.phys.rail_cant_mm,
            rail_shunt_g: self.phys.rail_shunt_g,
            air_purge_bar: self.nodal.air_purge_bar,
            sac_plates_failed: self.slots.iter().filter(|s| !s.sac_plate_ok).count(),
            zinc_anode_pct: self.nodal.zinc_anode_pct,
            rules_pass,
            rules_warn,
            rules_fail,
            dispatch_cleared: rules_fail == 0,
            balance_aud: self.econ.balance_aud,
            sdg_credits: self.econ.sdg_credits,
            loan_rate_pct: self.econ.loan_rate_pct,
            nquin_count: self.nquin_ledger.len(),
            active_status: self.active_status.clone(),
        }
    }
}

impl Default for SpineSliceSim {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_slot(idx: usize, row: usize, col: usize, sku: &str) -> CassetteSlot {
        CassetteSlot {
            bay_index: idx, row, col, tier: 0,
            sku: sku.into(), family: "Test".into(),
            dry_mass_kg: 320.0, fluid_mass_kg: 0.0, height_u: 14.0,
            power_w: -400.0, heat_kw: 0.0, coupler_tier: 1,
            clamped: true, sac_plate_ok: true, breather_ok: true,
            isolation_mohm: 42.0, decay_pa_min: 4.0, swl_rating_kg: 1200.0,
            earthing_ok: true, flight_pin_ok: true, cooling_damper_open: true,
            pressure_kpa: 101.3, ..Default::default()
        }
    }

    #[test]
    fn nquin48_exact_size_and_crc() {
        assert_eq!(std::mem::size_of::<NQuin48>(), 48);
        let q = NQuin48::new(1, 2, 3, 4, 100, 7, 31, 0.44);
        assert!(q.verify());
        assert_eq!(q.to_le_bytes().len(), 48);
    }

    #[test]
    fn catalog_counts_vehicles_and_hosts() {
        let sim = SpineSliceSim::new();
        assert_eq!(sim.vehicles.len(), 6);
        assert_eq!(sim.hosts.len(), 11);
        assert_eq!(sim.last_rules.len(), 36);
    }

    #[test]
    fn rule_b_flags_forward_fire_pump() {
        let mut sim = SpineSliceSim::new();
        let mut p = sample_slot(0, 0, 0, "FIR-PMP-01");
        p.is_fire_pump = true;
        sim.slots = vec![p];
        sim.recompute_rules();
        let rb = sim.last_rules.iter().find(|r| r.code == "B").unwrap();
        assert_eq!(rb.status, "FAIL");
    }

    #[test]
    fn rule_aj1_flags_adjacent_sewage_and_cds() {
        let mut sim = SpineSliceSim::new();
        let mut s1 = sample_slot(0, 0, 0, "CMP-VAC-01");
        s1.is_sewage = true;
        let mut s2 = sample_slot(1, 0, 1, "CMP-CDS-STN");
        s2.is_sanitary = true;
        sim.slots = vec![s1, s2];
        sim.recompute_rules();
        let r = sim.last_rules.iter().find(|r| r.code == "AJ").unwrap();
        assert_eq!(r.status, "FAIL");
    }

    #[test]
    fn rule_aj2_flags_hot_ash() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 2, 0, "CMP-VAC-01");
        s.is_ash_vacuum = true;
        s.ash_temp_c = 72.0;
        s.ash_spray_on = false;
        sim.slots = vec![s];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "AJ").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_e_flags_high_fluid() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "TNK-WTR-RAW");
        s.is_fluid = true;
        s.fluid_mass_kg = 400.0;
        s.tier = 1;
        sim.slots = vec![s];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "E").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_j_aviation_rf_inhibit() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 0, 0, "COM-SAT-01");
        s.is_rf_emitter = true;
        s.rf_inhibited = false;
        sim.slots = vec![s];
        sim.set_host("HST-AIR-ULD");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "J").unwrap().status, "FAIL");
        sim.perform_service_action("toggle_rf_inhibit");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "J").unwrap().status, "PASS");
    }

    #[test]
    fn rule_l_heli_sling_cg() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 0, 0, "AIR-HEL-RES");
        s.cg_offset_x_mm = 65.0;
        sim.slots = vec![s];
        sim.set_host("HST-AIR-HEL");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "L").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_m_catenary_interlock() {
        let mut sim = SpineSliceSim::new();
        sim.crown.hi_rail_catenary_mode = true;
        sim.crown.hoist_height_m = 1.2;
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "M").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_y_apu_fuel_floor() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "PWR-APU-01");
        s.power_w = 5000.0;
        sim.slots = vec![s];
        sim.nodal.fuel_pct = 20.0;
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "Y").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_aa_hazmat_lel() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "VOL-BAT-QRN");
        s.lel_pct = 28.0;
        sim.slots = vec![s];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "AA").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_ai_occupant_interlock() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "MED-POD-01");
        s.is_occupied = true;
        sim.slots = vec![s];
        sim.phys.speed_ms = 5.0;
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "AI").unwrap().status, "FAIL");
    }

    #[test]
    fn physics_step_and_slosh_run_clean() {
        let mut sim = SpineSliceSim::new();
        let mut tank = sample_slot(0, 1, 0, "TNK-WST-SEW");
        tank.is_fluid = true;
        tank.is_baffled = false;
        tank.fluid_mass_kg = 500.0;
        sim.slots = vec![tank];
        for _ in 0..120 {
            sim.step(0.7, 0.4, 0.0, 1.0 / 60.0);
        }
        assert!(sim.phys.speed_ms > 0.5);
        assert!(sim.phys.srt_g > 0.05 && sim.phys.srt_g < 1.25);
        assert!(sim.nodal.bus_voltage_v >= 42.5 && sim.nodal.bus_voltage_v <= 58.0);
    }

    #[test]
    fn bogged_and_servicing_recovery() {
        let mut sim = SpineSliceSim::new();
        sim.slots = vec![sample_slot(0, 2, 0, "PWR-BAT-01")];
        sim.perform_service_action("simulate_bogged");
        assert!(sim.phys.bogged && sim.phys.deadbolt_bound);
        sim.perform_service_action("relief_cam_bolt");
        assert!(!sim.phys.deadbolt_bound);
        sim.perform_service_action("winch_extract");
        assert!(!sim.phys.bogged);
    }

    #[test]
    fn shear_plate_fault_and_swap() {
        let mut sim = SpineSliceSim::new();
        sim.slots = vec![sample_slot(0, 1, 0, "PWR-BAT-01")];
        sim.perform_service_action("simulate_shear_fault");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "S").unwrap().status, "FAIL");
        sim.perform_service_action("swap_sac_plate");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "S").unwrap().status, "PASS");
    }

    #[test]
    fn astar_cycler_runs_under_10ms() {
        let mut sim = SpineSliceSim::new();
        let mut p = sample_slot(0, 0, 0, "FIR-PMP-01");
        p.is_fire_pump = true;
        sim.slots = vec![p, sample_slot(1, 0, 1, "PWR-BAT-01"), sample_slot(2, 1, 0, "CMP-CDS-STN")];
        let plan = run_astar_cycler(&sim.slots, 3, 2);
        assert!(plan.elapsed_ms < 10.0);
        assert!(plan.final_cost <= plan.initial_cost);
    }

    #[test]
    fn workbench_4gate_certification_pass_and_fail() {
        let ok = WorkbenchDesign {
            sku: "CUS-SOL-01".into(),
            title: "Custom Solar Sensor Pod".into(),
            family: "Energy".into(),
            height_u: 14.0,
            enclosure_material: "marine-5083".into(),
            coupler_tier: 2,
            insulation_mohm: 42.0,
            pressure_decay_pa_min: 6.5,
            has_blk_pri_ip68: true,
            has_sac_plate: true,
            has_status_leds: true,
            parts: vec![workbench::WorkbenchPart {
                id: "p1".into(), label: "LFP Pack".into(),
                x_mm: 500.0, z_mm: 460.0, y_mm: 200.0, mass_kg: 180.0, power_w: 2400.0,
            }],
        };
        assert!(certify_workbench_design(&ok).certified);

        let mut bad = ok;
        bad.insulation_mohm = 2.0;
        assert!(!certify_workbench_design(&bad).certified);
    }

    #[test]
    fn economy_payout_and_green_discount() {
        let mut econ = EconomyState::default();
        let r = econ.settle_mission("M1", 10000.0, 2000.0, 3000.0, 800.0, 200.0, 300.0, 0.0, 500);
        assert!((r.net_payout_aud - 13700.0).abs() < 0.01);
        assert!(econ.loan_rate_pct < 7.4);
        assert!(econ.buy_upgrade("DEP-CIP-01", 25000.0));
        assert!(!econ.buy_upgrade("DEP-CIP-01", 25000.0));
    }

    #[test]
    fn all_five_inspection_profiles_emit() {
        let sim = SpineSliceSim::new();
        for p in ["Profile-OPS", "Profile-SC", "Profile-MNT", "Profile-REG", "Profile-OEM-WRN"] {
            let j = sim.get_inspection_profile_json(p);
            assert!(j.contains(p));
        }
    }

    #[test]
    fn all_five_biomes_distinct() {
        let ids = ["alpine", "outback", "coastal", "metro", "archipelago"];
        let temps: Vec<f32> = ids.iter().map(|i| BiomeSpec::by_id(i).ambient_c).collect();
        assert_eq!(temps[0], 2.0);
        assert_eq!(temps[1], 47.0);
    }

    #[test]
    fn outback_dust_and_marine_salt_fouling() {
        let mut sim = SpineSliceSim::new();
        sim.set_biome("outback");
        sim.crown.air_purge_on = false;
        for _ in 0..300 {
            sim.step(0.6, 0.0, 0.0, 0.05);
        }
        assert!(sim.nodal.dust_level > 0.0);
        assert!(sim.nodal.radiator_fouling > 0.0);

        sim.set_biome("archipelago");
        for _ in 0..300 {
            sim.step(0.2, 0.0, 0.0, 0.05);
        }
        assert!(sim.nodal.zinc_anode_pct < 100.0);
    }

    #[test]
    fn nquin_ledger_export_is_multiple_of_48() {
        let mut sim = SpineSliceSim::new();
        sim.recompute_rules();
        let bytes = sim.export_nquin_ledger_bytes();
        assert!(!bytes.is_empty());
        assert_eq!(bytes.len() % 48, 0);
    }

    #[test]
    fn rule_r_cip_dirty_and_clean() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "CLD-ABT-01");
        s.is_cip_dirty = true;
        sim.slots = vec![s];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "R").unwrap().status, "FAIL");
        sim.perform_service_action("cip_wash");
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "R").unwrap().status, "PASS");
    }

    #[test]
    fn rule_i_flags_sanitary_next_to_flammable() {
        let mut sim = SpineSliceSim::new();
        let mut a = sample_slot(0, 0, 0, "CLD-HRT-01");
        a.is_sanitary = true;
        let mut b = sample_slot(1, 0, 1, "TNK-FUE-DSL");
        b.is_flammable = true;
        sim.slots = vec![a, b];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "I").unwrap().status, "FAIL");
    }

    #[test]
    fn rule_ah_flags_closed_compute_damper() {
        let mut sim = SpineSliceSim::new();
        let mut s = sample_slot(0, 1, 0, "COM-CMP-01");
        s.is_server_rack = true;
        s.cooling_damper_open = false;
        sim.slots = vec![s];
        sim.recompute_rules();
        assert_eq!(sim.last_rules.iter().find(|r| r.code == "AH").unwrap().status, "FAIL");
    }
}
