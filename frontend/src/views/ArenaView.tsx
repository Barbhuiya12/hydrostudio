import { useEffect, useMemo, useState } from "react";
import { Download, Loader2, Play, Trophy } from "lucide-react";
import { api, downloadCsvText } from "../api/client";
import { EChart } from "../components/EChart";
import { formatScore } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import type { CompareResultPayload, JobResponse } from "../types";

export function ArenaView() {
  const { basins, models, unit, activeBasin, setActiveTab } = useWorkspace();

  const [selectedBasins, setSelectedBasins] = useState<string[]>([]);
  const [selectedModels, setSelectedModels] = useState<string[]>(["GR4J", "HYMOD", "MILC"]);
  const [method, setMethod] = useState<"de" | "lhs">("de");
  const [maxiter, setMaxiter] = useState(20);
  const [popsize, setPopsize] = useState(6);
  const [samples, setSamples] = useState(200);
  const [calFraction, setCalFraction] = useState(0.7);
  const [seed, setSeed] = useState(42);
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
        message: "Queued comparison...",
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
                lineStyle: { color: "#0f172a", width: 1.8, opacity: 0.7 },
              },
            ]
          : []),
        ...modelNames.map((m) => ({
          name: m,
          type: "line",
          data: group.models[m],
          showSymbol: false,
          lineStyle: { width: 1.6 },
        })),
      ],
    };
  }, [job?.result, plotBasinId]);

  if (!basins.length) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <p className="text-sm font-medium text-slate-700">
          Load one or more catchments to compare models in the Arena.
        </p>
        <button
          type="button"
          onClick={() => setActiveTab("data")}
          className="mt-3 rounded-xl bg-hydro-700 px-4 py-2 text-xs font-semibold text-white hover:bg-hydro-800"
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
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Selection panel */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Multi-Basin & Multi-Model Arena
            </h2>
            <p className="text-xs text-slate-500">
              Incompatible basin/model pairs are safely isolated and reported without stopping the benchmark.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRun}
            disabled={isRunning}
            className="inline-flex items-center gap-2 rounded-xl bg-hydro-700 px-5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-hydro-800 disabled:opacity-60"
          >
            {isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {isRunning ? "Running Arena..." : `Compare (${selectedBasins.length} × ${selectedModels.length})`}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div>
            <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Catchments
            </div>
            <div className="flex flex-wrap gap-1.5">
              {basins.map((b) => {
                const active = selectedBasins.includes(b.basin_id);
                return (
                  <button
                    key={b.basin_id}
                    type="button"
                    onClick={() => toggleBasin(b.basin_id)}
                    className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                      active
                        ? "border-hydro-600 bg-hydro-50 text-hydro-800"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {b.label} <span className="opacity-60">({b.timestep})</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Models
            </div>
            <div className="flex flex-wrap gap-1.5">
              {models.map((m) => {
                const active = selectedModels.includes(m.name);
                return (
                  <button
                    key={m.name}
                    type="button"
                    onClick={() => toggleModel(m.name)}
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                      active
                        ? "border-hydro-600 bg-hydro-700 text-white"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {m.name}
                    <span className="ml-1 text-[10px] opacity-75">{m.timestep[0].toUpperCase()}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <label className="text-xs font-medium text-slate-600">
              Method
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as "de" | "lhs")}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
              >
                <option value="de">DE</option>
                <option value="lhs">LHS</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              Cal Fraction
              <input
                type="number"
                min={0.3}
                max={0.9}
                step={0.05}
                value={calFraction}
                onChange={(e) => setCalFraction(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-xs"
              />
            </label>
            {method === "de" ? (
              <>
                <label className="text-xs font-medium text-slate-600">
                  Max Iter
                  <input
                    type="number"
                    min={1}
                    max={200}
                    value={maxiter}
                    onChange={(e) => setMaxiter(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-xs"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Pop Size
                  <input
                    type="number"
                    min={2}
                    max={25}
                    value={popsize}
                    onChange={(e) => setPopsize(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-xs"
                  />
                </label>
              </>
            ) : (
              <label className="text-xs font-medium text-slate-600">
                LHS Samples
                <input
                  type="number"
                  min={10}
                  max={10000}
                  value={samples}
                  onChange={(e) => setSamples(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-xs"
                />
              </label>
            )}
          </div>
        </div>

        {job && (
          <div className="border-t border-slate-100 pt-3">
            <div className="flex justify-between text-xs text-slate-600">
              <span>{job.message}</span>
              <span className="font-semibold tabular-nums">{job.progress_pct.toFixed(0)}%</span>
            </div>
            <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full bg-hydro-600 transition-all duration-300"
                style={{ width: `${job.progress_pct}%` }}
              />
            </div>
          </div>
        )}
      </section>

      {/* Leaderboard */}
      {job?.result && (
        <>
          <section className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="inline-flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Trophy className="h-4 w-4 text-amber-500" />
                Ranked Leaderboard (by Validation NSE)
              </h3>
              <button
                type="button"
                onClick={handleExportCsv}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Download className="h-3.5 w-3.5" />
                Export CSV
              </button>
            </div>
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead>
                <tr className="text-left text-slate-500">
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
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {job.result.leaderboard.map((row, idx) => (
                  <tr
                    key={`${row.basin_id}-${row.model}`}
                    className={idx === 0 && row.status === "ok" ? "bg-emerald-50/60" : ""}
                  >
                    <td className="py-2 pr-3 font-semibold text-slate-500">
                      {row.status === "ok" ? `#${idx + 1}` : "—"}
                    </td>
                    <td className="py-2 pr-3 font-medium text-slate-800">{row.basin_label}</td>
                    <td className="py-2 pr-3 font-mono font-semibold text-hydro-800">{row.model}</td>
                    <td className="py-2 pr-3 font-semibold">{formatScore(row.val_nse)}</td>
                    <td className="py-2 pr-3">{formatScore(row.val_kge)}</td>
                    <td className="py-2 pr-3">{formatScore(row.val_rmse)}</td>
                    <td className="py-2 pr-3">{formatScore(row.cal_nse)}</td>
                    <td className="py-2 pr-3">{row.evaluations}</td>
                    <td className="py-2 pr-3">{row.elapsed_seconds.toFixed(2)}s</td>
                    <td className="py-2">
                      {row.status === "ok" ? (
                        <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                          OK
                        </span>
                      ) : (
                        <span
                          className="rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-semibold text-rose-700"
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
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-900">Overlaid Hydrographs</h3>
                <select
                  value={plotBasinId}
                  onChange={(e) => setPlotBasinId(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium"
                >
                  {Object.values(job.result.hydrographs).map((g) => (
                    <option key={g.basin_id} value={g.basin_id}>
                      {g.label}
                    </option>
                  ))}
                </select>
              </div>
              <EChart option={hydroOption} height={350} />
            </section>
          )}
        </>
      )}
    </div>
  );
}
