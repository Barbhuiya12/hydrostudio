import { useEffect, useMemo, useState } from "react";
import { Download, Loader2, Play } from "lucide-react";
import { api, downloadCsvText } from "../api/client";
import { EChart } from "../components/EChart";
import { formatScore } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import { CHART_COLORS } from "../utils/chartTheme";
import type { CompareResultPayload, JobResponse } from "../types";

export function ArenaView() {
  const { basins, models, unit, activeBasin, setActiveTab } = useWorkspace();

  const [selectedBasins, setSelectedBasins] = useState<string[]>([]);
  const [selectedModels, setSelectedModels] = useState<string[]>(["GR4J", "HYMOD", "MILC"]);
  const [modelFilter, setModelFilter] = useState("");
  const [method, setMethod] = useState<"de" | "lhs">("de");
  const [maxiter, setMaxiter] = useState(20);
  const [popsize, setPopsize] = useState(6);
  const [samples, setSamples] = useState(200);
  const [calFraction, setCalFraction] = useState(0.7);
  const [seed] = useState(42);
  const [plotBasinId, setPlotBasinId] = useState<string>("");
  const [job, setJob] = useState<JobResponse<CompareResultPayload> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (basins.length > 0 && selectedBasins.length === 0) {
      setSelectedBasins(activeBasin ? [activeBasin.basin_id] : [basins[0].basin_id]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [basins]);

  useEffect(() => {
    if (!job || job.status === "completed" || job.status === "failed") return;
    const timer = window.setInterval(async () => {
      try {
        const updated = await api.getJob<CompareResultPayload>(job.job_id);
        setJob(updated);
        if (updated.status === "completed" && updated.result) {
          const firstBasin = Object.keys(updated.result.hydrographs)[0];
          if (firstBasin) setPlotBasinId(firstBasin);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      }
    }, 450);
    return () => window.clearInterval(timer);
  }, [job]);

  const filteredModels = useMemo(() => {
    const q = modelFilter.trim().toLowerCase();
    if (!q) return models;
    return models.filter(
      (m) => m.name.toLowerCase().includes(q) || m.variant.toLowerCase().includes(q)
    );
  }, [models, modelFilter]);

  const toggleBasin = (id: string) => {
    setSelectedBasins((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const toggleModel = (name: string) => {
    setSelectedModels((prev) =>
      prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]
    );
  };

  const handleRun = async () => {
    if (!selectedBasins.length || !selectedModels.length) {
      setError("Select at least one catchment and one model.");
      return;
    }
    setError(null);
    try {
      const created = await api.startCompare({
        basin_ids: selectedBasins,
        models: selectedModels,
        method,
        objective: "nse",
        calibration_fraction: calFraction,
        maxiter,
        popsize,
        samples,
        seed,
        unit,
      });
      setJob({
        job_id: created.job_id,
        type: "compare",
        status: "pending",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        meta: {},
        progress: [],
        progress_pct: 2,
        message: "Queued comparison…",
        result: null,
        error: null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleExportCsv = () => {
    if (!job?.result) return;
    const headers = [
      "basin_id",
      "model",
      "status",
      "val_nse",
      "val_kge",
      "val_rmse",
      "cal_nse",
      "cal_kge",
      "objective_loss",
      "evaluations",
      "elapsed_seconds",
      "error",
    ];
    const rows = job.result.leaderboard.map((r) =>
      headers
        .map((h) => {
          const val = r[h as keyof typeof r];
          if (val === null || val === undefined) return "";
          return `"${String(val).replace(/"/g, '""')}"`;
        })
        .join(",")
    );
    downloadCsvText("hydrostudio-model-arena.csv", [headers.join(","), ...rows].join("\n"));
  };

  const hydroOption = useMemo(() => {
    const res = job?.result;
    if (!res) return null;
    const group = res.hydrographs[plotBasinId] || Object.values(res.hydrographs)[0];
    if (!group) return null;
    const modelNames = Object.keys(group.models);
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: [...(group.qobs ? ["Observed"] : []), ...modelNames] },
      grid: { left: 60, right: 20, top: 38, bottom: 52 },
      xAxis: { type: "category", data: group.dates },
      yAxis: { type: "value", name: `Discharge (${group.unit})` },
      dataZoom: [
        { type: "inside" },
        { type: "slider", height: 18, bottom: 6 },
      ],
      series: [
        ...(group.qobs
          ? [
              {
                name: "Observed",
                type: "line",
                data: group.qobs,
                showSymbol: false,
                lineStyle: { color: CHART_COLORS.ink, width: 1.6, opacity: 0.85 },
                itemStyle: { color: CHART_COLORS.ink },
              },
            ]
          : []),
        ...modelNames.map((m) => ({
          name: m,
          type: "line",
          data: group.models[m],
          showSymbol: false,
          lineStyle: { width: 1.4 },
        })),
      ],
    };
  }, [job?.result, plotBasinId]);

  if (!basins.length) {
    return (
      <div className="academic-card p-10 text-center">
        <p className="font-serif text-sm text-stone-700">
          Load one or more catchments to run multi-model comparisons.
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

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-3 text-xs text-stone-800">
          {error}
        </div>
      )}

      {/* Selection panel */}
      <section className="academic-card space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 pb-3">
          <div>
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Multi-Basin & Multi-Model Comparison
            </h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Incompatible basin/model pairs are isolated and recorded without halting the benchmark.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRun}
            disabled={isRunning}
            className="academic-btn-primary"
          >
            {isRunning ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
            {isRunning
              ? "Running…"
              : `Run Comparison (${selectedBasins.length} × ${selectedModels.length})`}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-3">
            <div className="mb-1.5 text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
              Catchments ({selectedBasins.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {basins.map((b) => {
                const active = selectedBasins.includes(b.basin_id);
                return (
                  <button
                    key={b.basin_id}
                    type="button"
                    onClick={() => toggleBasin(b.basin_id)}
                    className={`rounded border px-2.5 py-1 text-xs transition ${
                      active
                        ? "border-stone-900 bg-stone-900 text-white"
                        : "border-stone-300 bg-white text-stone-700 hover:bg-stone-50"
                    }`}
                  >
                    {b.label} <span className="font-mono text-[10px] opacity-70">({b.timestep})</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="lg:col-span-6">
            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
              <span className="text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
                Models ({selectedModels.length} selected)
              </span>
              <div className="flex items-center gap-2 text-[11px]">
                <input
                  type="text"
                  value={modelFilter}
                  onChange={(e) => setModelFilter(e.target.value)}
                  placeholder="Filter models…"
                  className="academic-input w-36 px-2 py-0.5 text-[11px]"
                />
                <button
                  type="button"
                  onClick={() =>
                    setSelectedModels(
                      models.filter((m) => !m.name.startsWith("MARRMOT_")).map((m) => m.name)
                    )
                  }
                  className="text-stone-600 underline-offset-2 hover:text-stone-900 hover:underline"
                >
                  Core 14
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedModels([])}
                  className="text-stone-500 underline-offset-2 hover:text-stone-900 hover:underline"
                >
                  Clear
                </button>
              </div>
            </div>
            <div className="flex max-h-40 flex-wrap gap-1 overflow-y-auto rounded border border-stone-200 bg-[#fafaf8] p-2">
              {filteredModels.map((m) => {
                const active = selectedModels.includes(m.name);
                return (
                  <button
                    key={m.name}
                    type="button"
                    onClick={() => toggleModel(m.name)}
                    className={`rounded-sm border px-2 py-1 font-mono text-[11px] transition ${
                      active
                        ? "border-stone-900 bg-stone-900 text-white"
                        : "border-stone-300 bg-white text-stone-700 hover:border-stone-500"
                    }`}
                  >
                    {m.name}
                    <span className="ml-1 text-[9px] opacity-65">{m.timestep[0].toUpperCase()}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 lg:col-span-3">
            <label className="text-xs text-stone-600">
              Method
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as "de" | "lhs")}
                className="academic-input mt-1 w-full px-2 py-1 text-xs"
              >
                <option value="de">DE</option>
                <option value="lhs">LHS</option>
              </select>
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
                className="academic-input mt-1 w-full px-2 py-1 font-mono text-xs tabular-nums"
              />
            </label>
            {method === "de" ? (
              <>
                <label className="text-xs text-stone-600">
                  Max Iter
                  <input
                    type="number"
                    min={1}
                    max={200}
                    value={maxiter}
                    onChange={(e) => setMaxiter(Number(e.target.value))}
                    className="academic-input mt-1 w-full px-2 py-1 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-xs text-stone-600">
                  Pop Size
                  <input
                    type="number"
                    min={2}
                    max={25}
                    value={popsize}
                    onChange={(e) => setPopsize(Number(e.target.value))}
                    className="academic-input mt-1 w-full px-2 py-1 font-mono text-xs tabular-nums"
                  />
                </label>
              </>
            ) : (
              <label className="col-span-2 text-xs text-stone-600">
                LHS Samples
                <input
                  type="number"
                  min={10}
                  max={10000}
                  value={samples}
                  onChange={(e) => setSamples(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2 py-1 font-mono text-xs tabular-nums"
                />
              </label>
            )}
          </div>
        </div>

        {job && (
          <div className="border-t border-stone-200 pt-3">
            <div className="flex justify-between text-xs text-stone-600">
              <span>{job.message}</span>
              <span className="font-mono tabular-nums">{job.progress_pct.toFixed(0)}%</span>
            </div>
            <div className="mt-1.5 h-1.5 overflow-hidden rounded-sm bg-stone-200">
              <div
                className="h-full bg-hydro-700 transition-all duration-300"
                style={{ width: `${job.progress_pct}%` }}
              />
            </div>
          </div>
        )}
      </section>

      {/* Leaderboard */}
      {job?.result && (
        <>
          <section className="academic-card overflow-x-auto p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-serif text-sm font-semibold text-stone-900">
                Table 1. Ranked Benchmark Results (sorted by validation NSE)
              </h3>
              <button
                type="button"
                onClick={handleExportCsv}
                className="academic-btn-secondary"
              >
                <Download className="h-3 w-3" />
                Export CSV
              </button>
            </div>
            <table className="academic-table">
              <thead>
                <tr>
                  <th className="py-2 pr-3">Rank</th>
                  <th className="py-2 pr-3">Catchment</th>
                  <th className="py-2 pr-3">Model</th>
                  <th className="py-2 pr-3">Val NSE</th>
                  <th className="py-2 pr-3">Val KGE</th>
                  <th className="py-2 pr-3">Val RMSE</th>
                  <th className="py-2 pr-3">Cal NSE</th>
                  <th className="py-2 pr-3">Evals</th>
                  <th className="py-2 pr-3">Time</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                {job.result.leaderboard.map((row, idx) => (
                  <tr
                    key={`${row.basin_id}-${row.model}`}
                    className={idx === 0 && row.status === "ok" ? "bg-stone-100/80 font-semibold" : ""}
                  >
                    <td className="py-2 pr-3 text-stone-500">
                      {row.status === "ok" ? idx + 1 : "—"}
                    </td>
                    <td className="py-2 pr-3 font-sans font-medium text-stone-800">{row.basin_label}</td>
                    <td className="py-2 pr-3 text-stone-900">{row.model}</td>
                    <td className="py-2 pr-3 font-semibold">{formatScore(row.val_nse)}</td>
                    <td className="py-2 pr-3">{formatScore(row.val_kge)}</td>
                    <td className="py-2 pr-3">{formatScore(row.val_rmse)}</td>
                    <td className="py-2 pr-3">{formatScore(row.cal_nse)}</td>
                    <td className="py-2 pr-3">{row.evaluations}</td>
                    <td className="py-2 pr-3">{row.elapsed_seconds.toFixed(2)}s</td>
                    <td className="py-2 font-sans text-[11px]">
                      {row.status === "ok" ? (
                        <span className="font-medium text-[#2f5d46]">OK</span>
                      ) : (
                        <span
                          className="font-medium text-[#8b2e2e]"
                          title={row.error ?? ""}
                        >
                          {row.error?.slice(0, 40) ?? "Error"}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {hydroOption && (
            <figure className="academic-card p-5">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <figcaption className="text-xs text-stone-700">
                  <span className="font-serif text-sm font-semibold text-stone-900">Figure 1.</span>{" "}
                  Overlaid simulated hydrographs
                </figcaption>
                <select
                  value={plotBasinId}
                  onChange={(e) => setPlotBasinId(e.target.value)}
                  className="academic-input px-2.5 py-1 text-xs"
                >
                  {Object.values(job.result.hydrographs).map((g) => (
                    <option key={g.basin_id} value={g.basin_id}>
                      {g.label}
                    </option>
                  ))}
                </select>
              </div>
              <EChart option={hydroOption} height={350} />
            </figure>
          )}
        </>
      )}
    </div>
  );
}
