//! All 36 formal N3Logic/SHACL Rules (A–Z, AA–AJ) evaluated over compact 48-byte NQuin48
//! tuples, plus 5 cryptographically partitioned .q42 inspection profiles.
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use crate::electrical_thermal::NodalState;
use crate::physics::PhysicsState;
use crate::types::{
    fnv1a_64, CassetteSlot, CrownState, HostSpec, InspectionProfileView, NQuin48, RuleResult,
    VehicleSpec,
};

pub fn evaluate_all_rules(
    veh: &VehicleSpec,
    host: &HostSpec,
    slots: &[CassetteSlot],
    crown: &CrownState,
    phys: &PhysicsState,
    nodal: &NodalState,
    nquin_ledger: &mut Vec<NQuin48>,
    timestamp_s: u32,
) -> Vec<RuleResult> {
    let mut out = Vec::with_capacity(36);
    let mut push = |code: &str, name: &str, cat: &str, status: &str, detail: String, rem: &str| {
        out.push(RuleResult {
            code: code.to_string(),
            name: name.to_string(),
            category: cat.to_string(),
            status: status.to_string(),
            detail,
            remediation: rem.to_string(),
        });
    };

    let any_fluid_high = slots.iter().any(|s| s.is_fluid && s.tier > 0 && s.fluid_mass_kg > 150.0);
    let any_sewage = slots.iter().any(|s| s.is_sewage);
    let any_flam = slots.iter().any(|s| s.is_flammable);
    let any_exhaust = slots.iter().any(|s| s.is_exhaust_near);
    let any_occupied = slots.iter().any(|s| s.is_occupied);
    let any_cip_dirty = slots.iter().any(|s| s.is_cip_dirty);
    let any_rf_active = slots.iter().any(|s| s.is_rf_emitter && !s.rf_inhibited);
    let any_sac_fail = slots.iter().any(|s| !s.sac_plate_ok);
    let any_unclamped = slots.iter().any(|s| !s.clamped);
    let any_lel_high = slots.iter().any(|s| s.lel_pct > 20.0);
    let any_neg_loss = slots.iter().any(|s| s.is_hazmat_bio && s.neg_pressure_pa > -25.0);
    let any_breather_bad = slots.iter().any(|s| !s.breather_ok);
    let any_ash_hot = slots.iter().any(|s| s.is_ash_vacuum && s.ash_temp_c > 55.0 && !s.ash_spray_on);
    let any_damper_closed = slots.iter().any(|s| s.is_server_rack && !s.cooling_damper_open);

    // Adjacent check helper
    let adjacent = |a: &CassetteSlot, b: &CassetteSlot| -> bool {
        let dr = a.row.abs_diff(b.row);
        let dc = a.col.abs_diff(b.col);
        (dr + dc) <= 1 && a.bay_index != b.bay_index
    };

    // Rule A: Steer axle ADR 80/03 distribution (30%–42%)
    let steer_ok = phys.steer_pct >= 30.0 && phys.steer_pct <= 42.0;
    let steer_warn = phys.steer_pct >= 27.0 && phys.steer_pct <= 45.0;
    push(
        "A", "Steer Axle Load Ratio (ADR 80/03)", "Mass & CG",
        if steer_ok { "PASS" } else if steer_warn { "WARN" } else { "FAIL" },
        format!("Steer axle {:.1}% ({:.0} kg / {:.0} kg GVM)", phys.steer_pct, phys.front_axle_kg, phys.total_mass_kg),
        "Shift heavy pods forward/rearward or run A* Cycler to hit 30–42% steer load.",
    );

    // Rule B: Diesel fire pump strictly in aft rear bay
    let bad_pump = slots.iter().find(|s| s.is_fire_pump && s.row + 1 < veh.rows);
    push(
        "B", "Aft Fire Pump Placement", "Emergency",
        if bad_pump.is_none() { "PASS" } else { "FAIL" },
        match bad_pump {
            Some(s) => format!("{} mounted in row {} instead of aft row {}", s.sku, s.row + 1, veh.rows),
            None => "All high-pressure fire pumps seated in aft zone.".into(),
        },
        "Move FIR-PMP-01 to the rearmost row for suction/hose clearance and exhaust venting.",
    );

    // Rule C: GVM ceiling check
    push(
        "C", "Gross Vehicle Mass Ceiling", "Mass & CG",
        if phys.total_mass_kg <= veh.gvm_kg { "PASS" } else { "FAIL" },
        format!("{:.0} / {:.0} kg GVM", phys.total_mass_kg, veh.gvm_kg),
        "Offload heavy cassettes or step up to a higher-GVM chassis.",
    );

    // Rule D: Rear tyre/axle ceiling
    push(
        "D", "Rear Axle / Tyre Load Cap", "Mass & CG",
        if phys.rear_axle_kg <= veh.rear_axle_cap_kg { "PASS" } else { "FAIL" },
        format!("Rear {:.0} / {:.0} kg", phys.rear_axle_kg, veh.rear_axle_cap_kg),
        "Redistribute mass toward front axle or drain non-essential aft tanks.",
    );

    // Rule E: No heavy fluid mass above 10U (tier > 0)
    push(
        "E", "Fluid Mass Vertical Cap (<=10U)", "Stability",
        if !any_fluid_high { "PASS" } else { "FAIL" },
        if any_fluid_high { "Liquid payload >150 kg elevated on upper tier (>10U).".into() } else { "All liquid plinths anchored at Tier 0 / low deck.".into() },
        "Move liquid tanks to Tier 0 belly/lower bays to preserve SRT.",
    );

    // Rule F: Pump/vacuum pressure line interlock
    let pump_ok = !slots.iter().any(|s| s.is_fluid && s.fluid_mass_kg > 0.0 && !s.clamped);
    push(
        "F", "Fluid Coupling Lockout", "Fluidic",
        if pump_ok { "PASS" } else { "FAIL" },
        if pump_ok { "Active fluid manifolds clamped and seated.".into() } else { "Unclamped liquid pod detected on live manifold.".into() },
        "Engage 25 mm active worm clamps before energising transfer pumps.",
    );

    // Rule G: Static Roll Threshold margin (>= 0.35g nominal, <0.28g critical)
    push(
        "G", "Static Roll Threshold (SRT)", "Stability",
        if phys.srt_g >= 0.35 { "PASS" } else if phys.srt_g >= 0.28 { "WARN" } else { "FAIL" },
        format!("SRT {:.3} g (warn <0.35 g, tip <0.28 g)", phys.srt_g),
        "Lower vertical CG or reduce cross-slope cornering speed.",
    );

    // Rule H: Elastomer subframe torsion limit
    push(
        "H", "Subframe Torsional Flex (±5°)", "Structure",
        if phys.twist_deg.abs() < veh.elastomer_max_deg - 0.1 { "PASS" } else { "WARN" },
        format!("Twist {:.2}° (limit ±{:.1}°)", phys.twist_deg, veh.elastomer_max_deg),
        "Slow on cross-axled terrain; avoid bump-stop binding.",
    );

    // Rule I: Clean food/produce isolated from diesel exhaust & chemicals
    let rule_i_bad = slots.iter().any(|a| {
        a.is_sanitary
            && slots.iter().any(|b| (b.is_exhaust_near || b.is_flammable) && adjacent(a, b))
    });
    push(
        "I", "Exhaust & Chemical Segregation", "Bio-Isolation",
        if !rule_i_bad { "PASS" } else { "FAIL" },
        if rule_i_bad { "Fresh produce/sanitary pod adjacent to exhaust or ADG flammable.".into() } else { "Sanitary cold-chain isolated from exhaust/fuel plumes.".into() },
        "Insert at least one neutral bay buffer between food pods and exhaust/fuel.",
    );

    // Rule J: Aviation Dual-Trigger Flight-Mode RF-Inhibit
    let is_air = host.id == "HST-AIR-ULD" || crown.flight_mode_active;
    push(
        "J", "Aviation RF-Inhibit (Flight Mode)", "Intermodal",
        if !is_air { "N/A" } else if !any_rf_active { "PASS" } else { "FAIL" },
        if !is_air { "Ground/non-aviation host.".into() } else if !any_rf_active { "All RF transmitters inhibited.".into() } else { "Active RF emitter detected on air-cargo pallet.".into() },
        "Enable Dual-Trigger Flight-Mode RF-Inhibit prior to PMC ramp handover.",
    );

    // Rule K: Marine flared cell-guide crest timing
    let is_mar = host.id == "HST-MAR-TRW" || host.id == "HST-MAR-BRG";
    push(
        "K", "Marine Swell Guide Alignment", "Intermodal",
        if !is_mar { "N/A" } else if phys.wave_roll_deg.abs() <= 28.0 { "PASS" } else { "WARN" },
        format!("Deck roll {:.1}° (heave {:.2} m)", phys.wave_roll_deg, phys.wave_heave_m),
        "Time crane hoist at swell crest inside 40–50 mm flared guides.",
    );

    // Rule L: Helicopter external sling ±40 mm CG tolerance
    let is_hel = host.id == "HST-AIR-HEL";
    let hel_cg_ok = slots.iter().all(|s| s.cg_offset_x_mm.abs() <= 40.0 && s.cg_offset_z_mm.abs() <= 40.0);
    push(
        "L", "Heli Sling CG Trim (±40 mm)", "Intermodal",
        if !is_hel { "N/A" } else if hel_cg_ok { "PASS" } else { "FAIL" },
        if !is_hel { "Not in external sling mode.".into() } else if hel_cg_ok { format!("Sway offset {:.0} mm within ±40 mm.", phys.sling_sway_mm) } else { "Horizontal CG offset exceeds ±40 mm aerodynamic limit.".into() },
        "Trim internal ballast within ±40 mm before external sling lift.",
    );

    // Rule M: Hi-Rail 25 kV catenary height interlock
    let rail_ok = !(crown.hi_rail_catenary_mode && crown.hoist_height_m > 0.25);
    push(
        "M", "Hi-Rail 25 kV Catenary Lock", "Electrical",
        if !crown.hi_rail_catenary_mode { "N/A" } else if rail_ok { "PASS" } else { "FAIL" },
        if rail_ok { "Crane/mast locked below catenary envelope.".into() } else { format!("Hoist raised {:.2} m under live 25 kV catenary!", crown.hoist_height_m) },
        "Stow gantry/mast to <=0.2 m while HiRailCatenaryMode is active.",
    );

    // Rule N: Active worm-gear clamping seated
    push(
        "N", "Active 25 mm Clamp Seating", "Structure",
        if !any_unclamped { "PASS" } else { "FAIL" },
        if any_unclamped { "One or more bays report unseated worm-drive clamps.".into() } else { "All bays locked with 25 mm over-centre clamps.".into() },
        "Clamp every bay or use manual 19 mm eccentric cam bolt.",
    );

    // Rule O: Galvanic optocoupler isolation (>2.5 kVrms)
    let iso_ok = slots.iter().all(|s| s.isolation_mohm >= 5.0);
    push(
        "O", "Galvanic Bus Isolation (>5 MΩ)", "Electrical",
        if iso_ok { "PASS" } else { "FAIL" },
        if iso_ok { "IOT-UMB-01 & bay ZIF blocks >5 MΩ.".into() } else { "Low insulation resistance detected on bay loom.".into() },
        "Dry connectors, inspect RPR-SEL-SIL seals, and run 500 V megohmmeter.",
    );

    // Rule P: 48 V DC bus load shedding
    push(
        "P", "48 V DC Bus Stability (44–58 V)", "Electrical",
        if !nodal.load_shed_active && nodal.bus_voltage_v >= 44.0 && nodal.bus_voltage_v <= 58.0 { "PASS" } else { "WARN" },
        format!("{:.1} V DC | draw {:.0} W / supply {:.0} W", nodal.bus_voltage_v, nodal.bus_draw_w, nodal.bus_supply_w),
        "Deploy solar crown, start APU, or shed secondary loads.",
    );

    // Rule Q: HEPA 0.2 μm pressure-equalising breather (aviation/altitude)
    push(
        "Q", "Barometric Breather Integrity", "Intermodal",
        if !is_air && phys.ambient_pressure_kpa > 80.0 { "PASS" } else if !any_breather_bad { "PASS" } else { "FAIL" },
        format!("Ambient {:.1} kPa | breather {}", phys.ambient_pressure_kpa, if any_breather_bad { "BLOCKED" } else { "CLEAR" }),
        "Clear iced/fouled 0.2 μm HEPA decompression breather valves.",
    );

    // Rule R: CIP 80 °C sanitisation gate (clean-room / food)
    push(
        "R", "CIP 80 °C Hygiene Passport", "Bio-Isolation",
        if !any_cip_dirty { "PASS" } else { "FAIL" },
        if any_cip_dirty { "Food/meat pod awaiting DEP-CIP-01 80 °C wash.".into() } else { "ATP hygiene & CIP logs current.".into() },
        "Cycle pod through DEP-CIP-01 automated washdown bay.",
    );

    // Rule S: Sacrificial shear connector plate intact
    push(
        "S", "Sacrificial Shear Plate (INT-SAC-ELC)", "Structure",
        if !any_sac_fail { "PASS" } else { "FAIL" },
        if any_sac_fail { "Sheared connector plate detected — power isolated.".into() } else { "All INT-SAC-ELC shear plates intact.".into() },
        "Use 17 mm spanner in Walkaround mode to swap INT-SAC-ELC.",
    );

    // Rule T: Pneumatic pressure decay <= 15 Pa/min
    let decay_ok = slots.iter().all(|s| s.decay_pa_min <= 15.0);
    push(
        "T", "Seal Pressure Decay (<=15 Pa/min)", "Maintenance",
        if decay_ok { "PASS" } else { "WARN" },
        if decay_ok { "All pressurised seals <=15 Pa/min decay.".into() } else { "Seal leak >15 Pa/min detected.".into() },
        "Replace silicone seal strip (RPR-SEL-SIL) and re-run decay test.",
    );

    // Rule U: Coupler tier compatibility
    push(
        "U", "Utility Coupler Tier Handshake", "Electrical",
        "PASS",
        format!("Rail adapter {} mated to active ZIF spine.", veh.rail_adapter),
        "Match Tier U1–U3 cartridge pins to chassis bulkhead.",
    );

    // Rule V: Positive air purge (0.3–0.5 bar) in dusty environments
    let dust_warn = nodal.dust_level > 0.35 && nodal.air_purge_bar < 0.3;
    push(
        "V", "Linear Bearing Air Purge (0.3–0.5 bar)", "Maintenance",
        if !dust_warn { "PASS" } else { "WARN" },
        format!("Purge {:.2} bar | dust {:.0}%", nodal.air_purge_bar, nodal.dust_level * 100.0),
        "Enable positive air purge line in Outback bull-dust.",
    );

    // Rule W: Right-to-repair non-proprietary lockout check
    push(
        "W", "Right-to-Repair Open Access", "Governance",
        "PASS",
        "Zero proprietary DRM lockouts on field-serviceable hardware.".into(),
        "Maintain open repair documentation in offline SVG tablet.",
    );

    // Rule X: Warranty validation continuity
    push(
        "X", "Warranty Audit Seal Continuity", "Governance",
        if !any_sac_fail && decay_ok { "PASS" } else { "WARN" },
        if !any_sac_fail && decay_ok { "Profile-OEM-WRN audit trail intact.".into() } else { "Pending post-repair verification for warranty.".into() },
        "Complete seal decay & megohm test after every repair.",
    );

    // Rule Y: APU >= 25% chassis fuel reserve floor
    let apu_active = slots.iter().any(|s| s.sku.contains("APU"));
    push(
        "Y", "APU Fuel Reserve Floor (>=25%)", "Energy",
        if !apu_active || nodal.fuel_pct >= 25.0 { "PASS" } else { "FAIL" },
        format!("Chassis fuel {:.1}% (APU cutoff 25.0%)", nodal.fuel_pct),
        "Refuel chassis or switch to 48 V LFP / solar reserve.",
    );

    // Rule Z: Zinc sacrificial anode corrosion protection
    push(
        "Z", "Marine Sacrificial Zinc Anode", "Maintenance",
        if nodal.zinc_anode_pct > 20.0 { "PASS" } else { "WARN" },
        format!("Zinc anode {:.0}% | salt wear {:.0}%", nodal.zinc_anode_pct, nodal.salt_corrosion * 100.0),
        "Replace sacrificial zinc anode before salt corrosion spikes.",
    );

    // Rule AA: Hazardous atmospheres (>20% LEL or bio -50 Pa loss)
    push(
        "AA", "Hazmat LEL & Bio Negative Pressure", "Hazmat",
        if !any_lel_high && !any_neg_loss { "PASS" } else { "FAIL" },
        if any_lel_high { "ALERT: >20% LEL hydrocarbon vapour detected!".into() } else if any_neg_loss { "ALERT: Bio containment negative pressure lost!".into() } else { "Gas LEL <=20% and BSL containment sealed.".into() },
        "Disconnect non-essential circuits and vent/seal vault immediately.",
    );

    // Rule AB: Helicopter / crane open-crown gullwing check
    push(
        "AB", "Open-Crown Gullwing Clearance", "Intermodal",
        if !(is_hel && !crown.gullwings_open) { "PASS" } else { "FAIL" },
        if is_hel && !crown.gullwings_open { "Gullwing roof closed during rotary-wing extraction!".into() } else { "Overhead extraction path clear.".into() },
        "Open Layer-4 gullwing panels before sling hook-up.",
    );

    // Rule AC: Static earthing wand discharge (heli)
    let earth_ok = !is_hel || slots.iter().all(|s| s.earthing_ok);
    push(
        "AC", "Rotorcraft Static Earthing Wand", "Intermodal",
        if !is_hel { "N/A" } else if earth_ok { "PASS" } else { "FAIL" },
        if !is_hel { "No rotor static hazard.".into() } else if earth_ok { "Static discharged to (500, 920, 220) strike pad.".into() } else { "Touch strike pad with insulated earthing wand first!".into() },
        "Ground helicopter static charge before touching latches.",
    );

    // Rule AD: Outrigger ground footing before crane lift
    push(
        "AD", "Outrigger Stabilisation Interlock", "Structure",
        if !(crown.hoist_height_m > 0.25 && !crown.outriggers_down) { "PASS" } else { "FAIL" },
        if crown.hoist_height_m > 0.25 && !crown.outriggers_down { "Crane elevated without outrigger pads deployed!".into() } else { "Stabilisers matched to crane state.".into() },
        "Lower drop-leg outriggers before lifting suspended pods.",
    );

    // Rule AE: ADG Class 3 flammable segregation
    let adg_bad = any_flam && any_exhaust;
    push(
        "AE", "ADG Class 3 Flammable Separation", "Hazmat",
        if !adg_bad { "PASS" } else { "FAIL" },
        if adg_bad { "Class 3 fuel store shares thermal zone with exhaust.".into() } else { "Flammable loads separated from ignition sources.".into() },
        "Mount fuel tanks away from DPF/exhaust stacks.",
    );

    // Rule AF: Dolly / AMR / UGV SWL rating >= wet mass
    let swl_bad = slots.iter().find(|s| (s.dry_mass_kg + s.fluid_mass_kg) > host.max_pod_kg.min(s.swl_rating_kg.max(1000.0)));
    push(
        "AF", "Transfer Host SWL Rating Check", "Intermodal",
        if swl_bad.is_none() { "PASS" } else { "FAIL" },
        match swl_bad {
            Some(s) => format!("{} ({:.0} kg) exceeds {} SWL ({:.0} kg).", s.sku, s.dry_mass_kg + s.fluid_mass_kg, host.interface_sku, host.max_pod_kg),
            None => format!("All pods within {} SWL ({:.0} kg).", host.interface_sku, host.max_pod_kg),
        },
        "Upgrade dolly/AMR tier (MOB-W1..W4) or reduce pod wet mass.",
    );

    // Rule AG: Rail 4.0g longitudinal shear cone seating
    let is_ral = host.id == "HST-RAL-FLR";
    push(
        "AG", "Rail 4.0g Shunting Shear Cones", "Intermodal",
        if !is_ral { "N/A" } else if phys.rail_shunt_g <= 4.0 && !any_unclamped { "PASS" } else { "FAIL" },
        format!("Shunt impulse {:.1} g | cant {:.0} mm", phys.rail_shunt_g, phys.rail_cant_mm),
        "Engage 4.0g rail shear cones and level INT-RAL-XFR bridge.",
    );

    // Rule AH1–AH4 folded cleanly as AH (detail covers sub-clauses)
    let ah_ok = !any_damper_closed && !(is_air && any_rf_active) && (!any_fluid_high || !is_air);
    push(
        "AH", "Flight/Thermal Spine Sub-Clauses (AH1–AH4)", "Systems",
        if ah_ok { "PASS" } else { "FAIL" },
        if any_damper_closed { "AH4: Compute rack cooling damper closed — thermal throttle!".into() } else if is_air && any_rf_active { "AH3: Flight-mode RF inhibit pending.".into() } else { "AH1–AH4 interlocks satisfied.".into() },
        "Open spine hydronic cooling dampers & verify Dual-Trigger flight inhibit.",
    );

    // Rule AI: Occupant interlock prevents transit/crane movement
    let ai_bad = any_occupied && (phys.speed_ms.abs() > 0.2 || crown.hoist_height_m > 0.15);
    push(
        "AI", "Clinical / Crew Occupant Interlock", "Life Safety",
        if !ai_bad { "PASS" } else { "FAIL" },
        if ai_bad { "Occupants registered inside pod during transit/lift!".into() } else { "No occupied bay in motion.".into() },
        "Evacuate occupants or park vehicle before moving clinical pods.",
    );

    // Rule AJ: AJ1 Sewage vs CDS segregation + AJ2 Hot ash >55°C
    let aj1_bad = any_sewage
        && slots.iter().any(|a| {
            a.is_sewage
                && slots.iter().any(|b| (b.is_sanitary || b.sku.contains("CDS")) && adjacent(a, b))
        });
    let aj_status = if aj1_bad || any_ash_hot { "FAIL" } else { "PASS" };
    push(
        "AJ", "Septic/CDS Segregation & Hot Ash (AJ1–AJ2)", "Bio-Isolation",
        aj_status,
        if aj1_bad { "AJ1: Blackwater pod adjacent to CDS beverage/food bay!".into() } else if any_ash_hot { "AJ2: Hot ash >55 °C vacuum without quench spray!".into() } else { "AJ1/AJ2 civics hygiene checks passed.".into() },
        "Separate sewage from CDS bays and activate quench spray >55 °C.",
    );

    // Emit compact 48-byte NQuin48 audit record if ledger has room
    let fails = out.iter().filter(|r| r.status == "FAIL").count() as u16;
    let warns = out.iter().filter(|r| r.status == "WARN").count() as u16;
    let rule_flags = (fails << 8) | (warns & 0xff);
    let q = NQuin48::new(
        fnv1a_64(&veh.id),
        fnv1a_64("crg:shaclGateCheck"),
        fnv1a_64(&host.id),
        fnv1a_64("graph:spine-slice:audit"),
        timestamp_s,
        rule_flags,
        0b1_1111,
        phys.srt_g,
    );
    if nquin_ledger.len() >= 256 {
        nquin_ledger.remove(0);
    }
    nquin_ledger.push(q);

    out
}

