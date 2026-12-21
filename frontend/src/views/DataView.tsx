import { useMemo, useRef, useState } from "react";
import { FileSpreadsheet, Loader2, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
import { CHART_COLORS } from "../utils/chartTheme";
import type { UploadPreview } from "../types";

const CANONICAL_FIELDS = [
  { key: "date", label: "Date / Time", required: true },
  { key: "precipitation", label: "Precipitation (mm/step)", required: true },
  { key: "pet", label: "PET (mm/step)", required: true },
  { key: "qobs", label: "Observed Discharge (Qobs)", required: false },
  { key: "temperature", label: "Temperature (°C)", required: false },
] as const;

export function DataView() {
  const {
    samples,
    basins,
    activeBasin,
    activeSeries,
    unit,
    loadSampleById,
    registerBasinPayload,
    setActiveBasinId,
    deleteBasinById,
    setActiveTab,
  } = useWorkspace();

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [uploadPreview, setUploadPreview] = useState<UploadPreview | null>(null);
  const [uploading, setUploading] = useState(false);
  const [importing, setImporting] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [showAllCompat, setShowAllCompat] = useState(false);

  // Import form state
  const [mapping, setMapping] = useState<Record<string, string | null>>({});
  const [basinId, setBasinId] = useState("");
  const [label, setLabel] = useState("");
  const [areaKm2, setAreaKm2] = useState("150");
  const [latitude, setLatitude] = useState("45.0");
  const [timestep, setTimestep] = useState<"daily" | "monthly" | "annual">("daily");
  const [qUnit, setQUnit] = useState<"mm" | "m3/s">("m3/s");

  const handleLoadSample = async (sampleId: string) => {
    setLocalError(null);
    setLoadingSample(sampleId);
    try {
      await loadSampleById(sampleId);
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingSample(null);
    }
  };

  const handleFileSelected = async (file: File | undefined) => {
    if (!file) return;
    setLocalError(null);
    setUploading(true);
    try {
      const preview = await api.uploadPreview(file);
      setUploadPreview(preview);
      setMapping(preview.suggested_mapping);
      setTimestep(preview.suggested_timestep);
      const cleanName = preview.filename.replace(/\.csv$/i, "").replace(/[^a-zA-Z0-9_-]/g, "_");
      setBasinId(cleanName || "custom_basin");
      setLabel(preview.filename.replace(/\.csv$/i, ""));
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : String(err));
    } finally {
      setUploading(false);
    }
  };

  const handleImport = async () => {
    if (!uploadPreview) return;
    setLocalError(null);
    setImporting(true);
    try {
      const payload = await api.importCsv({
        upload_id: uploadPreview.upload_id,
        basin_id: basinId.trim() || "custom_basin",
        label: label.trim() || undefined,
        area_km2: Number(areaKm2),
        latitude: Number(latitude),
        timestep,
        q_unit: qUnit,
        columns: mapping,
      });
      registerBasinPayload(payload);
      setUploadPreview(null);
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : String(err));
    } finally {
      setImporting(false);
    }
  };

  const forcingOption = useMemo(() => {
    if (!activeSeries || !activeBasin) return null;
    const maxP = Math.max(
      1,
      ...activeSeries.precipitation.map((v) => (typeof v === "number" ? v : 0))
    );
    const hasTemp = activeSeries.temperature !== null;
    return {
      animation: false,
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "cross" },
      },
      legend: {
        top: 0,
        data: [
          "Precipitation (mm)",
          "PET (mm)",
          ...(activeSeries.qobs ? [`Qobs (${unit})`] : []),
          ...(hasTemp ? ["Temperature (°C)"] : []),
        ],
      },
      axisPointer: { link: [{ xAxisIndex: "all" }] },
      grid: hasTemp
        ? [
            { left: 60, right: 60, top: 38, height: "16%" },
            { left: 60, right: 60, top: "30%", height: "34%" },
            { left: 60, right: 60, top: "71%", height: "16%" },
          ]
        : [
            { left: 60, right: 60, top: 38, height: "22%" },
            { left: 60, right: 60, top: "36%", height: "48%" },
          ],
      xAxis: hasTemp
        ? [
            { type: "category", data: activeSeries.dates, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false } },
            { type: "category", data: activeSeries.dates, gridIndex: 1, axisLabel: { show: false }, axisTick: { show: false } },
            { type: "category", data: activeSeries.dates, gridIndex: 2 },
          ]
        : [
            { type: "category", data: activeSeries.dates, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false } },
            { type: "category", data: activeSeries.dates, gridIndex: 1 },
          ],
      yAxis: hasTemp
        ? [
            { type: "value", name: "P (mm)", gridIndex: 0, inverse: true, max: Math.ceil(maxP * 1.15), nameLocation: "start", splitNumber: 2 },
            { type: "value", name: `Q (${unit})`, gridIndex: 1 },
            { type: "value", name: "PET (mm)", gridIndex: 1, position: "right", splitLine: { show: false } },
            { type: "value", name: "Temp (°C)", gridIndex: 2, splitNumber: 3 },
          ]
        : [
            { type: "value", name: "P (mm)", gridIndex: 0, inverse: true, max: Math.ceil(maxP * 1.15), nameLocation: "start", splitNumber: 2 },
            { type: "value", name: `Q (${unit})`, gridIndex: 1 },
            { type: "value", name: "PET (mm)", gridIndex: 1, position: "right", splitLine: { show: false } },
          ],
      dataZoom: [
        { type: "inside", xAxisIndex: hasTemp ? [0, 1, 2] : [0, 1] },
        { type: "slider", xAxisIndex: hasTemp ? [0, 1, 2] : [0, 1], bottom: 4, height: 18 },
      ],
      series: [
        {
          name: "Precipitation (mm)",
          type: "bar",
          xAxisIndex: 0,
          yAxisIndex: 0,
          data: activeSeries.precipitation,
          itemStyle: { color: CHART_COLORS.precip },
          barMaxWidth: 4,
        },
        {
          name: "PET (mm)",
          type: "line",
          xAxisIndex: 1,
          yAxisIndex: 2,
          data: activeSeries.pet,
          showSymbol: false,
          lineStyle: { width: 1.2, color: CHART_COLORS.pet, type: "dashed" },
          itemStyle: { color: CHART_COLORS.pet },
        },
        ...(activeSeries.qobs
          ? [
              {
                name: `Qobs (${unit})`,
                type: "line",
                xAxisIndex: 1,
                yAxisIndex: 1,
                data: activeSeries.qobs,
                showSymbol: false,
                lineStyle: { width: 1.5, color: CHART_COLORS.simulated },
                areaStyle: { color: CHART_COLORS.simulatedArea },
                itemStyle: { color: CHART_COLORS.simulated },
              },
            ]
          : []),
        ...(hasTemp
          ? [
              {
                name: "Temperature (°C)",
                type: "line",
                xAxisIndex: 2,
                yAxisIndex: 3,
                data: activeSeries.temperature,
                showSymbol: false,
                lineStyle: { width: 1.2, color: CHART_COLORS.temperature },
                itemStyle: { color: CHART_COLORS.temperature },
              },
            ]
          : []),
      ],
    };
  }, [activeSeries, activeBasin, unit]);

  const compatSummary = useMemo(() => {
    if (!activeBasin) return "";
    const list = activeBasin.compatible_models;
    if (showAllCompat || list.length <= 14) return list.join(", ");
    return `${list.slice(0, 14).join(", ")} (+${list.length - 14} more)`;
  }, [activeBasin, showAllCompat]);

  return (
    <div className="space-y-7">
      {localError && (
        <div className="rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-3 text-xs text-stone-800">
          {localError}
        </div>
      )}

      {/* Sample Catchments */}
      <section className="space-y-3">
        <div className="border-b border-stone-200 pb-2">
          <h2 className="font-serif text-base font-semibold text-stone-900">
            Reference Sample Catchments
          </h2>
          <p className="mt-0.5 text-xs text-stone-500">
            Curated synthetic datasets spanning daily temperate, daily alpine snow, monthly, and annual time steps.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {samples.map((sample) => {
            const isLoaded = basins.some((b) => b.basin_id === sample.id);
            const isActive = activeBasin?.basin_id === sample.id;
            const isSnow = sample.id.includes("alpine");
            return (
              <div
                key={sample.id}
                className={`flex flex-col justify-between rounded border bg-white p-4 transition ${
                  isActive ? "border-stone-900" : "border-stone-200 hover:border-stone-400"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider">
                    <span className="border border-stone-300 px-1.5 py-0.5 text-stone-700">
                      {sample.timestep}
                    </span>
                    {isSnow && (
                      <span className="border border-stone-300 px-1.5 py-0.5 text-stone-600">
                        Snow
                      </span>
                    )}
                    {isLoaded && (
                      <span className="ml-auto text-[#2f5d46]">● Loaded</span>
                    )}
                  </div>
                  <h3 className="mt-2.5 font-serif text-sm font-semibold text-stone-900">
                    {sample.name}
                  </h3>
                  <p className="mt-1 text-xs leading-relaxed text-stone-600">
                    {sample.description}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1 border-t border-stone-100 pt-2.5 font-mono text-[11px] text-stone-500 tabular-nums">
                    <span>{sample.area_km2} km²</span>
                    <span>{sample.n_steps} steps</span>
                    <span>Temp</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {sample.recommended_models.slice(0, 4).map((m) => (
                      <span
                        key={m}
                        className="rounded-sm bg-stone-100 px-1.5 py-0.5 font-mono text-[10px] text-stone-700"
                      >
                        {m}
                      </span>
                    ))}
                    {sample.recommended_models.length > 4 && (
                      <span className="px-1 py-0.5 font-mono text-[10px] text-stone-500">
                        +{sample.recommended_models.length - 4}
                      </span>
                    )}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleLoadSample(sample.id)}
                  disabled={loadingSample === sample.id}
                  className={`mt-4 inline-flex w-full items-center justify-center gap-2 rounded px-3 py-1.5 text-xs font-medium transition disabled:opacity-50 ${
                    isActive
                      ? "bg-stone-900 text-white hover:bg-stone-800"
                      : "border border-stone-300 bg-white text-stone-800 hover:bg-stone-50"
                  }`}
                >
                  {loadingSample === sample.id && <Loader2 className="h-3 w-3 animate-spin" />}
                  {isActive ? "Active Catchment" : isLoaded ? "Activate Sample" : "Load Sample"}
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* CSV Upload & Column Mapper */}
      <section className="academic-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 pb-3">
          <div>
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Import Custom CSV Forcings
            </h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Map date, precipitation, PET, observed discharge, and temperature columns, and declare discharge units explicitly.
            </p>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={(e) => void handleFileSelected(e.target.files?.[0])}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="academic-btn-secondary"
          >
            {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
            Select CSV File
          </button>
        </div>

        {!uploadPreview && (
          <div
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              void handleFileSelected(e.dataTransfer.files?.[0]);
            }}
            className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded border border-dashed border-stone-300 bg-[#fafaf8] px-6 py-8 text-center transition hover:border-stone-500"
          >
            <FileSpreadsheet className="h-6 w-6 text-stone-400" strokeWidth={1.5} />
            <p className="mt-2 text-xs font-medium text-stone-700">
              Drop a CSV file here, or click to browse
            </p>
            <p className="mt-0.5 text-[11px] text-stone-500">
              Requires contiguous date, precipitation, and PET columns. Observed discharge & temperature are optional.
            </p>
          </div>
        )}

        {uploadPreview && (
          <div className="mt-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-medium text-stone-800">
                <FileSpreadsheet className="h-4 w-4 text-stone-600" strokeWidth={1.6} />
                <span className="font-mono">{uploadPreview.filename}</span>
                <span className="font-mono text-[11px] text-stone-500">
                  ({uploadPreview.row_count} rows · {uploadPreview.columns.length} columns)
                </span>
              </div>
              <button
                type="button"
                onClick={() => setUploadPreview(null)}
                className="text-xs text-stone-500 underline-offset-2 hover:text-stone-900 hover:underline"
              >
                Cancel
              </button>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="grid grid-cols-2 gap-3 rounded border border-stone-200 bg-[#fafaf8] p-4">
                <label className="text-xs font-medium text-stone-600">
                  Basin ID
                  <input
                    type="text"
                    value={basinId}
                    onChange={(e) => setBasinId(e.target.value)}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs"
                  />
                </label>
                <label className="text-xs font-medium text-stone-600">
                  Display Label
                  <input
                    type="text"
                    value={label}
                    onChange={(e) => setLabel(e.target.value)}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 text-xs"
                  />
                </label>
                <label className="text-xs font-medium text-stone-600">
                  Catchment Area (km²)
                  <input
                    type="number"
                    min="0.01"
                    step="any"
                    value={areaKm2}
                    onChange={(e) => setAreaKm2(e.target.value)}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-xs font-medium text-stone-600">
                  Latitude (°)
                  <input
                    type="number"
                    min="-90"
                    max="90"
                    step="any"
                    value={latitude}
                    onChange={(e) => setLatitude(e.target.value)}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 font-mono text-xs tabular-nums"
                  />
                </label>
                <label className="text-xs font-medium text-stone-600">
                  Time Step
                  <select
                    value={timestep}
                    onChange={(e) => setTimestep(e.target.value as "daily" | "monthly" | "annual")}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 text-xs"
                  >
                    <option value="daily">Daily</option>
                    <option value="monthly">Monthly</option>
                    <option value="annual">Annual</option>
                  </select>
                </label>
                <label className="text-xs font-medium text-stone-600">
                  Qobs Input Unit
                  <select
                    value={qUnit}
                    onChange={(e) => setQUnit(e.target.value as "mm" | "m3/s")}
                    className="academic-input mt-1 w-full px-2.5 py-1.5 text-xs"
                  >
                    <option value="m3/s">m³/s (cumecs)</option>
                    <option value="mm">mm / time step</option>
                  </select>
                </label>
              </div>

              <div className="space-y-2.5 rounded border border-stone-200 bg-[#fafaf8] p-4">
                <div className="text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
                  Column Mapping
                </div>
                {CANONICAL_FIELDS.map((field) => (
                  <div key={field.key} className="flex items-center justify-between gap-3">
                    <span className="text-xs text-stone-700">
                      {field.label}
                      {field.required && <span className="ml-1 text-[#8b2e2e]">*</span>}
                    </span>
                    <select
                      value={mapping[field.key] ?? ""}
                      onChange={(e) =>
                        setMapping((prev) => ({
                          ...prev,
                          [field.key]: e.target.value || null,
                        }))
                      }
                      className="academic-input w-48 px-2 py-1 font-mono text-xs"
                    >
                      <option value="">{field.required ? "— Select column —" : "— None —"}</option>
                      {uploadPreview.columns.map((col) => (
                        <option key={col} value={col}>
                          {col}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="academic-table">
                <thead>
                  <tr>
                    {uploadPreview.columns.map((col) => (
                      <th key={col} className="whitespace-nowrap px-3 py-2 font-mono font-medium">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {uploadPreview.preview_rows.map((row, idx) => (
                    <tr key={idx}>
                      {uploadPreview.columns.map((col) => (
                        <td key={col} className="whitespace-nowrap px-3 py-1.5 font-mono text-[11px] text-stone-700">
                          {row[col] === null || row[col] === undefined ? "—" : String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={handleImport}
                disabled={importing}
                className="academic-btn-primary"
              >
                {importing && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                Import Catchment
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Loaded Catchments & Forcing Explorer */}
      {basins.length > 0 && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 pb-2">
            <h2 className="font-serif text-base font-semibold text-stone-900">
              Loaded Catchments
            </h2>
            {activeBasin && (
              <div className="flex gap-3 text-xs">
                <button
                  type="button"
                  onClick={() => setActiveTab("simulator")}
                  className="font-medium text-hydro-700 underline-offset-2 hover:underline"
                >
                  Open in Model Explorer →
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab("calibration")}
                  className="font-medium text-stone-600 underline-offset-2 hover:text-stone-900 hover:underline"
                >
                  Calibrate →
                </button>
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            {basins.map((b) => (
              <div
                key={b.basin_id}
                className={`inline-flex items-center gap-2 rounded border px-3 py-1.5 text-xs transition ${
                  activeBasin?.basin_id === b.basin_id
                    ? "border-stone-900 bg-white text-stone-900"
                    : "border-stone-200 bg-white text-stone-600 hover:border-stone-400"
                }`}
              >
                <button type="button" onClick={() => setActiveBasinId(b.basin_id)} className="text-left">
                  <span className="font-medium">{b.label}</span>
                  <span className="ml-1.5 font-mono text-[10px] text-stone-500">({b.timestep})</span>
                </button>
                <button
                  type="button"
                  onClick={() => void deleteBasinById(b.basin_id)}
                  className="text-stone-400 hover:text-[#8b2e2e]"
                  title="Remove catchment"
                  aria-label={`Remove ${b.label}`}
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>

          {activeBasin && (
            <>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
                <MetricBadge label="Area" value={activeBasin.area_km2} digits={1} unit="km²" />
                <MetricBadge
                  label="Record Length"
                  value={activeBasin.n_steps}
                  digits={0}
                  unit="steps"
                  subtitle={`${activeBasin.date_start} – ${activeBasin.date_end}`}
                />
                <MetricBadge
                  label="Mean Precip"
                  value={activeBasin.mean_precipitation}
                  digits={2}
                  unit="mm"
                />
                <MetricBadge label="Mean PET" value={activeBasin.mean_pet} digits={2} unit="mm" />
                <MetricBadge
                  label="Mean Qobs"
                  value={unit === "m3/s" ? activeBasin.mean_qobs_m3s : activeBasin.mean_qobs_mm}
                  digits={2}
                  unit={unit}
                  subtitle={
                    activeBasin.missing_qobs_count > 0
                      ? `${activeBasin.missing_qobs_count} missing`
                      : undefined
                  }
                />
                <MetricBadge
                  label="Runoff Ratio"
                  value={activeBasin.runoff_ratio}
                  digits={3}
                  subtitle="Q / P"
                />
              </div>

              {forcingOption && (
                <figure className="academic-card p-5">
                  <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
                    <figcaption className="text-xs text-stone-700">
                      <span className="font-serif text-sm font-semibold text-stone-900">
                        Figure 1.
                      </span>{" "}
                      Hydrometeorological forcing series — {activeBasin.label}
                    </figcaption>
                    <span className="text-[11px] text-stone-400">
                      Scroll or drag slider to zoom
                    </span>
                  </div>
                  <EChart option={forcingOption} height={activeSeries?.temperature ? 460 : 380} />
                  <div className="mt-2 border-t border-stone-100 pt-2 text-[11px] leading-relaxed text-stone-500">
                    <span className="font-medium text-stone-600">
                      Compatible models ({activeBasin.compatible_models.length}):
                    </span>{" "}
                    <span className="font-mono text-[10px]">{compatSummary}</span>
                    {activeBasin.compatible_models.length > 14 && (
                      <button
                        type="button"
                        onClick={() => setShowAllCompat((v) => !v)}
                        className="ml-2 text-hydro-700 underline-offset-2 hover:underline"
                      >
                        {showAllCompat ? "Show less" : "Show all"}
                      </button>
                    )}
                  </div>
                </figure>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
