import React, { useMemo, useRef, useState } from "react";
import {
  CloudRain,
  Database,
  FileSpreadsheet,
  Loader2,
  MapPin,
  Snowflake,
  Thermometer,
  Trash2,
  Upload,
  CheckCircle2,
  Calendar,
} from "lucide-react";
import { api } from "../api/client";
import { EChart } from "../components/EChart";
import { MetricBadge } from "../components/MetricBadge";
import { useWorkspace } from "../context/WorkspaceContext";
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
          itemStyle: { color: "#0284c7" },
          barMaxWidth: 5,
        },
        {
          name: "PET (mm)",
          type: "line",
          xAxisIndex: 1,
          yAxisIndex: 2,
          data: activeSeries.pet,
          showSymbol: false,
          lineStyle: { width: 1.3, color: "#f59e0b", type: "dashed" },
          itemStyle: { color: "#f59e0b" },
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
                lineStyle: { width: 1.6, color: "#0e7490" },
                areaStyle: { color: "rgba(14,116,144,0.08)" },
                itemStyle: { color: "#0e7490" },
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
                lineStyle: { width: 1.3, color: "#ef4444" },
                itemStyle: { color: "#ef4444" },
              },
            ]
          : []),
      ],
    };
  }, [activeSeries, activeBasin, unit]);

  return (
    <div className="space-y-6">
      {localError && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {localError}
        </div>
      )}

      {/* Sample Catchments */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Built-in Sample Catchments</h2>
            <p className="text-sm text-slate-500">
              Load ready-to-run catchments covering daily, alpine snow, monthly, and annual timesteps in one click.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {samples.map((sample) => {
            const isLoaded = basins.some((b) => b.basin_id === sample.id);
            const isSnow = sample.id.includes("alpine");
            return (
              <div
                key={sample.id}
                className={`flex flex-col justify-between rounded-2xl border bg-white p-4 shadow-sm transition hover:shadow-md ${
                  activeBasin?.basin_id === sample.id
                    ? "border-hydro-500 ring-1 ring-hydro-500/30"
                    : "border-slate-200"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 rounded-full bg-hydro-50 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-hydro-700">
                      <Calendar className="h-3 w-3" />
                      {sample.timestep}
                    </span>
                    {isSnow && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-0.5 text-[11px] font-semibold text-sky-700">
                        <Snowflake className="h-3 w-3" />
                        Snow
                      </span>
                    )}
                    {isLoaded && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                        <CheckCircle2 className="h-3 w-3" />
                        Loaded
                      </span>
                    )}
                  </div>
                  <h3 className="mt-2.5 text-sm font-semibold text-slate-900">{sample.name}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-500">
                    {sample.description}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-slate-500 tabular-nums">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3 w-3" /> {sample.area_km2} km²
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Database className="h-3 w-3" /> {sample.n_steps} steps
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Thermometer className="h-3 w-3" /> Temp
                    </span>
                  </div>
                  <div className="mt-2.5 flex flex-wrap gap-1">
                    {sample.recommended_models.slice(0, 4).map((m) => (
                      <span
                        key={m}
                        className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600"
                      >
                        {m}
                      </span>
                    ))}
                    {sample.recommended_models.length > 4 && (
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500">
                        +{sample.recommended_models.length - 4}
                      </span>
                    )}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleLoadSample(sample.id)}
                  disabled={loadingSample === sample.id}
                  className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-hydro-700 px-3 py-2 text-xs font-semibold text-white transition hover:bg-hydro-800 disabled:opacity-60"
                >
                  {loadingSample === sample.id ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <CloudRain className="h-3.5 w-3.5" />
                  )}
                  {isLoaded ? "Activate Sample" : "Load Sample"}
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* CSV Upload & Column Mapper */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Upload Custom CSV Forcings</h2>
            <p className="text-xs text-slate-500">
              Preview columns, map date/P/PET/Qobs/temperature headers, and declare discharge units explicitly.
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
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-60"
          >
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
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
            className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-200 bg-slate-50/70 px-6 py-8 text-center transition hover:border-hydro-400 hover:bg-hydro-50/40"
          >
            <FileSpreadsheet className="h-8 w-8 text-slate-400" />
            <p className="mt-2 text-sm font-medium text-slate-700">
              Drop a CSV file here, or click to browse
            </p>
            <p className="mt-0.5 text-xs text-slate-400">
              Requires contiguous date, precipitation, and PET columns. Observed discharge & temperature are optional.
            </p>
          </div>
        )}

        {uploadPreview && (
          <div className="mt-5 space-y-5 border-t border-slate-100 pt-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-800">
                <FileSpreadsheet className="h-4 w-4 text-hydro-700" />
                <span>{uploadPreview.filename}</span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-500">
                  {uploadPreview.row_count} rows · {uploadPreview.columns.length} columns
                </span>
              </div>
              <button
                type="button"
                onClick={() => setUploadPreview(null)}
                className="text-xs font-medium text-slate-500 hover:text-slate-700"
              >
                Cancel
              </button>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {/* Metadata inputs */}
              <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                <label className="text-xs font-medium text-slate-600">
                  Basin ID
                  <input
                    type="text"
                    value={basinId}
                    onChange={(e) => setBasinId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Display Label
                  <input
                    type="text"
                    value={label}
                    onChange={(e) => setLabel(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Catchment Area (km²)
                  <input
                    type="number"
                    min="0.01"
                    step="any"
                    value={areaKm2}
                    onChange={(e) => setAreaKm2(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Latitude (°)
                  <input
                    type="number"
                    min="-90"
                    max="90"
                    step="any"
                    value={latitude}
                    onChange={(e) => setLatitude(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  />
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Time Step
                  <select
                    value={timestep}
                    onChange={(e) => setTimestep(e.target.value as "daily" | "monthly" | "annual")}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  >
                    <option value="daily">Daily</option>
                    <option value="monthly">Monthly</option>
                    <option value="annual">Annual</option>
                  </select>
                </label>
                <label className="text-xs font-medium text-slate-600">
                  Qobs Input Unit
                  <select
                    value={qUnit}
                    onChange={(e) => setQUnit(e.target.value as "mm" | "m3/s")}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                  >
                    <option value="m3/s">m³/s (cumecs)</option>
                    <option value="mm">mm / time step</option>
                  </select>
                </label>
              </div>

              {/* Column mapping */}
              <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Column Mapping
                </div>
                {CANONICAL_FIELDS.map((field) => (
                  <div key={field.key} className="flex items-center justify-between gap-3">
                    <span className="text-xs font-medium text-slate-700">
                      {field.label}
                      {field.required && <span className="ml-1 text-rose-500">*</span>}
                    </span>
                    <select
                      value={mapping[field.key] ?? ""}
                      onChange={(e) =>
                        setMapping((prev) => ({
                          ...prev,
                          [field.key]: e.target.value || null,
                        }))
                      }
                      className="w-48 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-900"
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

            {/* Preview table */}
            <div className="overflow-x-auto rounded-xl border border-slate-200">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-slate-50">
                  <tr>
                    {uploadPreview.columns.map((col) => (
                      <th key={col} className="whitespace-nowrap px-3 py-2 text-left font-semibold text-slate-600">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {uploadPreview.preview_rows.map((row, idx) => (
                    <tr key={idx}>
                      {uploadPreview.columns.map((col) => (
                        <td key={col} className="whitespace-nowrap px-3 py-1.5 font-mono text-[11px] text-slate-700">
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
                className="inline-flex items-center gap-2 rounded-xl bg-hydro-700 px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-hydro-800 disabled:opacity-60"
              >
                {importing && <Loader2 className="h-4 w-4 animate-spin" />}
                Import Catchment
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Loaded Catchments & Forcing Explorer */}
      {basins.length > 0 && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold text-slate-900">Loaded Catchments</h2>
            {activeBasin && (
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setActiveTab("simulator")}
                  className="rounded-lg bg-hydro-50 px-3 py-1.5 text-xs font-semibold text-hydro-700 hover:bg-hydro-100"
                >
                  Open in Simulator →
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab("calibration")}
                  className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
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
                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
                  activeBasin?.basin_id === b.basin_id
                    ? "border-hydro-500 bg-hydro-50 text-hydro-800"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <button type="button" onClick={() => setActiveBasinId(b.basin_id)} className="text-left">
                  <span className="font-semibold">{b.label}</span>
                  <span className="ml-1.5 opacity-60">({b.timestep})</span>
                </button>
                <button
                  type="button"
                  onClick={() => void deleteBasinById(b.basin_id)}
                  className="rounded p-0.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  title="Remove catchment"
                >
                  <Trash2 className="h-3.5 w-3.5" />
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
                  subtitle={`${activeBasin.date_start} → ${activeBasin.date_end}`}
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
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-slate-900">
                        Forcing Explorer — {activeBasin.label}
                      </h3>
                      <p className="text-xs text-slate-500">
                        Compatible models: {activeBasin.compatible_models.join(", ")}
                      </p>
                    </div>
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600">
                      Scroll or drag slider to zoom
                    </span>
                  </div>
                  <EChart option={forcingOption} height={activeSeries?.temperature ? 460 : 380} />
                </div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
