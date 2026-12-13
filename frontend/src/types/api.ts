export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  storage: "ready" | "unavailable";
  simulations_count?: number;
}

export type ModuleKey =
  | "dashboard"
  | "assets"
  | "monte-carlo"
  | "optimization"
  | "stress-test"
  | "benchmarks";

export type HistoryPeriod = "6mo" | "1y" | "2y" | "5y";

export interface Asset {
  id: number;
  ticker: string;
  name: string;
  asset_type: string;
  currency: string;
  sector: string | null;
  last_synced_at: string | null;
  created_at: string;
  cached_records: number;
  first_price_date: string | null;
  last_price_date: string | null;
}

export interface PopularAsset {
  ticker: string;
  name: string;
  asset_type: string;
  category: string;
}

export interface HistoricalPricePoint {
  price_date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  adj_close: number;
  volume: number;
}

export interface AssetStats {
  latest_close: number;
  period_return_pct: number;
  annualized_volatility_pct: number;
  min_close: number;
  max_close: number;
  trading_days: number;
}

export interface AssetHistoryResponse {
  asset: Asset;
  cache_hit: boolean;
  synced_rows: number;
  period: string;
  start_date: string;
  end_date: string;
  stats: AssetStats;
  prices: HistoricalPricePoint[];
}

export type SimulationModelType = "gbm" | "student_t" | "markov_regime" | "garch";
export type RebalanceFrequency = "none" | "monthly" | "quarterly";
export type BacktestModelType = "normal" | "student_t" | "ewma";

export interface MonteCarloRequest {
  name?: string;
  weights: Record<string, number>;
  period: HistoryPeriod;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  risk_free_rate: number;
  seed?: number | null;
  use_antithetic?: boolean;
  model_type?: SimulationModelType;
  student_t_df?: number | null;
  commission_bps?: number;
  rebalance_frequency?: RebalanceFrequency;
  capital_gains_tax_rate?: number;
}

export interface RiskMetrics {
  expected_return: number;
  annualized_return: number;
  volatility: number;
  var_95: number;
  cvar_95: number;
  var_99: number;
  cvar_99: number;
  var_95_amount: number;
  cvar_95_amount: number;
  sharpe_ratio: number;
  loss_probability: number;
  p5_final_value: number;
  median_final_value: number;
  p95_final_value: number;
  mcse_expected_return?: number;
  ci_95_return_low?: number;
  ci_95_return_high?: number;
}

export interface PercentilePoint {
  day: number;
  p5: number;
  p25: number;
  p50: number;
  p75: number;
  p95: number;
}

export interface HistogramBin {
  bin_start: number;
  bin_end: number;
  midpoint: number;
  count: number;
  is_var_tail: boolean;
}

export interface FrictionSummary {
  gross_median_final: number;
  net_median_final: number;
  avg_commission_cost: number;
  avg_tax_cost: number;
  total_friction_drag_pct: number;
  commission_bps: number;
  rebalance_frequency: RebalanceFrequency;
  capital_gains_tax_rate: number;
}

export interface MonteCarloResponse {
  simulation_id: number;
  name: string;
  algorithm_type: string;
  model_type: SimulationModelType;
  model_diagnostics: Record<string, unknown>;
  friction_summary?: FrictionSummary | null;
  execution_time_ms: number;
  num_workers: number;
  weights: Record<string, number>;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  period: string;
  historical_days_used: number;
  risk: RiskMetrics;
  percentile_paths: PercentilePoint[];
  sample_paths: number[][];
  histogram: HistogramBin[];
  created_at: string;
}

export interface SimulationRunSummary {
  id: number;
  name: string;
  algorithm_type: string;
  execution_time_ms: number | null;
  num_workers: number;
  status: string;
  parameters: Record<string, unknown>;
  weights: Record<string, number> | null;
  expected_return: number | null;
  volatility: number | null;
  var_95: number | null;
  cvar_95: number | null;
  sharpe_ratio: number | null;
  created_at: string;
}

export interface CompareModelsRequest {
  weights: Record<string, number>;
  period: HistoryPeriod;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  risk_free_rate: number;
  seed?: number | null;
  use_antithetic?: boolean;
  student_t_df?: number | null;
}

export interface ModelComparisonEntry {
  model_type: SimulationModelType;
  label: string;
  execution_time_ms: number;
  risk: RiskMetrics;
  model_diagnostics: Record<string, unknown>;
}

export interface CompareModelsResponse {
  weights: Record<string, number>;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  historical_days_used: number;
  models: ModelComparisonEntry[];
}

export interface BacktestRequest {
  weights: Record<string, number>;
  period: HistoryPeriod;
  model: BacktestModelType;
  estimation_window: number;
  confidence_level: number;
}

export interface BacktestPoint {
  date: string;
  actual_return: number;
  predicted_var: number;
  is_violation: boolean;
}

export interface BacktestResponse {
  weights: Record<string, number>;
  model: BacktestModelType;
  confidence_level: number;
  estimation_window: number;
  total_observations: number;
  violations_count: number;
  expected_violations: number;
  violation_rate: number;
  expected_rate: number;
  kupiec_lr_stat: number;
  kupiec_p_value: number;
  kupiec_passed: boolean;
  basel_zone: "green" | "yellow" | "red";
  points: BacktestPoint[];
}

