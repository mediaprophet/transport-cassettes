/* tslint:disable */
/* eslint-disable */

export class SpineSliceSim {
    free(): void;
    [Symbol.dispose](): void;
    buy_upgrade(upgrade_id: string, cost_aud: number): boolean;
    certify_workbench_json(design_json: string): string;
    export_nquin_ledger_bytes(): Uint8Array;
    get_black_box_json(): string;
    get_economy_json(): string;
    get_hosts_json(): string;
    get_inspection_profile_json(profile: string): string;
    get_rules_json(): string;
    get_telemetry_json(): string;
    get_vehicles_json(): string;
    constructor();
    perform_service_action(action: string): string;
    run_cycler_json(): string;
    set_assist_mode(mode: string): void;
    set_biome(biome_id: string): void;
    set_crown_json(json: string): void;
    set_driving_helpers(diff_lock: boolean, tyre_kpa: number): void;
    set_host(host_id: string): void;
    set_pose(x: number, z: number, heading_rad: number, speed_ms: number): void;
    set_slots_json(json: string): void;
    set_vehicle(vehicle_id: string): void;
    set_weather(weather: string): void;
    settle_mission_json(mission_id: string, base_rate: number, sla_bonus: number, sdg_yield: number, fuel_cost: number, consumables: number, wear_cost: number, fines: number, sdg_credits: number): string;
    step(throttle: number, steer: number, brake: number, dt: number): string;
}

export type InitInput = RequestInfo | URL | Response | BufferSource | WebAssembly.Module;

export interface InitOutput {
    readonly memory: WebAssembly.Memory;
    readonly __wbg_spineslicesim_free: (a: number, b: number) => void;
    readonly spineslicesim_buy_upgrade: (a: number, b: number, c: number, d: number) => number;
    readonly spineslicesim_certify_workbench_json: (a: number, b: number, c: number, d: number) => void;
    readonly spineslicesim_export_nquin_ledger_bytes: (a: number, b: number) => void;
    readonly spineslicesim_get_black_box_json: (a: number, b: number) => void;
    readonly spineslicesim_get_economy_json: (a: number, b: number) => void;
    readonly spineslicesim_get_hosts_json: (a: number, b: number) => void;
    readonly spineslicesim_get_inspection_profile_json: (a: number, b: number, c: number, d: number) => void;
    readonly spineslicesim_get_rules_json: (a: number, b: number) => void;
    readonly spineslicesim_get_telemetry_json: (a: number, b: number) => void;
    readonly spineslicesim_get_vehicles_json: (a: number, b: number) => void;
    readonly spineslicesim_new: () => number;
    readonly spineslicesim_perform_service_action: (a: number, b: number, c: number, d: number) => void;
    readonly spineslicesim_run_cycler_json: (a: number, b: number) => void;
    readonly spineslicesim_set_assist_mode: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_biome: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_crown_json: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_driving_helpers: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_host: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_pose: (a: number, b: number, c: number, d: number, e: number) => void;
    readonly spineslicesim_set_slots_json: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_vehicle: (a: number, b: number, c: number) => void;
    readonly spineslicesim_set_weather: (a: number, b: number, c: number) => void;
    readonly spineslicesim_settle_mission_json: (a: number, b: number, c: number, d: number, e: number, f: number, g: number, h: number, i: number, j: number, k: number, l: number) => void;
    readonly spineslicesim_step: (a: number, b: number, c: number, d: number, e: number, f: number) => void;
    readonly __wbindgen_externrefs: WebAssembly.Table;
    readonly __wbindgen_export: (a: number, b: number) => number;
    readonly __wbindgen_export2: (a: number, b: number, c: number, d: number) => number;
    readonly __wbindgen_export3: (a: number, b: number, c: number) => void;
    readonly __wbindgen_add_to_stack_pointer: (a: number) => number;
    readonly __wbindgen_start: () => void;
}

export type SyncInitInput = BufferSource | WebAssembly.Module;

/**
 * Instantiates the given `module`, which can either be bytes or
 * a precompiled `WebAssembly.Module`.
 *
 * @param {{ module: SyncInitInput }} module - Passing `SyncInitInput` directly is deprecated.
 *
 * @returns {InitOutput}
 */
export function initSync(module: { module: SyncInitInput } | SyncInitInput): InitOutput;

/**
 * If `module_or_path` is {RequestInfo} or {URL}, makes a request and
 * for everything else, calls `WebAssembly.instantiate` directly.
 *
 * @param {{ module_or_path: InitInput | Promise<InitInput> }} module_or_path - Passing `InitInput` directly is deprecated.
 *
 * @returns {Promise<InitOutput>}
 */
export default function __wbg_init (module_or_path?: { module_or_path: InitInput | Promise<InitInput> } | InitInput | Promise<InitInput>): Promise<InitOutput>;
