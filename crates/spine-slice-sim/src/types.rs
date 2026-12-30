//! Canonical data types for SPINE & SLICE multi-physics, 48-byte NQuin tuples,
//! vehicle platforms, intermodal hosts, biomes, weather, and inspection profiles.
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use serde::{Deserialize, Serialize};

/// Compact 48-byte NQuin tuple mirroring QualiaDB's hot-path ledger layout.
/// 40 bytes payload (s, p, o, g, flags/timestamp) + 8-byte integrity checksum/tag.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct NQuin48 {
    pub subject_id: u64,
    pub predicate_id: u64,
    pub object_id: u64,
    pub graph_id: u64,
    pub timestamp_s: u32,
    pub rule_flags: u16,
    pub profile_mask: u16,
    pub payload_f32_q: i32,
    pub crc32_tag: u32,
}

impl NQuin48 {
    pub const BYTE_LEN: usize = 48;

    pub fn new(
        subject_id: u64,
        predicate_id: u64,
        object_id: u64,
        graph_id: u64,
        timestamp_s: u32,
        rule_flags: u16,
        profile_mask: u16,
        value: f32,
    ) -> Self {
        let payload_f32_q = (value * 100.0).round().clamp(i32::MIN as f32, i32::MAX as f32) as i32;
        let mut q = Self {
            subject_id,
            predicate_id,
            object_id,
            graph_id,
            timestamp_s,
            rule_flags,
            profile_mask,
            payload_f32_q,
            crc32_tag: 0,
        };
        q.crc32_tag = q.compute_tag();
        q
    }

    pub fn compute_tag(&self) -> u32 {
        let bytes = self.to_le_bytes();
        let mut h: u32 = 0x811c_9dc5;
        for &b in &bytes[..44] {
            h ^= b as u32;
            h = h.wrapping_mul(0x0100_0193);
        }
        h
    }

    pub fn to_le_bytes(&self) -> [u8; 48] {
        let mut out = [0u8; 48];
        out[0..8].copy_from_slice(&self.subject_id.to_le_bytes());
        out[8..16].copy_from_slice(&self.predicate_id.to_le_bytes());
        out[16..24].copy_from_slice(&self.object_id.to_le_bytes());
        out[24..32].copy_from_slice(&self.graph_id.to_le_bytes());
        out[32..36].copy_from_slice(&self.timestamp_s.to_le_bytes());
        out[36..38].copy_from_slice(&self.rule_flags.to_le_bytes());
        out[38..40].copy_from_slice(&self.profile_mask.to_le_bytes());
        out[40..44].copy_from_slice(&self.payload_f32_q.to_le_bytes());
        out[44..48].copy_from_slice(&self.crc32_tag.to_le_bytes());
        out
    }

    pub fn verify(&self) -> bool {
        self.crc32_tag == self.compute_tag()
    }
}

pub fn fnv1a_64(s: &str) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in s.bytes() {
        h ^= b as u64;
        h = h.wrapping_mul(0x0100_0000_01b3);
    }
    h
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct VehicleSpec {
    pub id: String,
    pub label: String,
    pub rack_id: String,
    pub rows: usize,
    pub cols: usize,
    pub max_tiers: usize,
    pub gvm_kg: f32,
    pub tare_kg: f32,
    pub front_axle_cap_kg: f32,
    pub rear_axle_cap_kg: f32,
    pub track_width_m: f32,
    pub wheelbase_m: f32,
    pub cg_empty_y_m: f32,
    pub cg_empty_z_m: f32,
    pub rack_base_y_m: f32,
    pub turn_circle_m: f32,
    pub max_power_kw: f32,
    pub fuel_cap_l: f32,
    pub is_electric: bool,
    pub has_hi_rail: bool,
    pub battery_cap_kwh: f32,
    pub elastomer_max_deg: f32,
    pub rail_adapter: String,
    pub max_swl_kg: f32,
}