export type OptimizationObjective = "max_sharpe" | "min_volatility" | "max_return";

export interface PortfolioPoint {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  weights: Record<string, number>;
}

export interface ConvergencePoint {
  iteration: number;
  best_sharpe: number;
}

export interface BacktrackingResponse {
  simulation_id: number;
  name: string;
  algorithm_type: string;
  tickers: string[];
  historical_days_used: number;
  execution_time_ms: number;
  nodes_visited: number;
  valid_portfolios_evaluated: number;
  pruned_branches: number;
  search_exhausted: boolean;
  best_portfolio: PortfolioPoint;
  frontier_sample: PortfolioPoint[];
  created_at: string;
}

export interface LasVegasResponse {
  simulation_id: number;
  name: string;
  algorithm_type: string;
  tickers: string[];
  historical_days_used: number;
  success: boolean;
  target_sharpe: number;
  iterations_used: number;
  execution_time_ms: number;
  best_portfolio: PortfolioPoint;
  convergence_history: ConvergencePoint[];
  frontier_sample: PortfolioPoint[];
  created_at: string;
}

export interface CompareOptimizationRequest {
  tickers: string[];
  period: HistoryPeriod;
  step_size: number;
  min_weight_per_asset: number;
  max_weight_per_asset: number;
  risk_free_rate: number;
  objective: OptimizationObjective;
  max_volatility?: number | null;
  min_return?: number | null;
  target_sharpe?: number | null;
  max_iterations: number;
  seed?: number | null;
  use_shrinkage?: boolean;
  return_shrinkage?: number;
  cov_shrinkage?: number;
}

export interface ComparisonSummary {
  faster_algorithm: string;
  speed_ratio: number;
  sharpe_gap: float_or_number;
  effective_target_sharpe: number;
}

type float_or_number = number;

export interface CompareOptimizationResponse {
  backtracking: BacktrackingResponse;
  las_vegas: LasVegasResponse;
  summary: ComparisonSummary;
}

export interface StressScenarioPreset {
  key: string;
  name: string;
  description: string;
  initial_drawdown: number;
  return_shock: number;
  volatility_multiplier: number;
  correlation_shift: number;
}

export interface StressTestRequest {
  weights: Record<string, number>;
  period: HistoryPeriod;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  risk_free_rate: number;
  seed?: number | null;
  preset_key?: string | null;
  custom_name?: string | null;
  custom_description?: string | null;
  initial_drawdown?: number;
  return_shock?: number;
  volatility_multiplier?: number;
  correlation_shift?: number;
  asset_shocks?: Record<string, number> | null;
}

export interface StressImpact {
  median_delta_amount: number;
  median_delta_pct: number;
  var_95_delta: number;
  cvar_95_delta: number;
  loss_probability_delta: number;
  stressed_volatility: number;
}

export interface StressTestResponse {
  simulation_id: number;
  scenario: StressScenarioPreset;
  weights: Record<string, number>;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  historical_days_used: number;
  baseline_risk: RiskMetrics;
  stressed_risk: RiskMetrics;
  impact: StressImpact;
  baseline_percentiles: PercentilePoint[];
  stressed_percentiles: PercentilePoint[];
  execution_time_ms: number;
  created_at: string;
}

export interface StressBatteryRequest {
  weights: Record<string, number>;
  period: HistoryPeriod;
  initial_capital: number;
  num_simulations: number;
  horizon_days: number;
  risk_free_rate: number;
  seed?: number | null;
}

export interface StressBatteryItem {
  preset_key: string;
  scenario_name: string;
  median_final_value: number;
  median_delta_pct: number;
  var_95: number;
  cvar_95: number;
  loss_probability: number;
  stressed_volatility: number;
}

export interface StressBatteryResponse {
  weights: Record<string, number>;
  initial_capital: number;
  baseline_risk: RiskMetrics;
  scenarios: StressBatteryItem[];
  most_severe_scenario: string;
  total_execution_time_ms: number;
}

export type ExecutionBackend = "threads" | "processes";

export interface SystemInfoResponse {
  cpu_count: number;
  recommended_workers: number[];
  python_version: string;
  numpy_version: string;
}

export interface BenchmarkRequest {
  tickers: string[];
  period: HistoryPeriod;
  num_simulations: number;
  horizon_days: number;
  worker_counts?: number[] | null;
  backend: ExecutionBackend;
  step_size: number;
  max_iterations: number;
  seed?: number | null;
}

export interface WorkerBenchmarkPoint {
  num_workers: number;
  execution_time_ms: number;
  speedup: number;
  ideal_speedup: number;
  efficiency_pct: number;
  throughput_per_sec: number;
}

export interface AlgorithmComparisonItem {
  algorithm: string;
  label: string;
  num_workers: number;
  execution_time_ms: number;
  operations_summary: string;
  sharpe_or_metric: number;
}

export interface BenchmarkResponse {
  simulation_id: number;
  tickers: string[];
  backend: ExecutionBackend;
  cpu_count: number;
  num_simulations: number;
  horizon_days: number;
  scaling_results: WorkerBenchmarkPoint[];
  algorithm_comparison: AlgorithmComparisonItem[];
  best_num_workers: number;
  max_speedup: number;
  created_at: string;
}
