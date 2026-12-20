export type Unit = "mm" | "m3/s";

export type TabId =
  | "data"
  | "simulator"
  | "calibration"
  | "arena"
  | "sensitivity"
  | "water-use";

export interface HealthInfo {
  status: string;
  version: string;
  python_models: number;
  total_models: number;
  samples: number;
  loaded_basins: number;
}

export interface ModelInfo {
  name: string;
  timestep: "daily" | "monthly" | "annual";
  category: "daily" | "monthly" | "annual";
  variant: string;
  backend: "python" | "octave";
  runtime_requirement: string;
  calibrated_parameters: string[];
  defaults: Record<string, number>;
  bounds: Record<string, [number, number]>;
  temperature_required: boolean;
}

export interface SampleInfo {
  id: string;
  name: string;
  description: string;
  timestep: "daily" | "monthly" | "annual";
  area_km2: number;
  latitude: number;
  has_temperature: boolean;
  n_steps: number;
  date_start: string;
  date_end: string;
  recommended_models: string[];
  recommended_warmup: number;
}

export interface BasinSummary {
  basin_id: string;
  label: string;
  source: "sample" | "upload" | "custom";
  timestep: "daily" | "monthly" | "annual";
  area_km2: number;
  latitude: number;
  n_steps: number;
  date_start: string;
  date_end: string;
  has_qobs: boolean;
  has_temperature: boolean;
  missing_qobs_count: number;
  mean_precipitation: number;
  total_precipitation: number;
  mean_pet: number;
  mean_qobs_mm: number | null;
  mean_qobs_m3s: number | null;
  runoff_ratio: number | null;
  compatible_models: string[];
  recommended_warmup: number;
}

export interface BasinSeries {
  dates: string[];
  precipitation: (number | null)[];
  pet: (number | null)[];
  qobs: (number | null)[] | null;
  temperature: (number | null)[] | null;
  unit: Unit;
}

export interface BasinPayload {
  summary: BasinSummary;
  series: BasinSeries;
}

export interface UploadPreview {
  upload_id: string;
  filename: string;
  columns: string[];
  row_count: number;
  preview_rows: Record<string, string | number | null>[];
  suggested_mapping: Record<string, string | null>;
  suggested_timestep: "daily" | "monthly" | "annual";
}

export interface Metrics {
  nse: number | null;
  kge: number | null;
  rmse: number | null;
  log_nse: number | null;
}

export interface Diagnostics {
  dates: string[];
  qsim: (number | null)[];
  qobs: (number | null)[] | null;
  precipitation: (number | null)[];
  pet: (number | null)[];
  unit: Unit;
  warmup: number;
  metrics: Metrics | null;
  calibration_metrics: Metrics | null;
  validation_metrics: Metrics | null;
  fdc: {
    exceedance_pct: number[];
    sim: number[];
    obs: number[] | null;
  } | null;
  monthly_regime: {
    months: string[];
    qsim: (number | null)[];
    qobs: (number | null)[] | null;
    precipitation: (number | null)[];
    pet: (number | null)[];
  } | null;
  scatter: {
    obs: number[];
    sim: number[];
    min_val: number;
    max_val: number;
  } | null;
  split_dates: {
    warmup_end_date: string | null;
    calibration_end_date: string | null;
    validation_start_date: string | null;
  };
}

export interface SimulateResponse {
  basin_id: string;
  model: string;
  variant: string;
  parameters: Record<string, number>;
  defaults: Record<string, number>;
  bounds: Record<string, [number, number]>;
  diagnostics: Diagnostics;
}

export interface JobResponse<T = unknown> {
  job_id: string;
  type: "calibrate" | "compare" | "sensitivity";
  status: "pending" | "running" | "completed" | "failed";
  created_at: string;
  updated_at: string;
  meta: Record<string, unknown>;
  progress: Array<Record<string, unknown>>;
  progress_pct: number;
  message: string;
  result: T | null;
  error: string | null;
}

export interface CalibrationTrial {
  start: number;
  seed: number;
  objective_loss: number;
  calibration_metrics: Metrics;
  validation_metrics: Metrics | null;
  evaluations: number;
  elapsed_seconds: number;
  converged: boolean;
  parameters: Record<string, number>;
  is_best: boolean;
}

export interface CalibrationResultPayload {
  job_id: string;
  basin_id: string;
  model: string;
  variant: string;
  parameters: Record<string, number>;
  defaults: Record<string, number>;
  bounds: Record<string, [number, number]>;
  objective: string | Record<string, number>;
  objective_loss: number;
  calibration_metrics: Metrics;
  validation_metrics: Metrics | null;
  evaluations: number;
  elapsed_seconds: number;
  converged: boolean;
  message: string;
  history: Array<{ generation?: number; evaluation?: number; loss: number }>;
  all_history: Array<{
    generation?: number;
    evaluation?: number;
    loss: number;
    start?: number;
    seed?: number;
  }>;
  trials: CalibrationTrial[];
  diagnostics: Diagnostics;
}

