import { useEffect, useMemo, useRef, useState } from "react";
import { Download, Loader2, RotateCcw, Sparkles } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import type { SimulateResponse } from "../types";

export function SimulatorView() {
  const {
    activeBasin,
    models,
    unit,
    simulatorPrefill,
    consumeSimulatorPrefill,
    setActiveTab,
  } = useWorkspace();

  const [selectedModel, setSelectedModel] = useState<string>("GR4J");
  const [params, setParams] = useState<Record<string, number>>({});
  const [warmup, setWarmup] = useState<number>(365);
  const [simResult, setSimResult] = useState<SimulateResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prefillBanner, setPrefillBanner] = useState<string | null>(null);
  const debounceRef = useRef<number | null>(null);

  const compatibleModels = useMemo(() => {
    if (!activeBasin) return models;
    return models.filter(
      (m) =>
        m.timestep === activeBasin.timestep &&
        (!m.temperature_required || activeBasin.has_temperature)
    );
  }, [models, activeBasin]);

  const modelMeta = useMemo(
    () => models.find((m) => m.name === selectedModel) || null,
    [models, selectedModel]
  );

  // Sync model/warmup when basin changes or when receiving prefill from Calibration Studio
  useEffect(() => {
    if (!activeBasin) return;
    if (simulatorPrefill && simulatorPrefill.basinId === activeBasin.basin_id) {
      setSelectedModel(simulatorPrefill.model);
      setParams(simulatorPrefill.parameters);
      setWarmup(activeBasin.recommended_warmup);
      setPrefillBanner(`Loaded calibrated parameters from ${simulatorPrefill.sourceLabel}`);
      consumeSimulatorPrefill();
      return;
    }
    const compatNames = compatibleModels.map((m) => m.name);
    if (compatNames.length > 0 && !compatNames.includes(selectedModel)) {
      const next = compatNames[0];
      const meta = models.find((m) => m.name === next);
      setSelectedModel(next);
      if (meta) setParams({ ...meta.defaults });
      setPrefillBanner(null);
    } else if (modelMeta && Object.keys(params).length === 0) {
      setParams({ ...modelMeta.defaults });
    }
    setWarmup(activeBasin.recommended_warmup);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeBasin?.basin_id, simulatorPrefill]);

  const handleModelChange = (name: string) => {
    setSelectedModel(name);
    const meta = models.find((m) => m.name === name);
    if (meta) setParams({ ...meta.defaults });
    setPrefillBanner(null);
  };

  // Debounced live simulation
  useEffect(() => {
    if (!activeBasin || !modelMeta) return;
    if (debounceRef.current) window.clearTimeout(debounceRef.current);
    debounceRef.current = window.setTimeout(async () => {
      setRunning(true);
      setError(null);
      try {
        const res = await api.simulate({
          basin_id: activeBasin.basin_id,
          model: selectedModel,
          parameters: params,
          warmup,
          unit,
        });
        setSimResult(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setRunning(false);
      }
    }, 120);
    return () => {
      if (debounceRef.current) window.clearTimeout(debounceRef.current);
    };
  }, [activeBasin, selectedModel, params, warmup, unit, modelMeta]);

  const hydrographOption = useMemo(() => {
    if (!simResult) return null;
    const d = simResult.diagnostics;
    const markAreaData = d.split_dates.warmup_end_date
      ? [
          [
            {
              name: "Warmup",
              xAxis: d.dates[0],
              itemStyle: { color: "rgba(148,163,184,0.18)" },
            },
            { xAxis: d.split_dates.warmup_end_date },
          ],
        ]
      : [];
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Simulated", ...(d.qobs ? ["Observed"] : [])] },
      grid: { left: 60, right: 24, top: 38, bottom: 52 },
      xAxis: { type: "category", data: d.dates },
      yAxis: { type: "value", name: `Discharge (${unit})` },
      dataZoom: [
        { type: "inside" },
        { type: "slider", height: 18, bottom: 6 },
      ],
      series: [
        ...(d.qobs
          ? [
              {
                name: "Observed",
                type: "line",
                data: d.qobs,
                showSymbol: false,
                lineStyle: { color: "#475569", width: 1.3, opacity: 0.75 },
                itemStyle: { color: "#475569" },
              },
            ]
          : []),
        {
          name: "Simulated",
          type: "line",
          data: d.qsim,
          showSymbol: false,
          lineStyle: { color: "#0e7490", width: 1.8 },
          itemStyle: { color: "#0e7490" },
          markArea: { silent: true, data: markAreaData },
        },
      ],
    };
  }, [simResult, unit]);

  const fdcOption = useMemo(() => {
    if (!simResult?.diagnostics.fdc) return null;
    const f = simResult.diagnostics.fdc;
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Simulated", ...(f.obs ? ["Observed"] : [])] },
      grid: { left: 60, right: 20, top: 36, bottom: 42 },
      xAxis: {
        type: "value",
        name: "Exceedance (%)",
        nameLocation: "middle",
        nameGap: 24,
        min: 0,
        max: 100,
      },
      yAxis: {
        type: "log",
        name: `Q (${unit})`,
        min: (val: { min: number }) => Math.max(0.001, val.min * 0.8),
      },
      series: [
        ...(f.obs
          ? [
              {
                name: "Observed",
                type: "line",
                data: f.exceedance_pct.map((x, i) => [x, Math.max(0.001, f.obs![i])]),
                showSymbol: false,
                lineStyle: { color: "#475569", width: 1.6 },
              },
            ]
          : []),
        {
          name: "Simulated",
          type: "line",
          data: f.exceedance_pct.map((x, i) => [x, Math.max(0.001, f.sim[i])]),
          showSymbol: false,
          lineStyle: { color: "#0e7490", width: 2 },
        },
      ],
    };
  }, [simResult, unit]);

  const scatterOption = useMemo(() => {
    if (!simResult?.diagnostics.scatter) return null;
    const s = simResult.diagnostics.scatter;
    return {
      animation: false,
      tooltip: { trigger: "item" },
      grid: { left: 60, right: 20, top: 28, bottom: 42 },
      xAxis: {
        type: "value",
        name: `Observed (${unit})`,
        nameLocation: "middle",
        nameGap: 24,
        min: s.min_val,
        max: s.max_val,
      },
      yAxis: { type: "value", name: `Simulated (${unit})`, min: s.min_val, max: s.max_val },
      series: [
        {
          name: "1:1 line",
          type: "line",
          data: [
            [s.min_val, s.min_val],
            [s.max_val, s.max_val],
          ],
          showSymbol: false,
          lineStyle: { color: "#94a3b8", type: "dashed", width: 1.5 },
        },
        {
          name: "Qsim vs Qobs",
          type: "scatter",
          symbolSize: 5,
          itemStyle: { color: "rgba(14,116,144,0.55)" },
          data: s.obs.map((o, i) => [o, s.sim[i]]),
        },
      ],
    };
  }, [simResult, unit]);

  const regimeOption = useMemo(() => {
    if (!simResult?.diagnostics.monthly_regime) return null;
    const r = simResult.diagnostics.monthly_regime;
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Simulated", ...(r.qobs ? ["Observed"] : [])] },
      grid: { left: 60, right: 20, top: 36, bottom: 32 },
      xAxis: { type: "category", data: r.months },
      yAxis: { type: "value", name: `Mean Q (${unit})` },
      series: [
        ...(r.qobs
          ? [
              {
                name: "Observed",
                type: "bar",
                data: r.qobs,
                itemStyle: { color: "#cbd5e1" },
              },
            ]
          : []),
        {
          name: "Simulated",
          type: "line",
          data: r.qsim,
          smooth: true,
          lineStyle: { color: "#0e7490", width: 2.2 },
          itemStyle: { color: "#0e7490" },
        },
      ],
    };
  }, [simResult, unit]);

  if (!activeBasin) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <p className="text-sm font-medium text-slate-700">No catchment loaded yet.</p>
        <button
          type="button"
          onClick={() => setActiveTab("data")}
          className="mt-3 rounded-xl bg-hydro-700 px-4 py-2 text-xs font-semibold text-white hover:bg-hydro-800"
        >
          Load a Sample or Upload CSV
        </button>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* Left parameter control sidebar */}
      <aside className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm xl:col-span-4 2xl:col-span-3">
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Model Structure ({compatibleModels.length} compatible)
          </label>
          <select
            value={selectedModel}
            onChange={(e) => handleModelChange(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-900"
          >
            {compatibleModels.map((m) => (
              <option key={m.name} value={m.name}>
                {m.name} ({m.calibrated_parameters.length} params)
              </option>
            ))}
          </select>
          {modelMeta && (
            <p className="mt-1.5 text-[11px] leading-snug text-slate-500">{modelMeta.variant}</p>
          )}
        </div>

        <div>
          <div className="flex items-center justify-between text-xs font-medium text-slate-600">
            <span>Warmup ({activeBasin.timestep} steps)</span>
            <span className="tabular-nums font-semibold">{warmup}</span>
          </div>
          <input
            type="range"
            min={0}
            max={Math.max(1, activeBasin.n_steps - 2)}
            value={warmup}
            onChange={(e) => setWarmup(Number(e.target.value))}
            className="mt-1 w-full"
          />
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              if (modelMeta) setParams({ ...modelMeta.defaults });
              setPrefillBanner(null);
            }}
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            type="button"
            onClick={() =>
              void api.downloadSimulationCsv({
                basin_id: activeBasin.basin_id,
                model: selectedModel,
                parameters: params,
                warmup,
                unit,
              })
            }
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-hydro-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-hydro-800"
          >
            <Download className="h-3.5 w-3.5" />
            CSV
          </button>
        </div>

        <div className="max-h-[540px] space-y-3 overflow-y-auto border-t border-slate-100 pr-1 pt-3">
          {modelMeta?.calibrated_parameters.map((key) => {
            const [low, high] = modelMeta.bounds[key];
            const val = params[key] ?? modelMeta.defaults[key];
            const span = high - low;
            const step = span <= 1 ? 0.005 : span <= 20 ? 0.05 : span <= 200 ? 0.5 : 1;
            return (
              <div key={key} className="space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-slate-700">{key}</span>
                  <input
                    type="number"
                    min={low}
                    max={high}
                    step={step}
                    value={Number.isFinite(val) ? Number(val.toFixed(4)) : low}
                    onChange={(e) => {
                      const next = Number(e.target.value);
                      if (Number.isFinite(next)) {
                        const clamped = Math.min(high, Math.max(low, next));
                        setParams((prev) => ({ ...prev, [key]: clamped }));
                      }
                    }}
                    className="w-24 rounded-md border border-slate-200 px-2 py-0.5 text-right font-mono text-xs tabular-nums text-slate-800"
                  />
                </div>
                <input
                  type="range"
                  min={low}
                  max={high}
                  step={step}
                  value={val}
                  onChange={(e) =>
                    setParams((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                  }
                  className="w-full"
                />
                <div className="flex justify-between text-[10px] text-slate-400 tabular-nums">
                  <span>{low}</span>
                  <span>{high}</span>
                </div>
              </div>
            );
          })}
        </div>
      </aside>

      {/* Main diagnostics area */}
      <div className="space-y-4 xl:col-span-8 2xl:col-span-9">
        {prefillBanner && (
          <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
            <span className="inline-flex items-center gap-2">
              <Sparkles className="h-4 w-4" />
              {prefillBanner}
            </span>
            <button
              type="button"
              onClick={() => setPrefillBanner(null)}
              className="text-emerald-700 hover:underline"
            >
              Dismiss
            </button>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {/* Metrics Strip */}
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <MetricBadge
            label="NSE"
            value={simResult?.diagnostics.metrics?.nse}
            type="efficiency"
            subtitle="Post-warmup"
          />
          <MetricBadge
            label="KGE (2009)"
            value={simResult?.diagnostics.metrics?.kge}
            type="efficiency"
            subtitle="Post-warmup"
          />
          <MetricBadge
            label="RMSE"
            value={simResult?.diagnostics.metrics?.rmse}
            unit="mm"
            subtitle="Lower is better"
          />
          <MetricBadge
            label="log-NSE"
            value={simResult?.diagnostics.metrics?.log_nse}
            type="efficiency"
            subtitle="Low-flow sensitivity"
          />
        </div>

        {/* Hydrograph */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">
              Live Hydrograph — {activeBasin.label} · {selectedModel}
            </h3>
            {running && (
              <span className="inline-flex items-center gap-1.5 text-xs text-hydro-700">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Updating...
              </span>
            )}
          </div>
          {hydrographOption && <EChart option={hydrographOption} height={320} />}
        </div>

        {/* Secondary diagnostics grid */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {fdcOption && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="mb-2 text-sm font-semibold text-slate-900">
                Flow Duration Curve (log scale)
              </h3>
              <EChart option={fdcOption} height={270} />
            </div>
          )}
          {scatterOption && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="mb-2 text-sm font-semibold text-slate-900">
                Observed vs Simulated Scatter
              </h3>
              <EChart option={scatterOption} height={270} />
            </div>
          )}
        </div>

        {regimeOption && (
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-2 text-sm font-semibold text-slate-900">
              Mean Monthly Regime (post-warmup)
            </h3>
            <EChart option={regimeOption} height={260} />
          </div>
        )}
      </div>
    </div>
  );
}
