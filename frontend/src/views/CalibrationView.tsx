import { useEffect, useMemo, useState } from "react";
import { Archive, Loader2, Lock, Play, Send, Unlock } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { formatScore, MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import { CHART_COLORS } from "../utils/chartTheme";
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

  const [locked, setLocked] = useState<Record<string, boolean>>({});
  const [fixedValues, setFixedValues] = useState<Record<string, number>>({});
  const [customBounds, setCustomBounds] = useState<Record<string, [number, number]>>({});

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
        message: "Starting calibration…",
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
        smooth: false,
        showSymbol: false,
        lineStyle: { width: 1.6 },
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
        {
          name: "Warmup",
          xAxis: d.dates[0],
          itemStyle: { color: CHART_COLORS.warmupArea },
          label: { color: CHART_COLORS.observedMuted, fontSize: 10 },
        },
        { xAxis: d.split_dates.warmup_end_date },
      ]);
    }
    if (d.split_dates.validation_start_date) {
      areas.push([
        {
          name: "Validation",
          xAxis: d.split_dates.validation_start_date,
          itemStyle: { color: CHART_COLORS.validationArea },
          label: { color: CHART_COLORS.simulated, fontSize: 10 },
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
          lineStyle: { color: CHART_COLORS.observedMuted, width: 1.2, opacity: 0.85 },
          itemStyle: { color: CHART_COLORS.observedMuted },
        },
        {
          name: "Simulated",
          type: "line",
          data: d.qsim,
          showSymbol: false,
          lineStyle: { color: CHART_COLORS.simulated, width: 1.6 },
          itemStyle: { color: CHART_COLORS.simulated },
          markArea: { silent: true, data: areas },
        },
      ],
    };
  }, [job?.result, unit]);

  if (!activeBasin) {
    return (
      <div className="academic-card p-10 text-center">
        <p className="font-serif text-sm text-stone-700">
          Load a catchment first to calibrate models.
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
  const result = job?.result;

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-3 text-xs text-stone-800">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Config panel */}
        <section className="academic-card space-y-4 p-5 xl:col-span-5">
          <div className="border-b border-stone-200 pb-2">
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Calibration Configuration
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs text-stone-600">
              Model
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs"
              >
                {compatibleModels.map((m) => (
                  <option key={m.name} value={m.name}>
                    {m.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-stone-600">
              Optimizer
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as "de" | "lhs")}
                className="academic-input mt-1 w-full px-2.5 py-1.5 text-xs"
              >
                <option value="de">Differential Evolution (DE)</option>
                <option value="lhs">Latin Hypercube Search (LHS)</option>
              </select>
            </label>
            <label className="text-xs text-stone-600">
              Warmup Steps
              <input
                type="number"
                min={0}
                max={activeBasin.n_steps - 4}
                value={warmup}
                onChange={(e) => setWarmup(Number(e.target.value))}
                className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
              />
            </label>
            <label className="text-xs text-stone-600">
              Calibration Split ({Math.round(calFraction * 100)}%)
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
                <label className="text-xs text-stone-600">
                  Max Generations
                  <input
                    type="number"
                    min={1}
                    max={500}
                    value={maxiter}
                    onChange={(e) => setMaxiter(Number(e.target.value))}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-xs text-stone-600">
                  Pop Size Multiplier
                  <input
                    type="number"
                    min={2}
                    max={40}
                    value={popsize}
                    onChange={(e) => setPopsize(Number(e.target.value))}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
                  />
                </label>
              </>
            ) : (
              <label className="col-span-2 text-xs text-stone-600">
                LHS Samples
                <input
                  type="number"
                  min={10}
                  max={20000}
                  value={samples}
                  onChange={(e) => setSamples(Number(e.target.value))}
                  className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
                />
              </label>
            )}

            <label className="text-xs text-stone-600">
              Multi-Start Runs
              <input
                type="number"
                min={1}
                max={10}
                value={starts}
                onChange={(e) => setStarts(Math.max(1, Math.min(10, Number(e.target.value))))}
                className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
              />
            </label>
            <label className="text-xs text-stone-600">
              Random Seed
              <input
                type="number"
                min={0}
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value))}
                className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
              />
            </label>
          </div>

          {method === "de" && (
            <label className="flex items-center gap-2 text-xs text-stone-600">
              <input
                type="checkbox"
                checked={polish}
                onChange={(e) => setPolish(e.target.checked)}
                className="accent-stone-900"
              />
              Local polish after differential evolution (L-BFGS-B)
            </label>
          )}

          {/* Objective selector */}
          <div className="space-y-2.5 rounded border border-stone-200 bg-[#fafaf8] p-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
                Objective Function
              </span>
              <label className="inline-flex items-center gap-1.5 text-xs text-stone-600">
                <input
                  type="checkbox"
                  checked={multiObjective}
                  onChange={(e) => setMultiObjective(e.target.checked)}
                  className="accent-stone-900"
                />
                Weighted Multi-Objective
              </label>
            </div>
            {!multiObjective ? (
              <div className="grid grid-cols-4 gap-1.5">
                {OBJECTIVES.map((obj) => (
                  <button
                    key={obj}
                    type="button"
                    onClick={() => setSingleObjective(obj)}
                    className={`rounded px-2 py-1.5 font-mono text-[11px] uppercase transition ${
                      singleObjective === obj
                        ? "bg-stone-900 text-white"
                        : "border border-stone-300 bg-white text-stone-700 hover:bg-stone-50"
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
                    <label className="inline-flex items-center gap-2 font-mono uppercase text-stone-700">
                      <input
                        type="checkbox"
                        checked={objWeights[obj].enabled}
                        onChange={(e) =>
                          setObjWeights((prev) => ({
                            ...prev,
                            [obj]: { ...prev[obj], enabled: e.target.checked },
                          }))
                        }
                        className="accent-stone-900"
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
                      className="academic-input w-20 px-2 py-0.5 text-right font-mono tabular-nums disabled:opacity-40"
                    />
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Parameter Bounds & Locking */}
          <div className="space-y-2 border-t border-stone-200 pt-3">
            <div className="text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
              Parameter Bounds & Fixed Constraints
            </div>
            <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
              {modelMeta?.calibrated_parameters.map((key) => {
                const isLocked = Boolean(locked[key]);
                const [defaultLow, defaultHigh] = modelMeta.bounds[key];
                const pair = customBounds[key] ?? [defaultLow, defaultHigh];
                return (
                  <div
                    key={key}
                    className={`flex items-center gap-2 rounded border px-2.5 py-1.5 text-xs ${
                      isLocked ? "border-stone-400 bg-stone-100" : "border-stone-200 bg-white"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => setLocked((prev) => ({ ...prev, [key]: !prev[key] }))}
                      className="text-stone-500 hover:text-stone-900"
                      title={isLocked ? "Unlock parameter" : "Fix parameter value"}
                    >
                      {isLocked ? (
                        <Lock className="h-3.5 w-3.5 text-[#8a5a19]" />
                      ) : (
                        <Unlock className="h-3.5 w-3.5" />
                      )}
                    </button>
                    <span className="w-16 font-mono font-medium text-stone-800">{key}</span>
                    {isLocked ? (
                      <input
                        type="number"
                        step="any"
                        value={fixedValues[key] ?? modelMeta.defaults[key]}
                        onChange={(e) =>
                          setFixedValues((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                        }
                        className="academic-input flex-1 px-2 py-0.5 font-mono text-xs tabular-nums"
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
                          className="academic-input w-full px-1.5 py-0.5 font-mono text-xs tabular-nums"
                        />
                        <span className="text-stone-400">–</span>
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
                          className="academic-input w-full px-1.5 py-0.5 font-mono text-xs tabular-nums"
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
            className="academic-btn-primary w-full py-2.5"
          >
            {isRunning ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
            {isRunning ? "Calibrating…" : "Run Calibration"}
          </button>
          {!activeBasin.has_qobs && (
            <p className="text-xs text-[#8a5a19]">
              This catchment has no observed discharge (qobs); calibration requires observed data.
            </p>
          )}
        </section>

        {/* Progress & Results */}
        <section className="space-y-4 xl:col-span-7">
          {!job && (
            <div className="flex h-full min-h-[300px] flex-col items-center justify-center rounded border border-dashed border-stone-300 bg-white p-8 text-center">
              <p className="font-serif text-sm text-stone-700">
                Configure optimizer settings, split ratio, and parameter bounds, then run calibration.
              </p>
              <p className="mt-1 text-xs text-stone-500">
                The chronological validation period is strictly excluded from the objective function.
              </p>
            </div>
          )}

          {job && (
            <div className="academic-card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  {isRunning && <Loader2 className="h-3.5 w-3.5 animate-spin text-stone-700" />}
                  <span className="font-mono text-xs font-medium uppercase text-stone-900">
                    {job.status}
                  </span>
                  <span className="text-xs text-stone-500">{job.message}</span>
                </div>
                <span className="font-mono text-xs tabular-nums text-stone-700">
                  {job.progress_pct.toFixed(0)}%
                </span>
              </div>
              <div className="mt-2 h-1.5 overflow-hidden rounded-sm bg-stone-200">
                <div
                  className={`h-full transition-all duration-300 ${
                    job.status === "failed"
                      ? "bg-[#8b2e2e]"
                      : job.status === "completed"
                        ? "bg-[#2f5d46]"
                        : "bg-hydro-700"
                  }`}
                  style={{ width: `${job.progress_pct}%` }}
                />
              </div>
              {job.error && (
                <div className="mt-3 rounded border-l-2 border-[#8b2e2e] bg-stone-50 p-2.5 text-xs text-stone-800">
                  {job.error}
                </div>
              )}
            </div>
          )}

          {convergenceOption && (
            <figure className="academic-card p-4">
              <figcaption className="mb-2 text-xs text-stone-700">
                <span className="font-serif text-sm font-semibold text-stone-900">Figure 1.</span>{" "}
                Objective loss convergence trajectory
              </figcaption>
              <EChart option={convergenceOption} height={220} />
            </figure>
          )}

          {result && (
            <>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() =>
                    sendToSimulator({
                      basinId: result.basin_id,
                      model: result.model,
                      parameters: result.parameters,
                      sourceLabel: `${result.model} calibration (loss = ${result.objective_loss.toFixed(4)})`,
                    })
                  }
                  className="academic-btn-primary"
                >
                  <Send className="h-3 w-3" />
                  Send to Model Explorer
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void api.downloadCalibrationZip(
                      result.job_id,
                      `hydrostudio-${result.basin_id}-${result.model}-report.zip`
                    )
                  }
                  className="academic-btn-secondary"
                >
                  <Archive className="h-3 w-3" />
                  Export ZIP Report
                </button>
              </div>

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

              {hydrographOption && (
                <figure className="academic-card p-4">
                  <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
                    <figcaption className="text-xs text-stone-700">
                      <span className="font-serif text-sm font-semibold text-stone-900">Figure 2.</span>{" "}
                      Calibrated hydrograph with warmup and validation periods shaded
                    </figcaption>
                    <span className="font-mono text-[11px] text-stone-500 tabular-nums">
                      {result.evaluations} evals · {result.elapsed_seconds.toFixed(2)} s
                    </span>
                  </div>
                  <EChart option={hydrographOption} height={310} />
                </figure>
              )}

              <div className="academic-card p-4">
                <h3 className="mb-3 font-serif text-sm font-semibold text-stone-900">
                  Table 1. Fitted Parameter Estimates
                </h3>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {Object.entries(result.bounds).map(([key, [low, high]]) => {
                    const val = result.parameters[key];
                    const pct = Math.max(0, Math.min(100, ((val - low) / (high - low)) * 100));
                    return (
                      <div key={key} className="rounded border border-stone-200 bg-[#fafaf8] px-3 py-2">
                        <div className="flex justify-between font-mono text-xs">
                          <span className="font-medium text-stone-800">{key}</span>
                          <span className="tabular-nums text-stone-900">{val.toFixed(4)}</span>
                        </div>
                        <div className="mt-1.5 h-1 w-full bg-stone-200">
                          <div className="h-full bg-stone-700" style={{ width: `${pct}%` }} />
                        </div>
                        <div className="mt-0.5 flex justify-between font-mono text-[10px] text-stone-400 tabular-nums">
                          <span>{low}</span>
                          <span>{high}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {result.trials.length > 1 && (
                <div className="academic-card overflow-x-auto p-4">
                  <h3 className="mb-3 font-serif text-sm font-semibold text-stone-900">
                    Table 2. Multi-Start Trials (selected by training loss)
                  </h3>
                  <table className="academic-table">
                    <thead>
                      <tr>
                        <th className="py-2 pr-3">Start</th>
                        <th className="py-2 pr-3">Seed</th>
                        <th className="py-2 pr-3">Loss</th>
                        <th className="py-2 pr-3">Cal NSE</th>
                        <th className="py-2 pr-3">Val NSE</th>
                        <th className="py-2 pr-3">Evals</th>
                        <th className="py-2">Time</th>
                      </tr>
                    </thead>
                    <tbody className="font-mono tabular-nums">
                      {result.trials.map((t) => (
                        <tr key={t.start} className={t.is_best ? "bg-stone-100/80 font-semibold" : ""}>
                          <td className="py-1.5 pr-3">
                            {t.start}
                            {t.is_best ? " *" : ""}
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
                  <p className="mt-2 text-[11px] italic text-stone-500">
                    * Selected parameter set (lowest training-period objective loss).
                  </p>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