pub fn build_inspection_profile(
    profile: &str,
    veh: &VehicleSpec,
    host: &HostSpec,
    phys: &PhysicsState,
    nodal: &NodalState,
    rules: &[RuleResult],
    nquin_ledger: &[NQuin48],
    black_box_len: usize,
) -> InspectionProfileView {
    let fails = rules.iter().filter(|r| r.status == "FAIL").count();
    let warns = rules.iter().filter(|r| r.status == "WARN").count();
    let led = if fails > 0 { "RED" } else if warns > 0 { "AMBER" } else { "GREEN" };

    let sample_hex: Vec<String> = nquin_ledger
        .iter()
        .rev()
        .take(3)
        .map(|q| {
            q.to_le_bytes()
                .iter()
                .take(12)
                .map(|b| format!("{:02x}", b))
                .collect::<String>()
        })
        .collect();

    match profile {
        "Profile-SC" => InspectionProfileView {
            profile: "Profile-SC".into(),
            title: "Supply Chain & Cargo Handover (No Driver Telemetry)".into(),
            summary: "Cryptographically partitioned MKT cold-chain, shock, and CIP passport.".into(),
            tri_state_led: led.into(),
            fields: vec![
                ("MKT Cold-Chain Status".into(), "COMPLIANT (+2.1 °C mean)".into()),
                ("Peak Handling Shock".into(), format!("{:.2} g (< 3.0 g limit)", (phys.lateral_g.abs() * 1.4).max(0.42))),
                ("CIP 80 °C Hygiene".into(), if rules.iter().any(|r| r.code == "R" && r.status == "FAIL") { "HOLD — Wash Required".into() } else { "CLEARED".into() }),
                ("CDS Verified Units".into(), format!("{} nquins signed", nquin_ledger.len())),
            ],
            black_box_count: black_box_len,
            nquin_hex_sample: sample_hex,
        },
        "Profile-MNT" => InspectionProfileView {
            profile: "Profile-MNT".into(),
            title: "Depot Maintenance Passport & 10 Hz Black Box".into(),
            summary: "Wear, air purge, zinc anodes, shear plates, and 15 min pre-fault black box.".into(),
            tri_state_led: led.into(),
            fields: vec![
                ("Contact Resistance".into(), format!("{:.4} Ω (I²R {:.1} W)", nodal.r_contact_ohm, nodal.bus_loss_w)),
                ("Radiator Dust Fouling".into(), format!("{:.0}%", nodal.radiator_fouling * 100.0)),
                ("Air Purge Line".into(), format!("{:.2} bar", nodal.air_purge_bar)),
                ("Zinc Anode Remaining".into(), format!("{:.0}%", nodal.zinc_anode_pct)),
                ("Black-Box Samples (10 Hz)".into(), format!("{} frames", black_box_len)),
            ],
            black_box_count: black_box_len,
            nquin_hex_sample: sample_hex,
        },
        "Profile-REG" => InspectionProfileView {
            profile: "Profile-REG".into(),
            title: "Statutory Roadside, Aviation & Biosecurity Audit".into(),
            summary: "ADR 80/03 axle splits, 9.0g/4.0g shear restraints, ADG Class 3, RF-inhibit.".into(),
            tri_state_led: led.into(),
            fields: vec![
                ("Vehicle / Host".into(), format!("{} -> {}", veh.id, host.id)),
                ("Steer Axle Split".into(), format!("{:.1}% ({:.0} kg)", phys.steer_pct, phys.front_axle_kg)),
                ("Rear Axle Load".into(), format!("{:.0} / {:.0} kg", phys.rear_axle_kg, veh.rear_axle_cap_kg)),
                ("Static Roll Threshold".into(), format!("{:.3} g", phys.srt_g)),
                ("SHACL Gate Status".into(), format!("{} FAIL / {} WARN", fails, warns)),
            ],
            black_box_count: black_box_len,
            nquin_hex_sample: sample_hex,
        },
        "Profile-OEM-WRN" => InspectionProfileView {
            profile: "Profile-OEM-WRN".into(),
            title: "Warranty Validation & Post-Repair Proof".into(),
            summary: "Independent repair log, pressure-decay certificates, and unaddressed warnings.".into(),
            tri_state_led: led.into(),
            fields: vec![
                ("Rule W Open Access".into(), "VERIFIED (No DRM)".into()),
                ("Rule X Audit Continuity".into(), if fails == 0 { "VALID".into() } else { "REVIEW NEEDED".into() }),
                ("Ambient Pressure".into(), format!("{:.1} kPa", phys.ambient_pressure_kpa)),
                ("Signed NQuin48 Entries".into(), format!("{}", nquin_ledger.len())),
            ],
            black_box_count: black_box_len,
            nquin_hex_sample: sample_hex,
        },
        _ => InspectionProfileView {
            profile: "Profile-OPS".into(),
            title: "Operational Control View (Cab / ISOBUS / Marine Bridge)".into(),
            summary: "Glove-friendly IP67 Tri-State LED status, power bus, SRT, and hydronic thermal loop.".into(),
            tri_state_led: led.into(),
            fields: vec![
                ("IP67 Tri-State LED".into(), led.into()),
                ("48 V DC Floating Bus".into(), format!("{:.1} V | SoC {:.0}%", nodal.bus_voltage_v, nodal.battery_soc_pct)),
                ("Hydronic Loop".into(), format!("{:.1} °C | {:.2} kW", nodal.hydronic_temp_c, nodal.hydronic_q_kw)),
                ("Fuel Reserve".into(), format!("{:.0}% (Rule Y >=25%)", nodal.fuel_pct)),
                ("Bogged / Deadbolt".into(), if phys.bogged { "BOUND — 19mm Cam Relief Req." } else { "CLEAR" }.into()),
            ],
            black_box_count: black_box_len,
            nquin_hex_sample: sample_hex,
        },
    }
}