export interface CompareRow {
  basin_id: string;
  basin_label: string;
  model: string;
  status: "ok" | "error";
  converged: boolean;
  objective_loss: number | null;
  cal_nse: number | null;
  cal_kge: number | null;
  cal_rmse: number | null;
  cal_log_nse: number | null;
  val_nse: number | null;
  val_kge: number | null;
  val_rmse: number | null;
  val_log_nse: number | null;
  evaluations: number;
  elapsed_seconds: number;
  parameters: Record<string, number>;
  error: string | null;
}

export interface CompareResultPayload {
  leaderboard: CompareRow[];
  errors: Array<{ basin_id: string; model: string; error: string }>;
  hydrographs: Record<
    string,
    {
      basin_id: string;
      label: string;
      unit: Unit;
      dates: string[];
      qobs: (number | null)[] | null;
      models: Record<string, (number | null)[]>;
    }
  >;
  unit: Unit;
}

export interface MorrisParameter {
  parameter: string;
  bounds: [number, number];
  mu: number;
  mu_star: number;
  sigma: number;
  effects: number[];
}

export interface SobolParameter {
  parameter: string;
  bounds: [number, number];
  first_order: number;
  first_order_ci95: [number | null, number | null];
  total_order: number;
  total_order_ci95: [number | null, number | null];
}

export interface SensitivityResultPayload {
  method: "morris" | "sobol_jansen";
  model: string;
  variant: string;
  objective: string | Record<string, number>;
  score_period: string;
  evaluations: number;
  seed: number;
  trajectories?: number;
  levels?: number;
  base_samples?: number;
  bootstrap_replicates?: number;
  interpretation: string;
  parameters: Array<MorrisParameter | SobolParameter>;
}

export interface WaterUseSectorSpec {
  name: string;
  sector_type: "domestic" | "irrigation" | "industrial" | "custom";
  source: "surface" | "groundwater" | "mixed";
  priority: number;
  consumption_fraction: number;
  groundwater_return_fraction: number;
  return_delay_days: number;
  max_withdrawal?: number | null;
  demand_m3_day?: number | null;
  population?: number | null;
  litres_per_person_day?: number;
  irrigated_area_km2?: number | null;
  crop_coefficient?: number;
  efficiency?: number;
  effective_rainfall_fraction?: number;
}

export interface WaterUsePreset {
  id: string;
  name: string;
  description: string;
  allocation: "priority" | "lp";
  environmental_flow: number;
  pumping_capacity: number | null;
  external_recharge: number;
  baseflow_fraction: number;
  groundwater_recession: number;
  groundwater_initial: number;
  groundwater_capacity: number | null;
  reservoir_capacity: number;
  reservoir_initial: number;
  reservoir_release: number | null;
  reservoir_evaporation: number;
  sectors: WaterUseSectorSpec[];
}

export interface WaterUseResultPayload {
  basin_id: string;
  model: string;
  summary: {
    units: string;
    allocation: "priority" | "lp";
    maximum_daily_balance_error: number;
    river_outflow: number;
    consumed: number;
    unmet_demand: number;
    final_storage_including_pending_returns: number;
    total_natural_runoff: number;
    total_requested: number;
    total_surface_withdrawal: number;
    total_groundwater_withdrawal: number;
    total_environmental_deficit: number;
    n_days: number;
  };
  dates: string[];
  daily: {
    natural_runoff_m3s: number[];
    river_outflow_m3s: number[];
    environmental_flow_m3s: number[];
    natural_runoff_m3d: number[];
    river_outflow_m3d: number[];
    surface_withdrawal: number[];
    groundwater_withdrawal: number[];
    consumed: number[];
    unmet: number[];
    groundwater_storage: number[];
    reservoir_storage: number[];
    pending_returns: number[];
    total_storage: number[];
    environmental_deficit: number[];
    balance_error: number[];
  };
  sectors: Array<{
    name: string;
    requested: number;
    surface_withdrawal: number;
    groundwater_withdrawal: number;
    supplied: number;
    unmet: number;
    consumed: number;
    fulfillment_pct: number;
  }>;
  sector_series: Record<
    string,
    {
      requested: number[];
      surface_withdrawal: number[];
      groundwater_withdrawal: number[];
      unmet: number[];
      consumed: number[];
    }
  >;
}

export interface SimulatorPrefill {
  basinId: string;
  model: string;
  parameters: Record<string, number>;
  sourceLabel: string;
}
