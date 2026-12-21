import { useEffect, useMemo, useState } from "react";
import { Loader2, Play } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { useWorkspace } from "../context/WorkspaceContext";
import { CHART_COLORS } from "../utils/chartTheme";
import type {
  JobResponse,
  MorrisParameter,
  SensitivityResultPayload,
  SobolParameter,
} from "../types";

export function SensitivityView() {
  const { activeBasin, models, setActiveTab } = useWorkspace();

  const compatibleModels = useMemo(() => {
    if (!activeBasin) return models;
    return models.filter(
      (m) =>
        m.timestep === activeBasin.timestep &&
        (!m.temperature_required || activeBasin.has_temperature)
    );
  }, [models, activeBasin]);

  const [selectedModel, setSelectedModel] = useState("GR4J");
  const [method, setMethod] = useState<"morris" | "sobol">("morris");
  const [objective, setObjective] = useState<"nse" | "kge" | "rmse" | "log_nse">("nse");
  const [warmup, setWarmup] = useState(365);
  const [calFraction, setCalFraction] = useState(0.7);
  const [trajectories, setTrajectories] = useState(12);
  const [levels, setLevels] = useState(4);
  const [samples, setSamples] = useState(128);
  const [bootstrap, setBootstrap] = useState(100);
  const [seed] = useState(42);
  const [job, setJob] = useState<JobResponse<SensitivityResultPayload> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeBasin) return;
    setWarmup(activeBasin.recommended_warmup);
    const names = compatibleModels.map((m) => m.name);
    if (names.length > 0 && !names.includes(selectedModel)) {
      setSelectedModel(names[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeBasin?.basin_id]);

  useEffect(() => {
    if (!job || job.status === "completed" || job.status === "failed") return;
    const timer = window.setInterval(async () => {
      try {
        const updated = await api.getJob<SensitivityResultPayload>(job.job_id);
        setJob(updated);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      }
    }, 400);
    return () => window.clearInterval(timer);
  }, [job]);

  const handleRun = async () => {
    if (!activeBasin) return;
    setError(null);
    try {
      const created = await api.startSensitivity({
        basin_id: activeBasin.basin_id,
        model: selectedModel,
        method,
        objective,
        warmup,
        calibration_fraction: calFraction,
        trajectories,
        levels,
        samples,
        bootstrap,
        seed,
      });
      setJob({
        job_id: created.job_id,
        type: "sensitivity",
        status: "pending",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        meta: {},
        progress: [],
        progress_pct: 10,
        message: "Queued sensitivity analysis…",
        result: null,
        error: null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const morrisScatterOption = useMemo(() => {
    const res = job?.result;
    if (!res || res.method !== "morris") return null;
    const rows = res.parameters as MorrisParameter[];
    return {
      animation: false,
      tooltip: {
        trigger: "item",
        formatter: (p: { data: [number, number, string] }) =>
          `<b>${p.data[2]}</b><br/>μ* = ${p.data[0].toFixed(4)}<br/>σ = ${p.data[1].toFixed(4)}`,
      },
      grid: { left: 65, right: 30, top: 30, bottom: 48 },
      xAxis: { type: "value", name: "μ* (overall influence)", nameLocation: "middle", nameGap: 28 },
      yAxis: { type: "value", name: "σ (interaction / nonlinearity)" },
      series: [
        {
          type: "scatter",
          symbolSize: 13,
          itemStyle: { color: CHART_COLORS.simulated, opacity: 0.9 },
          label: {
            show: true,
            position: "top",
            formatter: (p: { data: [number, number, string] }) => p.data[2],
            fontWeight: 500,
            fontSize: 11,
            color: CHART_COLORS.ink,
          },
          data: rows.map((r) => [r.mu_star, r.sigma, r.parameter]),
        },
      ],
    };
  }, [job?.result]);

  const morrisBarOption = useMemo(() => {
    const res = job?.result;
    if (!res || res.method !== "morris") return null;
    const rows = [...(res.parameters as MorrisParameter[])].reverse();
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["μ*", "σ"] },
      grid: { left: 70, right: 24, top: 34, bottom: 32 },
      xAxis: { type: "value" },
      yAxis: { type: "category", data: rows.map((r) => r.parameter) },
      series: [
        { name: "μ*", type: "bar", data: rows.map((r) => r.mu_star), itemStyle: { color: CHART_COLORS.simulated } },
        { name: "σ", type: "bar", data: rows.map((r) => r.sigma), itemStyle: { color: CHART_COLORS.pet } },
      ],
    };
  }, [job?.result]);

  const sobolOption = useMemo(() => {
    const res = job?.result;
    if (!res || res.method !== "sobol_jansen") return null;
    const rows = res.parameters as SobolParameter[];
    const names = rows.map((r) => r.parameter);
    const s1 = rows.map((r) => r.first_order);
    const st = rows.map((r) => r.total_order);
    const s1Err = rows.map((r, i) => [i, r.first_order_ci95[0] ?? r.first_order, r.first_order_ci95[1] ?? r.first_order]);
    const stErr = rows.map((r, i) => [i, r.total_order_ci95[0] ?? r.total_order, r.total_order_ci95[1] ?? r.total_order]);

    const renderWhisker = (offset: number, color: string) =>
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      (_params: any, apiChart: any) => {
        const x = apiChart.coord([apiChart.value(0), 0])[0] + offset;
        const low = apiChart.coord([0, apiChart.value(1)])[1];
        const high = apiChart.coord([0, apiChart.value(2)])[1];
        return {
          type: "group",
          children: [
            { type: "line", shape: { x1: x, y1: low, x2: x, y2: high }, style: { stroke: color, lineWidth: 1.4 } },
            { type: "line", shape: { x1: x - 4, y1: low, x2: x + 4, y2: low }, style: { stroke: color, lineWidth: 1.4 } },
            { type: "line", shape: { x1: x - 4, y1: high, x2: x + 4, y2: high }, style: { stroke: color, lineWidth: 1.4 } },
          ],
        };
      };

    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["S1 (First-order)", "ST (Total-order)"] },
      grid: { left: 60, right: 24, top: 40, bottom: 40 },
      xAxis: { type: "category", data: names },
      yAxis: { type: "value", name: "Sensitivity Index" },
      series: [
        { name: "S1 (First-order)", type: "bar", barMaxWidth: 26, data: s1, itemStyle: { color: CHART_COLORS.simulatedLight } },
        { name: "ST (Total-order)", type: "bar", barMaxWidth: 26, data: st, itemStyle: { color: CHART_COLORS.simulated } },
        {
          name: "S1 CI95",
          type: "custom",
          renderItem: renderWhisker(-13, CHART_COLORS.ink),
          data: s1Err,
          z: 5,
          tooltip: { show: false },
        },
        {
          name: "ST CI95",
          type: "custom",
          renderItem: renderWhisker(13, CHART_COLORS.ink),
          data: stErr,
          z: 5,
          tooltip: { show: false },
        },
      ],
    };
  }, [job?.result]);

  if (!activeBasin) {
    return (
      <div className="academic-card p-10 text-center">
        <p className="font-serif text-sm text-stone-700">
          Load a catchment to run global sensitivity analysis.
        </p>
        <button
          type="button"
          onClick={() => setActiveTab("data")}
          className="academic-btn-primary mt-4"
        >
          Go to Data & Catchments
        </button>
      </div>
    );
  }

  const isRunning = job?.status === "pending" || job?.status === "running";
  const res = job?.result;

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-3 text-xs text-stone-800">
          {error}
        </div>
      )}

      <section className="academic-card space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 pb-3">
          <div>
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Global Sensitivity Analysis
            </h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Evaluated solely on the post-warmup chronological training window; validation data are excluded.
            </p>
          </div>
          <div className="inline-flex rounded border border-stone-300 bg-white p-0.5">
            {(["morris", "sobol"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMethod(m)}
                className={`rounded-sm px-3.5 py-1 text-xs font-medium transition ${
                  method === m ? "bg-stone-900 text-white" : "text-stone-600 hover:text-stone-900"
                }`}
              >
                {m === "morris" ? "Morris Screening" : "Sobol Variance"}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
          <label className="text-xs text-stone-600">
            Model
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs"
            >
              {compatibleModels.map((m) => (
                <option key={m.name} value={m.name}>
                  {m.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs text-stone-600">
            Objective
            <select
              value={objective}
              onChange={(e) => setObjective(e.target.value as "nse" | "kge" | "rmse" | "log_nse")}
              className="academic-input mt-1 w-full px-2 py-1.5 text-xs"
            >
              <option value="nse">NSE</option>
              <option value="kge">KGE</option>
              <option value="rmse">RMSE</option>
              <option value="log_nse">log-NSE</option>
            </select>
          </label>
          <label className="text-xs text-stone-600">
            Warmup
            <input
              type="number"
              min={0}
              value={warmup}
              onChange={(e) => setWarmup(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Cal Fraction
            <input
              type="number"
              min={0.3}
              max={0.9}
              step={0.05}
              value={calFraction}
              onChange={(e) => setCalFraction(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>

          {method === "morris" ? (
            <>
              <label className="text-xs text-stone-600">
                Trajectories
                <input
                  type="number"
                  min={2}
                  max={100}
                  value={trajectories}
                  onChange={(e) => setTrajectories(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
                />
              </label>
              <label className="text-xs text-stone-600">
                Levels (even)
                <select
                  value={levels}
                  onChange={(e) => setLevels(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs"
                >
                  {[4, 6, 8, 10, 12].map((l) => (
                    <option key={l} value={l}>
                      {l}
                    </option>
                  ))}
                </select>
              </label>
            </>
          ) : (
            <>
              <label className="text-xs text-stone-600">
                Base Samples (2ⁿ)
                <select
                  value={samples}
                  onChange={(e) => setSamples(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs"
                >
                  {[32, 64, 128, 256, 512, 1024].map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
              <label className="text-xs text-stone-600">
                Bootstrap CIs
                <input
                  type="number"
                  min={0}
                  max={1000}
                  value={bootstrap}
                  onChange={(e) => setBootstrap(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
                />
              </label>
            </>
          )}

          <div className="flex items-end">
            <button
              type="button"
              onClick={handleRun}
              disabled={isRunning || !activeBasin.has_qobs}
              className="academic-btn-primary w-full"
            >
              {isRunning ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              Run {method === "morris" ? "Morris" : "Sobol"}
            </button>
          </div>
        </div>

        {job?.error && (
          <div className="rounded border-l-2 border-[#8b2e2e] bg-stone-50 px-3 py-2 text-xs text-stone-800">
            {job.error}
          </div>
        )}
      </section>

      {res && res.method === "morris" && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <figure className="academic-card p-4">
              <figcaption className="mb-2 text-xs text-stone-700">
                <span className="font-serif text-sm font-semibold text-stone-900">Figure 1.</span>{" "}
                Morris elementary effects (μ* vs σ)
              </figcaption>
              {morrisScatterOption && <EChart option={morrisScatterOption} height={320} />}
            </figure>
            <figure className="academic-card p-4">
              <figcaption className="mb-2 text-xs text-stone-700">
                <span className="font-serif text-sm font-semibold text-stone-900">Figure 2.</span>{" "}
                Parameter influence ranking
              </figcaption>
              {morrisBarOption && <EChart option={morrisBarOption} height={320} />}
            </figure>
          </div>

          <div className="academic-card overflow-x-auto p-4">
            <div className="mb-3 flex flex-wrap justify-between gap-2 text-xs text-stone-500">
              <span className="font-serif text-sm font-semibold text-stone-900">
                Table 1. Morris Screening Summary ({res.evaluations} evaluations)
              </span>
              <span className="font-mono text-[11px]">{res.score_period}</span>
            </div>
            <table className="academic-table">
              <thead>
                <tr>
                  <th className="py-2 pr-3">Parameter</th>
                  <th className="py-2 pr-3">Bounds</th>
                  <th className="py-2 pr-3">μ*</th>
                  <th className="py-2 pr-3">σ</th>
                  <th className="py-2">μ (signed)</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                {(res.parameters as MorrisParameter[]).map((p) => (
                  <tr key={p.parameter}>
                    <td className="py-2 pr-3 font-semibold text-stone-900">{p.parameter}</td>
                    <td className="py-2 pr-3 text-stone-500">[{p.bounds[0]}, {p.bounds[1]}]</td>
                    <td className="py-2 pr-3 font-semibold">{p.mu_star.toFixed(4)}</td>
                    <td className="py-2 pr-3">{p.sigma.toFixed(4)}</td>
                    <td className="py-2">{p.mu.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {res && res.method === "sobol_jansen" && (
        <div className="space-y-4">
          <figure className="academic-card p-4">
            <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
              <figcaption className="text-xs text-stone-700">
                <span className="font-serif text-sm font-semibold text-stone-900">Figure 1.</span>{" "}
                Sobol sensitivity indices (S₁ and Sₜ with 95% bootstrap confidence intervals)
              </figcaption>
              <span className="font-mono text-[11px] text-stone-500 tabular-nums">
                {res.evaluations} evaluations · {res.bootstrap_replicates} bootstrap replicates
              </span>
            </div>
            {sobolOption && <EChart option={sobolOption} height={340} />}
          </figure>

          <div className="academic-card overflow-x-auto p-4">
            <h3 className="mb-3 font-serif text-sm font-semibold text-stone-900">
              Table 1. Sobol–Jansen Sensitivity Estimates
            </h3>
            <table className="academic-table">
              <thead>
                <tr>
                  <th className="py-2 pr-3">Parameter</th>
                  <th className="py-2 pr-3">Bounds</th>
                  <th className="py-2 pr-3">S₁</th>
                  <th className="py-2 pr-3">S₁ 95% CI</th>
                  <th className="py-2 pr-3">Sₜ</th>
                  <th className="py-2">Sₜ 95% CI</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                {(res.parameters as SobolParameter[]).map((p) => (
                  <tr key={p.parameter}>
                    <td className="py-2 pr-3 font-semibold text-stone-900">{p.parameter}</td>
                    <td className="py-2 pr-3 text-stone-500">[{p.bounds[0]}, {p.bounds[1]}]</td>
                    <td className="py-2 pr-3 font-semibold">{p.first_order.toFixed(4)}</td>
                    <td className="py-2 pr-3 text-stone-500">
                      [{p.first_order_ci95[0]?.toFixed(3) ?? "—"}, {p.first_order_ci95[1]?.toFixed(3) ?? "—"}]
                    </td>
                    <td className="py-2 pr-3 font-semibold">{p.total_order.toFixed(4)}</td>
                    <td className="py-2 text-stone-500">
                      [{p.total_order_ci95[0]?.toFixed(3) ?? "—"}, {p.total_order_ci95[1]?.toFixed(3) ?? "—"}]
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-[11px] italic text-stone-500">{res.interpretation}</p>
          </div>
        </div>
      )}
    </div>
  );
}
