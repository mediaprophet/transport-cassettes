//! Campaign economy, Net Payout equation, green-finance loan discounts,
//! depot upgrades, and field servicing actions.
//! Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0

use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct EconomyState {
    pub balance_aud: f64,
    pub sdg_credits: u32,
    pub completed_missions: Vec<String>,
    pub upgrades: Vec<String>, // DEP-CIP-01, DEP-CHG-01, DEP-LVL-01, MOB-AMR-UND
    pub spare_sac_plates: u32,
    pub spare_seals: u32,
    pub spare_anodes: u32,
    pub loan_rate_pct: f32,
}

impl Default for EconomyState {
    fn default() -> Self {
        Self {
            balance_aud: 85000.0,
            sdg_credits: 120,
            completed_missions: vec![],
            upgrades: vec![],
            spare_sac_plates: 4,
            spare_seals: 4,
            spare_anodes: 2,
            loan_rate_pct: 7.4,
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct PayoutReceipt {
    pub mission_id: String,
    pub base_rate_aud: f64,
    pub sla_bonus_aud: f64,
    pub sdg_yield_aud: f64,
    pub fuel_cost_aud: f64,
    pub consumables_aud: f64,
    pub wear_cost_aud: f64,
    pub fines_aud: f64,
    pub net_payout_aud: f64,
    pub sdg_credits_earned: u32,
}

impl EconomyState {
    pub fn settle_mission(
        &mut self,
        mission_id: &str,
        base_rate: f64,
        sla_bonus: f64,
        sdg_yield: f64,
        fuel_cost: f64,
        consumables: f64,
        wear_cost: f64,
        fines: f64,
        sdg_credits_earned: u32,
    ) -> PayoutReceipt {
        let net = (base_rate + sla_bonus + sdg_yield) - (fuel_cost + consumables + wear_cost + fines);
        self.balance_aud += net;
        self.sdg_credits += sdg_credits_earned;
        if !self.completed_missions.contains(&mission_id.to_string()) {
            self.completed_missions.push(mission_id.to_string());
        }
        // Green-finance rate discount scales with verified SDG credits (down to 3.8%)
        self.loan_rate_pct = (7.4 - (self.sdg_credits as f32 / 1000.0) * 3.6).clamp(3.8, 7.4);

        PayoutReceipt {
            mission_id: mission_id.into(),
            base_rate_aud: base_rate,
            sla_bonus_aud: sla_bonus,
            sdg_yield_aud: sdg_yield,
            fuel_cost_aud: fuel_cost,
            consumables_aud: consumables,
            wear_cost_aud: wear_cost,
            fines_aud: fines,
            net_payout_aud: net,
            sdg_credits_earned,
        }
    }

    pub fn buy_upgrade(&mut self, id: &str, cost_aud: f64) -> bool {
        if self.upgrades.contains(&id.to_string()) || self.balance_aud < cost_aud {
            return false;
        }
        self.balance_aud -= cost_aud;
        self.upgrades.push(id.to_string());
        true
    }
}
