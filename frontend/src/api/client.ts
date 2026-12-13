import type {
  Asset,
  AssetHistoryResponse,
  BacktestRequest,
  BacktestResponse,
  BenchmarkRequest,
  BenchmarkResponse,
  CompareModelsRequest,
  CompareModelsResponse,
  CompareOptimizationRequest,
  CompareOptimizationResponse,
  HealthResponse,
  HistoryPeriod,
  MonteCarloRequest,
  MonteCarloResponse,
  PopularAsset,
  SimulationRunSummary,
  StressBatteryRequest,
  StressBatteryResponse,
  StressScenarioPreset,
  StressTestRequest,
  StressTestResponse,
  SystemInfoResponse,
} from "../types/api";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}: ${response.statusText}`;
    try {
      const errBody = (await response.json()) as { detail?: unknown };
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail) && errBody.detail.length > 0) {
        const first = errBody.detail[0] as { msg?: string };
        if (first?.msg) detail = first.msg;
      }
    } catch {
      // Fallback al mensaje HTTP estándar
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>("/health"),

  listAssets: () => request<Asset[]>("/assets"),

  getPopularAssets: () => request<PopularAsset[]>("/assets/popular"),

  addAsset: (ticker: string, period: HistoryPeriod = "1y") =>
    request<Asset>("/assets", {
      method: "POST",
      body: JSON.stringify({ ticker, period }),
    }),

  getAssetPrices: (
    ticker: string,
    period: HistoryPeriod = "1y",
    forceRefresh = false
  ) =>
    request<AssetHistoryResponse>(
      `/assets/${encodeURIComponent(ticker)}/prices?period=${period}&force_refresh=${forceRefresh}`
    ),

  deleteAsset: (ticker: string) =>
    request<void>(`/assets/${encodeURIComponent(ticker)}`, {
      method: "DELETE",
    }),

  runMonteCarlo: (payload: MonteCarloRequest) =>
    request<MonteCarloResponse>("/simulations/monte-carlo", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  compareSimulationModels: (payload: CompareModelsRequest) =>
    request<CompareModelsResponse>("/simulations/compare-models", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  runVarBacktest: (payload: BacktestRequest) =>
    request<BacktestResponse>("/simulations/backtest-var", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listSimulations: (algorithmType?: string) =>
    request<SimulationRunSummary[]>(
      algorithmType
        ? `/simulations?algorithm_type=${encodeURIComponent(algorithmType)}`
        : "/simulations"
    ),

  getSimulation: (id: number) =>
    request<MonteCarloResponse>(`/simulations/${id}`),

  deleteSimulation: (id: number) =>
    request<void>(`/simulations/${id}`, {
      method: "DELETE",
    }),

  compareOptimization: (payload: CompareOptimizationRequest) =>
    request<CompareOptimizationResponse>("/optimization/compare", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getStressPresets: () => request<StressScenarioPreset[]>("/stress-test/presets"),

  runStressTest: (payload: StressTestRequest) =>
    request<StressTestResponse>("/stress-test/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  runStressBattery: (payload: StressBatteryRequest) =>
    request<StressBatteryResponse>("/stress-test/run-all-presets", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getSystemInfo: () => request<SystemInfoResponse>("/benchmarks/system-info"),

  runBenchmark: (payload: BenchmarkRequest) =>
    request<BenchmarkResponse>("/benchmarks/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
