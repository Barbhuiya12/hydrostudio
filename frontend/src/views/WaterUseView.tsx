import { useEffect, useMemo, useState } from "react";
import { Download, Loader2, Play, Plus, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { formatVolume, MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import { CHART_COLORS } from "../utils/chartTheme";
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
          lineStyle: { color: CHART_COLORS.referenceLine, width: 1.4, type: "dashed" },
          itemStyle: { color: CHART_COLORS.referenceLine },
        },
        {
          name: "Managed Outflow",
          type: "line",
          data: result.daily.river_outflow_m3s,
          showSymbol: false,
          lineStyle: { color: CHART_COLORS.simulated, width: 1.7 },
          areaStyle: { color: CHART_COLORS.simulatedArea },
          itemStyle: { color: CHART_COLORS.simulated },
        },
        {
          name: "Env. Flow Target",
          type: "line",
          data: result.daily.environmental_flow_m3s,
          showSymbol: false,
          lineStyle: { color: CHART_COLORS.envFlow, width: 1.3, type: "dotted" },
          itemStyle: { color: CHART_COLORS.envFlow },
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
        { name: "Groundwater", type: "line", data: result.daily.groundwater_storage, showSymbol: false, lineStyle: { color: CHART_COLORS.groundwater, width: 1.6 }, itemStyle: { color: CHART_COLORS.groundwater } },
        { name: "Reservoir", type: "line", data: result.daily.reservoir_storage, showSymbol: false, lineStyle: { color: CHART_COLORS.reservoir, width: 1.6 }, itemStyle: { color: CHART_COLORS.reservoir } },
        { name: "Pending Returns", type: "line", data: result.daily.pending_returns, showSymbol: false, lineStyle: { color: CHART_COLORS.pendingReturns, width: 1.3 }, itemStyle: { color: CHART_COLORS.pendingReturns } },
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
        { name: "Surface Supply", type: "bar", stack: "s", barMaxWidth: 44, data: result.sectors.map((s) => s.surface_withdrawal), itemStyle: { color: CHART_COLORS.simulated } },
        { name: "Groundwater Supply", type: "bar", stack: "s", barMaxWidth: 44, data: result.sectors.map((s) => s.groundwater_withdrawal), itemStyle: { color: CHART_COLORS.simulatedLight } },
        { name: "Unmet", type: "bar", stack: "s", barMaxWidth: 44, data: result.sectors.map((s) => s.unmet), itemStyle: { color: CHART_COLORS.unmet } },
      ],
    };
  }, [result]);

  if (!isDaily) {
    return (
      <div className="academic-card space-y-3 p-10 text-center">
        <p className="font-serif text-sm text-stone-700">
          Water-use accounting requires a <strong>daily</strong> catchment.
        </p>
        <div className="flex flex-wrap justify-center gap-2">
          {dailyBasins.map((b) => (
            <button
              key={b.basin_id}
              type="button"
              onClick={() => setActiveBasinId(b.basin_id)}
              className="academic-btn-secondary"
            >
              Switch to {b.label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => void loadSampleById("temperate_daily")}
            className="academic-btn-primary"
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
        <div className="rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-3 text-xs text-stone-800">
          {error}
        </div>
      )}

      {/* Presets & Controls */}
      <section className="academic-card space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 pb-3">
          <div>
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Water-Use & Allocation Accounting
            </h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Daily mass-conserving balance across surface water, groundwater, reservoir storage, and delayed return flows.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded border border-stone-300 bg-white p-0.5">
              {(["priority", "lp"] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => {
                    setAllocation(mode);
                    if (result) void handleRun(mode);
                  }}
                  className={`rounded-sm px-3 py-1 text-xs font-medium transition ${
                    allocation === mode
                      ? "bg-stone-900 text-white"
                      : "text-stone-600 hover:text-stone-900"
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
              className="academic-btn-primary"
            >
              {running ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              Run Allocation
            </button>
          </div>
        </div>

        {/* Preset cards */}
        {presets.length > 0 && (
          <div className="grid grid-cols-1 gap-2.5 md:grid-cols-3">
            {presets.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => applyPreset(p)}
                className="rounded border border-stone-200 bg-[#fafaf8] p-3 text-left transition hover:border-stone-500 hover:bg-white"
              >
                <div className="font-serif text-xs font-semibold text-stone-900">{p.name}</div>
                <div className="mt-1 text-[11px] leading-relaxed text-stone-500">{p.description}</div>
              </button>
            ))}
          </div>
        )}

        {/* Hydro/Reservoir/GW controls */}
        <div className="grid grid-cols-2 gap-3 border-t border-stone-200 pt-4 md:grid-cols-4 xl:grid-cols-6">
          <label className="text-xs text-stone-600">
            Natural Model
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs"
            >
              {dailyModels.map((m) => (
                <option key={m.name} value={m.name}>
                  {m.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs text-stone-600">
            Env. Flow (m³/d)
            <input
              type="number"
              min={0}
              value={envFlow}
              onChange={(e) => setEnvFlow(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Pumping Cap (m³/d)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={pumpingCap}
              onChange={(e) => setPumpingCap(e.target.value)}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Baseflow Fraction
            <input
              type="number"
              min={0}
              max={1}
              step={0.05}
              value={baseflowFrac}
              onChange={(e) => setBaseflowFrac(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            GW Recession
            <input
              type="number"
              min={0}
              max={1}
              step={0.005}
              value={gwRecession}
              onChange={(e) => setGwRecession(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            GW Initial (m³)
            <input
              type="number"
              min={0}
              value={gwInit}
              onChange={(e) => setGwInit(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            GW Capacity (m³)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={gwCap}
              onChange={(e) => setGwCap(e.target.value)}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Reservoir Cap (m³)
            <input
              type="number"
              min={0}
              value={resCap}
              onChange={(e) => setResCap(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Reservoir Init (m³)
            <input
              type="number"
              min={0}
              max={resCap}
              value={resInit}
              onChange={(e) => setResInit(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Res. Release (m³/d)
            <input
              type="number"
              min={0}
              placeholder="Unlimited"
              value={resRelease}
              onChange={(e) => setResRelease(e.target.value)}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
          <label className="text-xs text-stone-600">
            Res. Evap (m³/d)
            <input
              type="number"
              min={0}
              value={resEvap}
              onChange={(e) => setResEvap(Number(e.target.value))}
              className="academic-input mt-1 w-full px-2 py-1.5 font-mono text-xs tabular-nums"
            />
          </label>
        </div>

        {/* Sector builder */}
        <div className="space-y-2 border-t border-stone-200 pt-4">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
              Demand Sectors ({sectors.length})
            </span>
            <button
              type="button"
              onClick={addSector}
              className="academic-btn-secondary px-2.5 py-1 text-[11px]"
            >
              <Plus className="h-3 w-3" />
              Add Sector
            </button>
          </div>
          <div className="space-y-2">
            {sectors.map((s, idx) => (
              <div
                key={idx}
                className="grid grid-cols-2 items-end gap-2 rounded border border-stone-200 bg-[#fafaf8] p-3 md:grid-cols-4 xl:grid-cols-8"
              >
                <label className="text-[11px] text-stone-600">
                  Name
                  <input
                    type="text"
                    value={s.name}
                    onChange={(e) => updateSector(idx, { name: e.target.value })}
                    className="academic-input mt-0.5 w-full px-2 py-1 text-xs"
                  />
                </label>
                <label className="text-[11px] text-stone-600">
                  Type
                  <select
                    value={s.sector_type}
                    onChange={(e) =>
                      updateSector(idx, {
                        sector_type: e.target.value as WaterUseSectorSpec["sector_type"],
                      })
                    }
                    className="academic-input mt-0.5 w-full px-2 py-1 text-xs"
                  >
                    <option value="domestic">Domestic</option>
                    <option value="irrigation">Irrigation</option>
                    <option value="industrial">Industrial</option>
                    <option value="custom">Custom</option>
                  </select>
                </label>
                <label className="text-[11px] text-stone-600">
                  Source
                  <select
                    value={s.source}
                    onChange={(e) =>
                      updateSector(idx, { source: e.target.value as WaterUseSectorSpec["source"] })
                    }
                    className="academic-input mt-0.5 w-full px-2 py-1 text-xs"
                  >
                    <option value="surface">Surface</option>
                    <option value="groundwater">Groundwater</option>
                    <option value="mixed">Mixed</option>
                  </select>
                </label>
                <label className="text-[11px] text-stone-600">
                  Priority (0=high)
                  <input
                    type="number"
                    min={0}
                    value={s.priority}
                    onChange={(e) => updateSector(idx, { priority: Number(e.target.value) })}
                    className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-[11px] text-stone-600">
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
                      className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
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
                      className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
                    />
                  ) : (
                    <input
                      type="number"
                      min={0}
                      value={s.demand_m3_day ?? 0}
                      onChange={(e) => updateSector(idx, { demand_m3_day: Number(e.target.value) })}
                      className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
                    />
                  )}
                </label>
                <label className="text-[11px] text-stone-600">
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
                    className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-[11px] text-stone-600">
                  Return Delay (d)
                  <input
                    type="number"
                    min={0}
                    value={s.return_delay_days}
                    onChange={(e) =>
                      updateSector(idx, { return_delay_days: Number(e.target.value) })
                    }
                    className="academic-input mt-0.5 w-full px-2 py-1 font-mono text-xs tabular-nums"
                  />
                </label>
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => setSectors((prev) => prev.filter((_, i) => i !== idx))}
                    className="rounded border border-stone-200 bg-white p-1.5 text-stone-400 hover:border-stone-400 hover:text-[#8b2e2e]"
                    title="Remove sector"
                    aria-label={`Remove ${s.name}`}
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
            <div className="rounded border border-stone-200 border-l-2 border-l-[#2f5d46] bg-white px-3 py-1.5 font-mono text-xs text-stone-700">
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
              className="academic-btn-secondary"
            >
              <Download className="h-3 w-3" />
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
            <figure className="academic-card p-4">
              <figcaption className="mb-2 text-xs text-stone-700">
                <span className="font-serif text-sm font-semibold text-stone-900">Figure 1.</span>{" "}
                Natural vs managed river outflow ({result.model})
              </figcaption>
              <EChart option={outflowOption} height={310} />
            </figure>
          )}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {storageOption && (
              <figure className="academic-card p-4">
                <figcaption className="mb-2 text-xs text-stone-700">
                  <span className="font-serif text-sm font-semibold text-stone-900">Figure 2.</span>{" "}
                  Storage trajectories
                </figcaption>
                <EChart option={storageOption} height={270} />
              </figure>
            )}
            {sectorOption && (
              <figure className="academic-card p-4">
                <figcaption className="mb-2 text-xs text-stone-700">
                  <span className="font-serif text-sm font-semibold text-stone-900">Figure 3.</span>{" "}
                  Sector supply vs unmet demand
                </figcaption>
                <EChart option={sectorOption} height={270} />
              </figure>
            )}
          </div>

          {result.sectors.length > 0 && (
            <div className="academic-card overflow-x-auto p-4">
              <h3 className="mb-3 font-serif text-sm font-semibold text-stone-900">
                Table 1. Sector Water Allocation Summary
              </h3>
              <table className="academic-table">
                <thead>
                  <tr>
                    <th className="py-2 pr-3">Sector</th>
                    <th className="py-2 pr-3">Requested</th>
                    <th className="py-2 pr-3">Surface</th>
                    <th className="py-2 pr-3">Groundwater</th>
                    <th className="py-2 pr-3">Unmet</th>
                    <th className="py-2">Fulfillment</th>
                  </tr>
                </thead>
                <tbody className="font-mono tabular-nums">
                  {result.sectors.map((s) => (
                    <tr key={s.name}>
                      <td className="py-2 pr-3 font-sans font-medium text-stone-800">{s.name}</td>
                      <td className="py-2 pr-3">{formatVolume(s.requested)}</td>
                      <td className="py-2 pr-3">{formatVolume(s.surface_withdrawal)}</td>
                      <td className="py-2 pr-3">{formatVolume(s.groundwater_withdrawal)}</td>
                      <td className={`py-2 pr-3 ${s.unmet > 0 ? "text-[#8b2e2e]" : "text-stone-500"}`}>
                        {formatVolume(s.unmet)}
                      </td>
                      <td className="py-2 font-semibold text-stone-900">
                        {s.fulfillment_pct.toFixed(1)}%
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
