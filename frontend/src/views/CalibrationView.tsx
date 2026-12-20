import { useEffect, useMemo, useState } from "react";
import { Archive, Loader2, Lock, Play, Send, Unlock } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { formatScore, MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import type { CalibrationResultPayload, JobResponse } from "../types";

const OBJECTIVES = ["nse", "kge", "rmse", "log_nse"] as const;

export function CalibrationView() {
  const { activeBasin, models, unit, sendToSimulator, setActiveTab } = useWorkspace();

  const compatibleModels = useMemo(() => {
    if (!activeBasin) return models;
    return models.filter(
      (m) =>
        m.timestep === activeBasin.timestep &&
        (!m.temperature_required || activeBasin.has_temperature)
    );
  }, [models, activeBasin]);

  const [selectedModel, setSelectedModel] = useState("GR4J");
  const [method, setMethod] = useState<"de" | "lhs">("de");
  const [multiObjective, setMultiObjective] = useState(false);
  const [singleObjective, setSingleObjective] = useState<(typeof OBJECTIVES)[number]>("nse");
  const [objWeights, setObjWeights] = useState<Record<string, { enabled: boolean; weight: number }>>({
    nse: { enabled: true, weight: 0.6 },
    kge: { enabled: true, weight: 0.4 },
    rmse: { enabled: false, weight: 0.2 },
    log_nse: { enabled: false, weight: 0.3 },
  });
  const [warmup, setWarmup] = useState(365);
  const [calFraction, setCalFraction] = useState(0.7);
  const [maxiter, setMaxiter] = useState(35);
  const [popsize, setPopsize] = useState(8);
  const [samples, setSamples] = useState(400);
  const [starts, setStarts] = useState(1);
  const [seed, setSeed] = useState(42);
  const [polish, setPolish] = useState(false);

  // Per-parameter bounds & locking
  const [locked, setLocked] = useState<Record<string, boolean>>({});
  const [fixedValues, setFixedValues] = useState<Record<string, number>>({});
  const [customBounds, setCustomBounds] = useState<Record<string, [number, number]>>({});

  // Job state
  const [job, setJob] = useState<JobResponse<CalibrationResultPayload> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const modelMeta = useMemo(
    () => models.find((m) => m.name === selectedModel) || null,
    [models, selectedModel]
  );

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
    if (!modelMeta) return;
    setLocked({});
    setFixedValues({ ...modelMeta.defaults });
    const nextBounds: Record<string, [number, number]> = {};
    for (const key of modelMeta.calibrated_parameters) {
      nextBounds[key] = [modelMeta.bounds[key][0], modelMeta.bounds[key][1]];
    }
    setCustomBounds(nextBounds);
  }, [modelMeta]);

  // Poll job while running
  useEffect(() => {
    if (!job || job.status === "completed" || job.status === "failed") return;
    const timer = window.setInterval(async () => {
      try {
        const updated = await api.getJob<CalibrationResultPayload>(job.job_id);
        setJob(updated);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      }
    }, 350);
    return () => window.clearInterval(timer);
  }, [job]);

  const handleRun = async () => {
    if (!activeBasin || !modelMeta) return;
    setError(null);
    let objective: string | Record<string, number> = singleObjective;
    if (multiObjective) {
      const weights: Record<string, number> = {};
      for (const key of OBJECTIVES) {
        if (objWeights[key].enabled && objWeights[key].weight > 0) {
          weights[key] = objWeights[key].weight;
        }
      }
      if (Object.keys(weights).length === 0) {
        setError("Enable at least one metric with a positive weight.");
        return;
      }
      objective = weights;
    }

    const fixed: Record<string, number> = {};
    const bounds: Record<string, [number, number]> = {};
    for (const key of modelMeta.calibrated_parameters) {
      if (locked[key]) {
        fixed[key] = fixedValues[key] ?? modelMeta.defaults[key];
      } else {
        bounds[key] = customBounds[key] ?? modelMeta.bounds[key];
      }
    }

    try {
      const created = await api.startCalibration({
        basin_id: activeBasin.basin_id,
        model: selectedModel,
        method,
        objective,
        warmup,
        calibration_fraction: calFraction,
        maxiter,
        popsize,
        samples,
        seed,
        polish,
        starts,
        bounds,
        fixed,
        unit,
      });
      setJob({
        job_id: created.job_id,
        type: "calibrate",
        status: "pending",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        meta: {},
        progress: [],
        progress_pct: 2,
        message: "Starting calibration...",
        result: null,
        error: null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const convergenceOption = useMemo(() => {
    const events = job?.result?.all_history ?? job?.progress ?? [];
    if (!events.length) return null;
    const byStart: Record<string, Array<[number, number]>> = {};
    events.forEach((ev, idx) => {
      const key = `Start ${ev.start ?? 1}`;
      if (!byStart[key]) byStart[key] = [];
      const x = Number(ev.generation ?? ev.evaluation ?? idx + 1);
      const y = Number(ev.loss);
      if (Number.isFinite(y)) byStart[key].push([x, y]);
    });
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0 },
      grid: { left: 60, right: 20, top: 34, bottom: 38 },
      xAxis: {
        type: "value",
        name: method === "de" ? "Generation" : "Evaluation",
        nameLocation: "middle",
        nameGap: 24,
      },
      yAxis: { type: "value", name: "Objective Loss", scale: true },
      series: Object.entries(byStart).map(([name, data]) => ({
        name,
        type: "line",
        data,
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 2 },
      })),
    };
  }, [job, method]);

  const hydrographOption = useMemo(() => {
    const res = job?.result;
    if (!res) return null;
    const d = res.diagnostics;
    const areas: unknown[] = [];
    if (d.split_dates.warmup_end_date) {
      areas.push([
        { name: "Warmup", xAxis: d.dates[0], itemStyle: { color: "rgba(148,163,184,0.22)" } },
        { xAxis: d.split_dates.warmup_end_date },
      ]);
    }
    if (d.split_dates.validation_start_date) {
      areas.push([
        {
          name: "Validation",
          xAxis: d.split_dates.validation_start_date,
          itemStyle: { color: "rgba(16,185,129,0.14)" },
        },
        { xAxis: d.dates[d.dates.length - 1] },
      ]);
    }
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Observed", "Simulated"] },
      grid: { left: 60, right: 20, top: 38, bottom: 52 },
      xAxis: { type: "category", data: d.dates },
      yAxis: { type: "value", name: `Discharge (${unit})` },
      dataZoom: [
        { type: "inside" },
        { type: "slider", height: 18, bottom: 6 },
      ],
      series: [
        {
          name: "Observed",
          type: "line",
          data: d.qobs,
          showSymbol: false,
          lineStyle: { color: "#475569", width: 1.3, opacity: 0.7 },
        },
        {
          name: "Simulated",
          type: "line",
          data: d.qsim,
          showSymbol: false,
          lineStyle: { color: "#0e7490", width: 1.8 },
          markArea: { silent: true, data: areas },
        },
      ],
    };
  }, [job?.result, unit]);

  if (!activeBasin) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <p className="text-sm font-medium text-slate-700">Load a catchment first to calibrate models.</p>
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
  const result = job?.result;

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Config panel */}
        <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm xl:col-span-5">
          <h2 className="text-base font-semibold text-slate-900">Calibration Setup</h2>

          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs font-medium text-slate-600">
              Model
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
              >
                {compatibleModels.map((m) => (
                  <option key={m.name} value={m.name}>
                    {m.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              Optimizer
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as "de" | "lhs")}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
              >
                <option value="de">Differential Evolution (DE)</option>
                <option value="lhs">Latin Hypercube Search (LHS)</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              Warmup Steps
              <input
                type="number"
                min={0}
                max={activeBasin.n_steps - 4}
                value={warmup}
                onChange={(e) => setWarmup(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Cal Fraction ({Math.round(calFraction * 100)}%)
              <input
                type="range"
                min={0.3}
                max={0.9}
                step={0.05}
                value={calFraction}
                onChange={(e) => setCalFraction(Number(e.target.value))}
                className="mt-2.5 w-full"
              />
            </label>

            {method === "de" ? (
              <>
                <label className="text-xs font-medium text-slate-600">
                  Max Generations
                  <input
                    type="number"
                    min={1}
                    max={500}
                    value={maxiter}
                    onChange={(e) => setMaxiter(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Pop Size Multiplier
                  <input
                    type="number"
                    min={2}
                    max={40}
                    value={popsize}
                    onChange={(e) => setPopsize(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
              </>
            ) : (
              <label className="col-span-2 text-xs font-medium text-slate-600">
                LHS Samples
                <input
                  type="number"
                  min={10}
                  max={20000}
                  value={samples}
                  onChange={(e) => setSamples(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
                />
              </label>
            )}

            <label className="text-xs font-medium text-slate-600">
              Multi-Start Runs
              <input
                type="number"
                min={1}
                max={10}
                value={starts}
                onChange={(e) => setStarts(Math.max(1, Math.min(10, Number(e.target.value))))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Random Seed
              <input
                type="number"
                min={0}
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900"
              />
            </label>
          </div>

          {method === "de" && (
            <label className="flex items-center gap-2 text-xs font-medium text-slate-600">
              <input
                type="checkbox"
                checked={polish}
                onChange={(e) => setPolish(e.target.checked)}
                className="rounded border-slate-300"
              />
              Local polish after differential evolution (L-BFGS-B)
            </label>
          )}

          {/* Objective selector */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Objective Function
              </span>
              <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600">
                <input
                  type="checkbox"
                  checked={multiObjective}
                  onChange={(e) => setMultiObjective(e.target.checked)}
                />
                Weighted Multi-Obj
              </label>
            </div>
            {!multiObjective ? (
              <div className="grid grid-cols-4 gap-1.5">
                {OBJECTIVES.map((obj) => (
                  <button
                    key={obj}
                    type="button"
                    onClick={() => setSingleObjective(obj)}
                    className={`rounded-lg px-2 py-1.5 text-xs font-semibold uppercase transition ${
                      singleObjective === obj
                        ? "bg-hydro-700 text-white"
                        : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-100"
                    }`}
                  >
                    {obj.replace("_", "-")}
                  </button>
                ))}
              </div>
            ) : (
              <div className="space-y-1.5">
                {OBJECTIVES.map((obj) => (
                  <div key={obj} className="flex items-center justify-between gap-2 text-xs">
                    <label className="inline-flex items-center gap-2 font-medium uppercase text-slate-700">
                      <input
                        type="checkbox"
                        checked={objWeights[obj].enabled}
                        onChange={(e) =>
                          setObjWeights((prev) => ({
                            ...prev,
                            [obj]: { ...prev[obj], enabled: e.target.checked },
                          }))
                        }
                      />
                      {obj.replace("_", "-")}
                    </label>
                    <input
                      type="number"
                      min={0.05}
                      max={10}
                      step={0.05}
                      disabled={!objWeights[obj].enabled}
                      value={objWeights[obj].weight}
                      onChange={(e) =>
                        setObjWeights((prev) => ({
                          ...prev,
                          [obj]: { ...prev[obj], weight: Number(e.target.value) },
                        }))
                      }
                      className="w-20 rounded border border-slate-300 bg-white px-2 py-0.5 text-right tabular-nums disabled:opacity-40"
                    />
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Parameter Bounds & Locking */}
          <div className="space-y-2 border-t border-slate-100 pt-3">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Parameter Bounds & Locking
            </div>
            <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
              {modelMeta?.calibrated_parameters.map((key) => {
                const isLocked = Boolean(locked[key]);
                const [defaultLow, defaultHigh] = modelMeta.bounds[key];
                const pair = customBounds[key] ?? [defaultLow, defaultHigh];
                return (
                  <div
                    key={key}
                    className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs ${
                      isLocked ? "border-amber-200 bg-amber-50/50" : "border-slate-200 bg-white"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => setLocked((prev) => ({ ...prev, [key]: !prev[key] }))}
                      className="text-slate-500 hover:text-slate-800"
                      title={isLocked ? "Unlock parameter" : "Lock parameter at fixed value"}
                    >
                      {isLocked ? (
                        <Lock className="h-3.5 w-3.5 text-amber-600" />
                      ) : (
                        <Unlock className="h-3.5 w-3.5" />
                      )}
                    </button>
                    <span className="w-16 font-mono font-semibold text-slate-700">{key}</span>
                    {isLocked ? (
                      <input
                        type="number"
                        step="any"
                        value={fixedValues[key] ?? modelMeta.defaults[key]}
                        onChange={(e) =>
                          setFixedValues((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                        }
                        className="flex-1 rounded border border-amber-300 bg-white px-2 py-0.5 font-mono text-xs"
                      />
                    ) : (
                      <div className="flex flex-1 items-center gap-1.5">
                        <input
                          type="number"
                          step="any"
                          value={pair[0]}
                          onChange={(e) =>
                            setCustomBounds((prev) => ({
                              ...prev,
                              [key]: [Number(e.target.value), pair[1]],
                            }))
                          }
                          className="w-full rounded border border-slate-200 px-1.5 py-0.5 font-mono text-xs"
                        />
                        <span className="text-slate-400">–</span>
                        <input
                          type="number"
                          step="any"
                          value={pair[1]}
                          onChange={(e) =>
                            setCustomBounds((prev) => ({
                              ...prev,
                              [key]: [pair[0], Number(e.target.value)],
                            }))
                          }
                          className="w-full rounded border border-slate-200 px-1.5 py-0.5 font-mono text-xs"
                        />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <button
            type="button"
            onClick={handleRun}
            disabled={isRunning || !activeBasin.has_qobs}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-hydro-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-hydro-800 disabled:opacity-60"
          >
            {isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {isRunning ? "Calibrating..." : "Run Calibration"}
          </button>
          {!activeBasin.has_qobs && (
            <p className="text-xs text-amber-700">
              This catchment has no observed discharge (`qobs`), so calibration is disabled.
            </p>
          )}
        </section>

        {/* Progress & Results */}
        <section className="space-y-4 xl:col-span-7">
          {!job && (
            <div className="flex h-full min-h-[300px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center">
              <p className="text-sm font-medium text-slate-600">
                Configure your optimizer, split, and parameter bounds, then click Run Calibration.
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Chronological validation is strictly isolated from the objective loss.
              </p>
            </div>
          )}

          {job && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  {isRunning && <Loader2 className="h-4 w-4 animate-spin text-hydro-700" />}
                  <span className="text-sm font-semibold capitalize text-slate-900">
                    {job.status}
                  </span>
                  <span className="text-xs text-slate-500">{job.message}</span>
                </div>
                <span className="text-xs font-semibold tabular-nums text-hydro-700">
                  {job.progress_pct.toFixed(0)}%
                </span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full transition-all duration-300 ${
                    job.status === "failed"
                      ? "bg-rose-500"
                      : job.status === "completed"
                        ? "bg-emerald-500"
                        : "bg-hydro-600"
                  }`}
                  style={{ width: `${job.progress_pct}%` }}
                />
              </div>
              {job.error && (
                <div className="mt-3 rounded-lg bg-rose-50 p-2.5 text-xs text-rose-700">
                  {job.error}
                </div>
              )}
            </div>
          )}

          {convergenceOption && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="mb-2 text-sm font-semibold text-slate-900">Live Convergence Curve</h3>
              <EChart option={convergenceOption} height={220} />
            </div>
          )}

          {result && (
            <>
              {/* Actions */}
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() =>
                    sendToSimulator({
                      basinId: result.basin_id,
                      model: result.model,
                      parameters: result.parameters,
                      sourceLabel: `${result.model} calibration (loss=${result.objective_loss.toFixed(4)})`,
                    })
                  }
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-emerald-700"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send to Simulator
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void api.downloadCalibrationZip(
                      result.job_id,
                      `hydrostudio-${result.basin_id}-${result.model}-report.zip`
                    )
                  }
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
                >
                  <Archive className="h-3.5 w-3.5" />
                  Export ZIP Report
                </button>
              </div>

              {/* Cal vs Val metrics */}
              <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <MetricBadge
                  label="Cal NSE"
                  value={result.calibration_metrics.nse}
                  type="efficiency"
                  subtitle={`Val: ${formatScore(result.validation_metrics?.nse)}`}
                />
                <MetricBadge
                  label="Cal KGE"
                  value={result.calibration_metrics.kge}
                  type="efficiency"
                  subtitle={`Val: ${formatScore(result.validation_metrics?.kge)}`}
                />
                <MetricBadge
                  label="Cal RMSE"
                  value={result.calibration_metrics.rmse}
                  unit="mm"
                  subtitle={`Val: ${formatScore(result.validation_metrics?.rmse)}`}
                />
                <MetricBadge
                  label="Cal log-NSE"
                  value={result.calibration_metrics.log_nse}
                  type="efficiency"
                  subtitle={`Val: ${formatScore(result.validation_metrics?.log_nse)}`}
                />
              </div>

              {/* Shaded hydrograph */}
              {hydrographOption && (
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-slate-900">
                      Calibrated Hydrograph (Shaded Warmup / Validation)
                    </h3>
                    <span className="text-xs text-slate-500 tabular-nums">
                      {result.evaluations} evals · {result.elapsed_seconds.toFixed(2)}s
                    </span>
                  </div>
                  <EChart option={hydrographOption} height={310} />
                </div>
              )}

              {/* Fitted parameters */}
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="mb-3 text-sm font-semibold text-slate-900">Fitted Parameters</h3>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {Object.entries(result.bounds).map(([key, [low, high]]) => {
                    const val = result.parameters[key];
                    const pct = Math.max(0, Math.min(100, ((val - low) / (high - low)) * 100));
                    return (
                      <div key={key} className="rounded-lg border border-slate-100 bg-slate-50/60 px-3 py-2">
                        <div className="flex justify-between text-xs">
                          <span className="font-mono font-semibold text-slate-700">{key}</span>
                          <span className="font-mono font-semibold tabular-nums text-hydro-800">
                            {val.toFixed(4)}
                          </span>
                        </div>
                        <div className="mt-1.5 h-1.5 w-full rounded-full bg-slate-200">
                          <div
                            className="h-full rounded-full bg-hydro-600"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <div className="mt-0.5 flex justify-between text-[10px] text-slate-400 tabular-nums">
                          <span>{low}</span>
                          <span>{high}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {result.trials.length > 1 && (
                <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <h3 className="mb-2 text-sm font-semibold text-slate-900">
                    Multi-Start Trials (selected by training loss)
                  </h3>
                  <table className="min-w-full divide-y divide-slate-200 text-xs">
                    <thead>
                      <tr className="text-left text-slate-500">
                        <th className="py-1.5 pr-3">Start</th>
                        <th className="py-1.5 pr-3">Seed</th>
                        <th className="py-1.5 pr-3">Loss</th>
                        <th className="py-1.5 pr-3">Cal NSE</th>
                        <th className="py-1.5 pr-3">Val NSE</th>
                        <th className="py-1.5 pr-3">Evals</th>
                        <th className="py-1.5">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 tabular-nums">
                      {result.trials.map((t) => (
                        <tr key={t.start} className={t.is_best ? "bg-emerald-50/70 font-semibold" : ""}>
                          <td className="py-1.5 pr-3">
                            #{t.start} {t.is_best && "★"}
                          </td>
                          <td className="py-1.5 pr-3">{t.seed}</td>
                          <td className="py-1.5 pr-3">{t.objective_loss.toFixed(4)}</td>
                          <td className="py-1.5 pr-3">{formatScore(t.calibration_metrics.nse)}</td>
                          <td className="py-1.5 pr-3">{formatScore(t.validation_metrics?.nse)}</td>
                          <td className="py-1.5 pr-3">{t.evaluations}</td>
                          <td className="py-1.5">{t.elapsed_seconds.toFixed(2)}s</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
