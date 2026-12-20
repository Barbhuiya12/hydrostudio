import { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Download, Loader2, Play, Plus, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { formatVolume, MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import type { WaterUsePreset, WaterUseResultPayload, WaterUseSectorSpec } from "../types";

export function WaterUseView() {
  const { activeBasin, basins, models, loadSampleById, setActiveBasinId } = useWorkspace();
  const dailyBasins = basins.filter((b) => b.timestep === "daily");
  const isDaily = activeBasin?.timestep === "daily";

  const [presets, setPresets] = useState<WaterUsePreset[]>([]);
  const [selectedModel, setSelectedModel] = useState("GR4J");
  const [allocation, setAllocation] = useState<"priority" | "lp">("priority");
  const [envFlow, setEnvFlow] = useState(168000);
  const [pumpingCap, setPumpingCap] = useState<string>("378000");
  const [baseflowFrac, setBaseflowFrac] = useState(0.25);
  const [gwRecession, setGwRecession] = useState(0.03);
  const [gwInit, setGwInit] = useState(10500000);
  const [gwCap, setGwCap] = useState<string>("50400000");
  const [resCap, setResCap] = useState(0);
  const [resInit, setResInit] = useState(0);
  const [resRelease, setResRelease] = useState<string>("");
  const [resEvap, setResEvap] = useState(0);
  const [sectors, setSectors] = useState<WaterUseSectorSpec[]>([]);
  const [result, setResult] = useState<WaterUseResultPayload | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const dailyModels = useMemo(
    () =>
      models.filter(
        (m) =>
          m.timestep === "daily" &&
          (!m.temperature_required || Boolean(activeBasin?.has_temperature))
      ),
    [models, activeBasin]
  );

  const applyPreset = (preset: WaterUsePreset) => {
    setAllocation(preset.allocation);
    setEnvFlow(preset.environmental_flow);
    setPumpingCap(preset.pumping_capacity === null ? "" : String(preset.pumping_capacity));
    setBaseflowFrac(preset.baseflow_fraction);
    setGwRecession(preset.groundwater_recession);
    setGwInit(preset.groundwater_initial);
    setGwCap(preset.groundwater_capacity === null ? "" : String(preset.groundwater_capacity));
    setResCap(preset.reservoir_capacity);
    setResInit(preset.reservoir_initial);
    setResRelease(preset.reservoir_release === null ? "" : String(preset.reservoir_release));
    setResEvap(preset.reservoir_evaporation);
    setSectors(preset.sectors.map((s) => ({ ...s })));
  };

  useEffect(() => {
    if (!isDaily || !activeBasin) return;
    let cancelled = false;
    (async () => {
      try {
        const list = await api.getWaterUsePresets(activeBasin.basin_id);
        if (cancelled) return;
        setPresets(list);
        if (list.length > 0 && sectors.length === 0) {
          applyPreset(list[0]);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeBasin?.basin_id, isDaily]);

  const buildPayload = () => ({
    basin_id: activeBasin!.basin_id,
    model: selectedModel,
    allocation,
    environmental_flow: envFlow,
    pumping_capacity: pumpingCap.trim() === "" ? null : Number(pumpingCap),
    external_recharge: 0,
    baseflow_fraction: baseflowFrac,
    groundwater_recession: gwRecession,
    groundwater_initial: gwInit,
    groundwater_capacity: gwCap.trim() === "" ? null : Number(gwCap),
    reservoir_capacity: resCap,
    reservoir_initial: Math.min(resInit, resCap),
    reservoir_release: resRelease.trim() === "" ? null : Number(resRelease),
    reservoir_evaporation: resCap > 0 ? resEvap : 0,
    sectors,
  });

  const handleRun = async (overrideAllocation?: "priority" | "lp") => {
    if (!activeBasin || !isDaily) return;
    setError(null);
    setRunning(true);
    try {
      const payload = buildPayload();
      if (overrideAllocation) payload.allocation = overrideAllocation;
      const res = await api.simulateWaterUse(payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunning(false);
    }
  };

  const addSector = () => {
    setSectors((prev) => [
      ...prev,
      {
        name: `Sector ${prev.length + 1}`,
        sector_type: "custom",
        source: "mixed",
        priority: prev.length,
        consumption_fraction: 0.4,
        groundwater_return_fraction: 0.1,
        return_delay_days: 2,
        demand_m3_day: 25000,
      },
    ]);
  };

  const updateSector = (idx: number, patch: Partial<WaterUseSectorSpec>) => {
    setSectors((prev) => prev.map((s, i) => (i === idx ? { ...s, ...patch } : s)));
  };

  const outflowOption = useMemo(() => {
    if (!result) return null;
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Natural Outflow", "Managed Outflow", "Env. Flow Target"] },
      grid: { left: 60, right: 20, top: 38, bottom: 52 },
      xAxis: { type: "category", data: result.dates },
      yAxis: { type: "value", name: "Flow (m³/s)" },
      dataZoom: [
        { type: "inside" },
        { type: "slider", height: 18, bottom: 6 },
      ],
      series: [
        {
          name: "Natural Outflow",
          type: "line",
          data: result.daily.natural_runoff_m3s,
          showSymbol: false,
          lineStyle: { color: "#94a3b8", width: 1.5, type: "dashed" },
        },
        {
          name: "Managed Outflow",
          type: "line",
          data: result.daily.river_outflow_m3s,
          showSymbol: false,
          lineStyle: { color: "#0e7490", width: 1.9 },
          areaStyle: { color: "rgba(14,116,144,0.08)" },
        },
        {
          name: "Env. Flow Target",
          type: "line",
          data: result.daily.environmental_flow_m3s,
          showSymbol: false,
          lineStyle: { color: "#10b981", width: 1.4, type: "dotted" },
        },
      ],
    };
  }, [result]);

  const storageOption = useMemo(() => {
    if (!result) return null;
    return {
      animation: false,
      tooltip: { trigger: "axis" },
      legend: { top: 0, data: ["Groundwater", "Reservoir", "Pending Returns"] },
      grid: { left: 72, right: 20, top: 36, bottom: 36 },
      xAxis: { type: "category", data: result.dates },
      yAxis: { type: "value", name: "Storage (m³)" },
      dataZoom: [{ type: "inside" }],
      series: [
        { name: "Groundwater", type: "line", data: result.daily.groundwater_storage, showSymbol: false, lineStyle: { color: "#0369a1", width: 1.8 } },
        { name: "Reservoir", type: "line", data: result.daily.reservoir_storage, showSymbol: false, lineStyle: { color: "#0d9488", width: 1.8 } },
        { name: "Pending Returns", type: "line", data: result.daily.pending_returns, showSymbol: false, lineStyle: { color: "#f59e0b", width: 1.4 } },
      ],
    };
  }, [result]);

  const sectorOption = useMemo(() => {
    if (!result || !result.sectors.length) return null;
    const names = result.sectors.map((s) => s.name);
    return {
      animation: false,
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      legend: { top: 0, data: ["Surface Supply", "Groundwater Supply", "Unmet"] },
      grid: { left: 72, right: 20, top: 36, bottom: 40 },
      xAxis: { type: "category", data: names },
      yAxis: { type: "value", name: "Total Volume (m³)" },
      series: [
        { name: "Surface Supply", type: "bar", stack: "s", data: result.sectors.map((s) => s.surface_withdrawal), itemStyle: { color: "#0891b2" } },
        { name: "Groundwater Supply", type: "bar", stack: "s", data: result.sectors.map((s) => s.groundwater_withdrawal), itemStyle: { color: "#1d4ed8" } },
        { name: "Unmet", type: "bar", stack: "s", data: result.sectors.map((s) => s.unmet), itemStyle: { color: "#f43f5e" } },
      ],
    };
  }, [result]);

  if (!isDaily) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm space-y-3">
        <p className="text-sm font-medium text-slate-700">
          Water-Use & Allocation Lab requires a <strong>daily</strong> catchment.
        </p>
        <div className="flex flex-wrap justify-center gap-2">
          {dailyBasins.map((b) => (
            <button
              key={b.basin_id}
              type="button"
              onClick={() => setActiveBasinId(b.basin_id)}
              className="rounded-xl border border-hydro-300 bg-hydro-50 px-4 py-2 text-xs font-semibold text-hydro-800"
            >
              Switch to {b.label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => void loadSampleById("temperate_daily")}
            className="rounded-xl bg-hydro-700 px-4 py-2 text-xs font-semibold text-white hover:bg-hydro-800"
          >
            Load Greenfield Daily Sample
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Presets & Controls */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Water-Use & Allocation Lab</h2>
            <p className="text-xs text-slate-500">
              Native daily mass-conserving accounting across surface, groundwater, reservoir, and delayed return flows.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              {(["priority", "lp"] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => {
                    setAllocation(mode);
                    if (result) void handleRun(mode);
                  }}
                  className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
                    allocation === mode
                      ? "bg-white text-hydro-800 shadow-sm"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {mode === "priority" ? "Priority" : "LP Optimal"}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() => void handleRun()}
              disabled={running}
              className="inline-flex items-center gap-2 rounded-xl bg-hydro-700 px-5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-hydro-800 disabled:opacity-60"
            >
              {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run Allocation
            </button>
          </div>
        </div>

        {/* Preset buttons */}
        {presets.length > 0 && (
          <div className="grid grid-cols-1 gap-2.5 md:grid-cols-3">
            {presets.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => applyPreset(p)}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-left transition hover:border-hydro-400 hover:bg-hydro-50/40"
              >
                <div className="text-xs font-semibold text-slate-900">{p.name}</div>
                <div className="mt-1 text-[11px] leading-snug text-slate-500">{p.description}</div>
              </button>
            ))}
          </div>
        )}

        {/* Hydro/Reservoir/GW controls */}
        <div className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 md:grid-cols-4 xl:grid-cols-6">
          <label className="text-xs font-medium text-slate-600">
            Natural Model
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
            >
              {dailyModels.map((m) => (
                <option key={m.name} value={m.name}>
                  {m.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-600">
            Env. Flow (m³/d)
            <input
              type="number"
              min={0}
              value={envFlow}
              onChange={(e) => setEnvFlow(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Pumping Cap (m³/d)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={pumpingCap}
              onChange={(e) => setPumpingCap(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Baseflow Fraction
            <input
              type="number"
              min={0}
              max={1}
              step={0.05}
              value={baseflowFrac}
              onChange={(e) => setBaseflowFrac(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            GW Recession
            <input
              type="number"
              min={0}
              max={1}
              step={0.005}
              value={gwRecession}
              onChange={(e) => setGwRecession(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            GW Initial (m³)
            <input
              type="number"
              min={0}
              value={gwInit}
              onChange={(e) => setGwInit(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            GW Capacity (m³)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={gwCap}
              onChange={(e) => setGwCap(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Reservoir Cap (m³)
            <input
              type="number"
              min={0}
              value={resCap}
              onChange={(e) => setResCap(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Reservoir Init (m³)
            <input
              type="number"
              min={0}
              max={resCap}
              value={resInit}
              onChange={(e) => setResInit(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Res. Release (m³/d)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={resRelease}
              onChange={(e) => setResRelease(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
          <label className="text-xs font-medium text-slate-600">
            Res. Evap (m³/d)
            <input
              type="number"
              min={0}
              value={resEvap}
              onChange={(e) => setResEvap(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </label>
        </div>

        {/* Sector builder */}
        <div className="space-y-2 border-t border-slate-100 pt-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Demand Sectors ({sectors.length})
            </span>
            <button
              type="button"
              onClick={addSector}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Sector
            </button>
          </div>
          <div className="space-y-2">
            {sectors.map((s, idx) => (
              <div
                key={idx}
                className="grid grid-cols-2 items-end gap-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3 md:grid-cols-4 xl:grid-cols-8"
              >
                <label className="text-[11px] font-medium text-slate-600">
                  Name
                  <input
                    type="text"
                    value={s.name}
                    onChange={(e) => updateSector(idx, { name: e.target.value })}
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  Type
                  <select
                    value={s.sector_type}
                    onChange={(e) =>
                      updateSector(idx, {
                        sector_type: e.target.value as WaterUseSectorSpec["sector_type"],
                      })
                    }
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  >
                    <option value="domestic">Domestic</option>
                    <option value="irrigation">Irrigation</option>
                    <option value="industrial">Industrial</option>
                    <option value="custom">Custom</option>
                  </select>
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  Source
                  <select
                    value={s.source}
                    onChange={(e) =>
                      updateSector(idx, { source: e.target.value as WaterUseSectorSpec["source"] })
                    }
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  >
                    <option value="surface">Surface</option>
                    <option value="groundwater">Groundwater</option>
                    <option value="mixed">Mixed</option>
                  </select>
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  Priority (0=highest)
                  <input
                    type="number"
                    min={0}
                    value={s.priority}
                    onChange={(e) => updateSector(idx, { priority: Number(e.target.value) })}
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  {s.sector_type === "domestic" && s.population !== undefined && s.population !== null
                    ? "Population"
                    : s.sector_type === "irrigation" &&
                        s.irrigated_area_km2 !== undefined &&
                        s.irrigated_area_km2 !== null
                      ? "Irrig. Area (km²)"
                      : "Demand (m³/d)"}
                  {s.sector_type === "domestic" && s.population !== undefined && s.population !== null ? (
                    <input
                      type="number"
                      min={0}
                      value={s.population}
                      onChange={(e) => updateSector(idx, { population: Number(e.target.value) })}
                      className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                    />
                  ) : s.sector_type === "irrigation" &&
                    s.irrigated_area_km2 !== undefined &&
                    s.irrigated_area_km2 !== null ? (
                    <input
                      type="number"
                      min={0}
                      step={0.1}
                      value={s.irrigated_area_km2}
                      onChange={(e) =>
                        updateSector(idx, { irrigated_area_km2: Number(e.target.value) })
                      }
                      className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                    />
                  ) : (
                    <input
                      type="number"
                      min={0}
                      value={s.demand_m3_day ?? 0}
                      onChange={(e) => updateSector(idx, { demand_m3_day: Number(e.target.value) })}
                      className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                    />
                  )}
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  Consumption
                  <input
                    type="number"
                    min={0}
                    max={1}
                    step={0.05}
                    value={s.consumption_fraction}
                    onChange={(e) =>
                      updateSector(idx, { consumption_fraction: Number(e.target.value) })
                    }
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="text-[11px] font-medium text-slate-600">
                  Return Delay (d)
                  <input
                    type="number"
                    min={0}
                    value={s.return_delay_days}
                    onChange={(e) =>
                      updateSector(idx, { return_delay_days: Number(e.target.value) })
                    }
                    className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => setSectors((prev) => prev.filter((_, i) => i !== idx))}
                    className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title="Remove sector"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Results */}
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3.5 py-1 text-xs font-semibold text-emerald-800">
              <CheckCircle2 className="h-4 w-4" />
              Mass balance verified · max |error| ={" "}
              {result.summary.maximum_daily_balance_error.toExponential(2)} m³
            </div>
            <button
              type="button"
              onClick={() =>
                void api.downloadWaterUseCsv(
                  buildPayload(),
                  `hydrostudio-${result.basin_id}-water-balance.csv`
                )
              }
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              Export Water-Balance CSV
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <MetricBadge
              label="Total Requested"
              value={result.summary.total_requested / 1e6}
              unit="M m³"
              digits={2}
              subtitle={`Allocation: ${result.summary.allocation.toUpperCase()}`}
            />
            <MetricBadge
              label="Surface + GW Supply"
              value={
                (result.summary.total_surface_withdrawal +
                  result.summary.total_groundwater_withdrawal) /
                1e6
              }
              unit="M m³"
              digits={2}
            />
            <MetricBadge
              label="Unmet Demand"
              value={result.summary.unmet_demand / 1e6}
              unit="M m³"
              digits={2}
              subtitle={
                result.summary.total_requested > 0
                  ? `${((100 * result.summary.unmet_demand) / result.summary.total_requested).toFixed(1)}% shortfall`
                  : undefined
              }
            />
            <MetricBadge
              label="Consumed"
              value={result.summary.consumed / 1e6}
              unit="M m³"
              digits={2}
              subtitle={`Env. deficit: ${formatVolume(result.summary.total_environmental_deficit)}`}
            />
          </div>

          {outflowOption && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="mb-2 text-sm font-semibold text-slate-900">
                Natural vs Managed River Outflow ({result.model})
              </h3>
              <EChart option={outflowOption} height={310} />
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {storageOption && (
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="mb-2 text-sm font-semibold text-slate-900">Storage Trajectories</h3>
                <EChart option={storageOption} height={270} />
              </div>
            )}
            {sectorOption && (
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="mb-2 text-sm font-semibold text-slate-900">
                  Sector Supply vs Unmet Breakdown
                </h3>
                <EChart option={sectorOption} height={270} />
              </div>
            )}
          </div>

          {result.sectors.length > 0 && (
            <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead>
                  <tr className="text-left text-slate-500">
                    <th className="py-2 pr-3">Sector</th>
                    <th className="py-2 pr-3">Requested</th>
                    <th className="py-2 pr-3">Surface</th>
                    <th className="py-2 pr-3">Groundwater</th>
                    <th className="py-2 pr-3">Unmet</th>
                    <th className="py-2">Fulfillment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 tabular-nums">
                  {result.sectors.map((s) => (
                    <tr key={s.name}>
                      <td className="py-2 pr-3 font-semibold text-slate-800">{s.name}</td>
                      <td className="py-2 pr-3">{formatVolume(s.requested)}</td>
                      <td className="py-2 pr-3">{formatVolume(s.surface_withdrawal)}</td>
                      <td className="py-2 pr-3">{formatVolume(s.groundwater_withdrawal)}</td>
                      <td className="py-2 pr-3 text-rose-600">{formatVolume(s.unmet)}</td>
                      <td className="py-2">
                        <span className="font-semibold text-hydro-800">
                          {s.fulfillment_pct.toFixed(1)}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