impl VehicleSpec {
    pub fn catalog() -> Vec<VehicleSpec> {
        vec![
            VehicleSpec {
                id: "VEH-N45-URB".into(),
                label: "4.5–6.5 t Narrow Light 4x2".into(),
                rack_id: "RACK-N45".into(),
                rows: 2, cols: 2, max_tiers: 2,
                gvm_kg: 5500.0, tare_kg: 3250.0,
                front_axle_cap_kg: 2400.0, rear_axle_cap_kg: 3800.0,
                track_width_m: 1.72, wheelbase_m: 3.36,
                cg_empty_y_m: 0.78, cg_empty_z_m: 0.35,
                rack_base_y_m: 0.88, turn_circle_m: 10.5,
                max_power_kw: 110.0, fuel_cap_l: 100.0,
                is_electric: false, has_hi_rail: false, battery_cap_kwh: 0.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-750".into(), max_swl_kg: 750.0,
            },
            VehicleSpec {
                id: "VEH-N80-4X4".into(),
                label: "8.0 t Tactical 4x4 Crew Cab".into(),
                rack_id: "RACK-N80-S".into(),
                rows: 3, cols: 2, max_tiers: 2,
                gvm_kg: 8000.0, tare_kg: 4650.0,
                front_axle_cap_kg: 3100.0, rear_axle_cap_kg: 6000.0,
                track_width_m: 1.88, wheelbase_m: 3.84,
                cg_empty_y_m: 0.96, cg_empty_z_m: 0.38,
                rack_base_y_m: 1.04, turn_circle_m: 13.6,
                max_power_kw: 129.0, fuel_cap_l: 140.0,
                is_electric: false, has_hi_rail: false, battery_cap_kwh: 0.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-850".into(), max_swl_kg: 1000.0,
            },
            VehicleSpec {
                id: "VEH-F140-VOC".into(),
                label: "15.0 t Medium Vocational + Hi-Rail".into(),
                rack_id: "RACK-F140-M".into(),
                rows: 4, cols: 2, max_tiers: 2,
                gvm_kg: 15000.0, tare_kg: 7300.0,
                front_axle_cap_kg: 5500.0, rear_axle_cap_kg: 10500.0,
                track_width_m: 2.08, wheelbase_m: 4.55,
                cg_empty_y_m: 1.04, cg_empty_z_m: 0.42,
                rack_base_y_m: 1.12, turn_circle_m: 16.2,
                max_power_kw: 191.0, fuel_cap_l: 200.0,
                is_electric: false, has_hi_rail: true, battery_cap_kwh: 0.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-850+5mm".into(), max_swl_kg: 1250.0,
            },
            VehicleSpec {
                id: "VEH-F240-ISO".into(),
                label: "26.0 t Heavy 6x4 ISO-20ft Drop-Frame".into(),
                rack_id: "RACK-F240-L".into(),
                rows: 6, cols: 2, max_tiers: 2,
                gvm_kg: 26000.0, tare_kg: 11800.0,
                front_axle_cap_kg: 7500.0, rear_axle_cap_kg: 20000.0,
                track_width_m: 2.22, wheelbase_m: 5.75,
                cg_empty_y_m: 1.08, cg_empty_z_m: 0.48,
                rack_base_y_m: 1.16, turn_circle_m: 19.8,
                max_power_kw: 260.0, fuel_cap_l: 400.0,
                is_electric: false, has_hi_rail: false, battery_cap_kwh: 0.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-ISO".into(), max_swl_kg: 1500.0,
            },
            VehicleSpec {
                id: "VEH-FY320-8X4".into(),
                label: "32.0 t Twin-Steer 8x4 Heavy Plant".into(),
                rack_id: "RACK-FY320-XL".into(),
                rows: 8, cols: 2, max_tiers: 2,
                gvm_kg: 32000.0, tare_kg: 14000.0,
                front_axle_cap_kg: 13000.0, rear_axle_cap_kg: 21000.0,
                track_width_m: 2.28, wheelbase_m: 6.45,
                cg_empty_y_m: 1.12, cg_empty_z_m: 0.52,
                rack_base_y_m: 1.18, turn_circle_m: 22.4,
                max_power_kw: 294.0, fuel_cap_l: 450.0,
                is_electric: false, has_hi_rail: false, battery_cap_kwh: 0.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-850".into(), max_swl_kg: 1500.0,
            },
            VehicleSpec {
                id: "VEH-EV800-NXT".into(),
                label: "800 V BEV / H2 Fuel-Cell Vocational".into(),
                rack_id: "RACK-N80-S".into(),
                rows: 3, cols: 2, max_tiers: 2,
                gvm_kg: 12000.0, tare_kg: 6200.0,
                front_axle_cap_kg: 4600.0, rear_axle_cap_kg: 8200.0,
                track_width_m: 2.02, wheelbase_m: 4.10,
                cg_empty_y_m: 0.72, cg_empty_z_m: 0.25,
                rack_base_y_m: 1.00, turn_circle_m: 13.8,
                max_power_kw: 240.0, fuel_cap_l: 0.0,
                is_electric: true, has_hi_rail: false, battery_cap_kwh: 220.0,
                elastomer_max_deg: 5.0, rail_adapter: "CA-850+PWR-GWY-2448".into(), max_swl_kg: 1250.0,
            },
        ]
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct HostSpec {
    pub id: String,
    pub label: String,
    pub interface_sku: String,
    pub capacity_pods: usize,
    pub max_pod_kg: f32,
    pub mode: String,
}

impl HostSpec {
    pub fn catalog() -> Vec<HostSpec> {
        vec![
            HostSpec { id: "HST-MAR-TRW".into(), label: "Commercial Fishing Trawler".into(), interface_sku: "INT-MAR-DCK".into(), capacity_pods: 6, max_pod_kg: 1000.0, mode: "marine".into() },
            HostSpec { id: "HST-MAR-BRG".into(), label: "Coastal Ro-Ro Supply Barge".into(), interface_sku: "INT-MAR-BRG".into(), capacity_pods: 10, max_pod_kg: 1500.0, mode: "marine".into() },
            HostSpec { id: "HST-AGR-SLD".into(), label: "Orchard Tractor + 2-Bay Slave Sled".into(), interface_sku: "INT-ORC-SLD".into(), capacity_pods: 2, max_pod_kg: 900.0, mode: "agri".into() },
            HostSpec { id: "HST-CLN-ABT".into(), label: "Abattoir Clean-Room Rail Switch".into(), interface_sku: "INT-ABT-SW1".into(), capacity_pods: 8, max_pod_kg: 1200.0, mode: "cleanroom".into() },
            HostSpec { id: "HST-SEA-ISO".into(), label: "ISO 20/40HC Marine Reefer Liner".into(), interface_sku: "INT-ISO-20R".into(), capacity_pods: 20, max_pod_kg: 1500.0, mode: "iso".into() },
            HostSpec { id: "HST-AIR-ULD".into(), label: "IATA PMC Air Cargo Pallet (9.0g)".into(), interface_sku: "INT-ULD-PMC".into(), capacity_pods: 6, max_pod_kg: 1000.0, mode: "aviation".into() },
            HostSpec { id: "HST-AIR-HEL".into(), label: "Rotary-Wing External Sling Bridle".into(), interface_sku: "INT-HEL-BRD".into(), capacity_pods: 1, max_pod_kg: 850.0, mode: "heli".into() },
            HostSpec { id: "HST-RAL-FLR".into(), label: "Rail Corridor 4.0g Flatwagon".into(), interface_sku: "INT-RAL-20F".into(), capacity_pods: 10, max_pod_kg: 1500.0, mode: "rail".into() },
            HostSpec { id: "HST-DEP-ASR".into(), label: "Autonomous High-Bay AS/RS Dark-Store".into(), interface_sku: "DEP-ASR-CELL".into(), capacity_pods: 64, max_pod_kg: 1500.0, mode: "depot".into() },
            HostSpec { id: "HST-MOB-DLY".into(), label: "Customer Passive Mobility Dolly".into(), interface_sku: "MOB-DLY-01".into(), capacity_pods: 1, max_pod_kg: 1000.0, mode: "dolly".into() },
            HostSpec { id: "HST-MOB-DRN".into(), label: "AMR Under-Ride / Tracked UGV Drone".into(), interface_sku: "MOB-AMR-UND".into(), capacity_pods: 1, max_pod_kg: 1000.0, mode: "drone".into() },
        ]
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct BiomeSpec {
    pub id: String,
    pub label: String,
    pub ambient_c: f32,
    pub humidity_pct: f32,
    pub base_grip: f32,
    pub dust_rate: f32,
    pub salt_rate: f32,
    pub cross_slope_deg: f32,
    pub rolling_res: f32,
    pub battery_derate: f32,
}

impl BiomeSpec {
    pub fn by_id(id: &str) -> BiomeSpec {
        match id {
            "alpine" => BiomeSpec {
                id: "alpine".into(), label: "Victorian Alpine & High Country".into(),
                ambient_c: 2.0, humidity_pct: 68.0, base_grip: 0.62, dust_rate: 0.15,
                salt_rate: 0.05, cross_slope_deg: 11.0, rolling_res: 0.032, battery_derate: 0.80,
            },
            "outback" => BiomeSpec {
                id: "outback".into(), label: "Outback Red-Centre & Mining Corridor".into(),
                ambient_c: 47.0, humidity_pct: 14.0, base_grip: 0.72, dust_rate: 0.95,
                salt_rate: 0.02, cross_slope_deg: 4.0, rolling_res: 0.038, battery_derate: 0.92,
            },
            "coastal" => BiomeSpec {
                id: "coastal".into(), label: "Coastal Hinterland, Orchards & Port".into(),
                ambient_c: 21.0, humidity_pct: 82.0, base_grip: 0.78, dust_rate: 0.20,
                salt_rate: 0.85, cross_slope_deg: 7.0, rolling_res: 0.022, battery_derate: 1.00,
            },
            "archipelago" => BiomeSpec {
                id: "archipelago".into(), label: "Indo-Pacific Archipelago Disaster Zone".into(),
                ambient_c: 31.0, humidity_pct: 94.0, base_grip: 0.50, dust_rate: 0.18,
                salt_rate: 0.95, cross_slope_deg: 14.0, rolling_res: 0.048, battery_derate: 0.96,
            },
            _ => BiomeSpec {
                id: "metro".into(), label: "Metro & Peri-Urban Infrastructure".into(),
                ambient_c: 22.0, humidity_pct: 55.0, base_grip: 0.95, dust_rate: 0.08,
                salt_rate: 0.10, cross_slope_deg: 1.5, rolling_res: 0.015, battery_derate: 1.00,
            },
        }
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct CassetteSlot {
    pub bay_index: usize,
    pub row: usize,
    pub col: usize,
    pub tier: usize,
    pub sku: String,
    pub family: String,
    pub dry_mass_kg: f32,
    pub fluid_mass_kg: f32,
    pub height_u: f32,
    pub power_w: f32,       // positive = supply, negative = draw
    pub heat_kw: f32,       // positive = generator, negative = sink
    pub coupler_tier: u8,   // 0=passive, 1=U1, 2=U2, 3=U3
    pub is_fluid: bool,
    pub is_baffled: bool,
    pub is_hanging_carcass: bool,
    pub is_sanitary: bool,
    pub is_sewage: bool,
    pub is_flammable: bool,
    pub is_hazmat_bio: bool,
    pub is_fire_pump: bool,
    pub is_occupied: bool,
    pub is_ash_vacuum: bool,
    pub ash_temp_c: f32,
    pub ash_spray_on: bool,
    pub is_cip_dirty: bool,
    pub is_rf_emitter: bool,
    pub rf_inhibited: bool,
    pub is_exhaust_near: bool,
    pub is_server_rack: bool,
    pub cooling_damper_open: bool,
    pub pressure_kpa: f32,
    pub lel_pct: f32,
    pub neg_pressure_pa: f32,
    pub mkt_temp_c: f32,
    pub shock_peak_g: f32,
    pub clamped: bool,
    pub sac_plate_ok: bool,
    pub breather_ok: bool,
    pub isolation_mohm: f32,
    pub decay_pa_min: f32,
    pub swl_rating_kg: f32,
    pub cg_offset_x_mm: f32,
    pub cg_offset_z_mm: f32,
    pub earthing_ok: bool,
    pub flight_pin_ok: bool,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct CrownState {
    pub solar_kw: f32,
    pub has_gantry: bool,
    pub has_spray_crown: bool,
    pub has_aft_gate: bool,
    pub gullwings_open: bool,
    pub outriggers_down: bool,
    pub air_purge_on: bool,
    pub hi_rail_catenary_mode: bool,
    pub flight_mode_active: bool,
    pub hoist_height_m: f32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RuleResult {
    pub code: String,
    pub name: String,
    pub category: String,
    pub status: String, // "PASS", "WARN", "FAIL", "N/A"
    pub detail: String,
    pub remediation: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct TelemetrySnapshot {
    pub tick: u64,
    pub vehicle_id: String,
    pub host_id: String,
    pub biome_id: String,
    pub weather: String,
    pub assist_mode: String,
    pub total_mass_kg: f32,
    pub payload_kg: f32,
    pub front_axle_kg: f32,
    pub rear_axle_kg: f32,
    pub steer_pct: f32,
    pub cg_x_m: f32,
    pub cg_y_m: f32,
    pub cg_z_m: f32,
    pub srt_g: f32,
    pub roll_deg: f32,
    pub pitch_deg: f32,
    pub twist_deg: f32,
    pub slosh_deg: f32,
    pub carcass_sway_deg: f32,
    pub speed_ms: f32,
    pub x: f32,
    pub z: f32,
    pub heading_rad: f32,
    pub tyre_kpa: f32,
    pub diff_lock: bool,
    pub bogged: bool,
    pub deadbolt_bound: bool,
    pub rollover: bool,
    pub fuel_pct: f32,
    pub bus_voltage_v: f32,
    pub bus_supply_w: f32,
    pub bus_draw_w: f32,
    pub bus_loss_w: f32,
    pub load_shed_active: bool,
    pub battery_soc_pct: f32,
    pub hydronic_temp_c: f32,
    pub hydronic_q_kw: f32,
    pub radiator_fouling: f32,
    pub dust_level: f32,
    pub salt_corrosion: f32,
    pub ambient_pressure_kpa: f32,
    pub wave_heave_m: f32,
    pub wave_roll_deg: f32,
    pub sling_sway_mm: f32,
    pub rail_cant_mm: f32,
    pub rail_shunt_g: f32,
    pub air_purge_bar: f32,
    pub sac_plates_failed: usize,
    pub zinc_anode_pct: f32,
    pub rules_pass: usize,
    pub rules_warn: usize,
    pub rules_fail: usize,
    pub dispatch_cleared: bool,
    pub balance_aud: f64,
    pub sdg_credits: u32,
    pub loan_rate_pct: f32,
    pub nquin_count: usize,
    pub active_status: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct InspectionProfileView {
    pub profile: String,
    pub title: String,
    pub summary: String,
    pub tri_state_led: String,
    pub fields: Vec<(String, String)>,
    pub black_box_count: usize,
    pub nquin_hex_sample: Vec<String>,
}
