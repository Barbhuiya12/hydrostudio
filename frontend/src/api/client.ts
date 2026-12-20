import type {
  BasinPayload,
  BasinSummary,
  HealthInfo,
  JobResponse,
  ModelInfo,
  SampleInfo,
  SimulateResponse,
  Unit,
  UploadPreview,
  WaterUsePreset,
  WaterUseResultPayload,
  WaterUseSectorSpec,
} from "../types";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  health: () => requestJson<HealthInfo>("/api/health"),

  listModels: (includeOptional = false) =>
    requestJson<ModelInfo[]>(`/api/models?include_optional=${includeOptional}`),

  listSamples: () => requestJson<SampleInfo[]>("/api/samples"),

  loadSample: (sampleId: string) =>
    requestJson<BasinPayload>("/api/samples/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sample_id: sampleId }),
    }),

  listBasins: () => requestJson<BasinSummary[]>("/api/basins"),

  getBasin: (basinId: string, unit: Unit = "mm") =>
    requestJson<BasinPayload>(
      `/api/basins/${encodeURIComponent(basinId)}?unit=${encodeURIComponent(unit)}`
    ),

  deleteBasin: (basinId: string) =>
    requestJson<{ deleted: string }>(`/api/basins/${encodeURIComponent(basinId)}`, {
      method: "DELETE",
    }),

  uploadPreview: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return requestJson<UploadPreview>("/api/basins/upload-preview", {
      method: "POST",
      body: form,
    });
  },

  importCsv: (payload: {
    upload_id: string;
    basin_id: string;
    label?: string;
    area_km2: number;
    latitude: number;
    timestep: "daily" | "monthly" | "annual";
    q_unit: Unit;
    columns: Record<string, string | null>;
  }) =>
    requestJson<BasinPayload>("/api/basins/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  simulate: (payload: {
    basin_id: string;
    model: string;
    parameters?: Record<string, number>;
    warmup: number;
    unit: Unit;
  }) =>
    requestJson<SimulateResponse>("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  downloadSimulationCsv: async (payload: {
    basin_id: string;
    model: string;
    parameters?: Record<string, number>;
    warmup: number;
    unit: Unit;
  }) => {
    const res = await fetch("/api/simulate/export-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    const blob = await res.blob();
    triggerBlobDownload(blob, `hydrostudio-${payload.basin_id}-${payload.model}-sim.csv`);
  },

  startCalibration: (payload: Record<string, unknown>) =>
    requestJson<{ job_id: string; status: string }>("/api/calibrate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  startCompare: (payload: Record<string, unknown>) =>
    requestJson<{ job_id: string; status: string }>("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  startSensitivity: (payload: Record<string, unknown>) =>
    requestJson<{ job_id: string; status: string }>("/api/sensitivity", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getJob: <T = unknown>(jobId: string) =>
    requestJson<JobResponse<T>>(`/api/jobs/${encodeURIComponent(jobId)}`),

  downloadCalibrationZip: async (jobId: string, filename?: string) => {
    const res = await fetch(`/api/calibrations/${encodeURIComponent(jobId)}/export-zip`);
    if (!res.ok) throw new Error(`ZIP export failed (${res.status})`);
    const blob = await res.blob();
    triggerBlobDownload(blob, filename || `hydrostudio-${jobId.slice(0, 8)}-report.zip`);
  },

  getWaterUsePresets: (basinId?: string) =>
    requestJson<WaterUsePreset[]>(
      basinId
        ? `/api/water-use/presets?basin_id=${encodeURIComponent(basinId)}`
        : "/api/water-use/presets"
    ),

  simulateWaterUse: (payload: {
    basin_id: string;
    model: string;
    parameters?: Record<string, number>;
    allocation: "priority" | "lp";
    environmental_flow: number;
    pumping_capacity: number | null;
    external_recharge: number;
    baseflow_fraction: number;
    groundwater_recession: number;
    groundwater_initial: number;
    groundwater_capacity: number | null;
    reservoir_capacity: number;
    reservoir_initial: number;
    reservoir_release: number | null;
    reservoir_evaporation: number;
    sectors: WaterUseSectorSpec[];
    max_days?: number | null;
  }) =>
    requestJson<WaterUseResultPayload>("/api/water-use/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  downloadWaterUseCsv: async (payload: Record<string, unknown>, filename?: string) => {
    const res = await fetch("/api/water-use/export-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`CSV export failed (${res.status})`);
    const blob = await res.blob();
    triggerBlobDownload(blob, filename || "hydrostudio-water-balance.csv");
  },
};

export function downloadCsvText(filename: string, csv: string) {
  triggerBlobDownload(new Blob([csv], { type: "text/csv;charset=utf-8;" }), filename);
}
