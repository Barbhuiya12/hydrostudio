import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import type {
  BasinPayload,
  BasinSummary,
  ModelInfo,
  SampleInfo,
  SimulatorPrefill,
  TabId,
  Unit,
} from "../types";

interface WorkspaceContextValue {
  version: string;
  models: ModelInfo[];
  samples: SampleInfo[];
  basins: BasinSummary[];
  activeBasinId: string | null;
  activeBasin: BasinSummary | null;
  activeSeries: BasinPayload["series"] | null;
  unit: Unit;
  setUnit: (unit: Unit) => void;
  activeTab: TabId;
  setActiveTab: (tab: TabId) => void;
  loading: boolean;
  error: string | null;
  clearError: () => void;
  setActiveBasinId: (id: string | null) => void;
  loadSampleById: (sampleId: string) => Promise<BasinSummary>;
  registerBasinPayload: (payload: BasinPayload) => void;
  deleteBasinById: (basinId: string) => Promise<void>;
  refreshBasinSeries: (basinId: string, targetUnit?: Unit) => Promise<void>;
  simulatorPrefill: SimulatorPrefill | null;
  sendToSimulator: (prefill: SimulatorPrefill) => void;
  consumeSimulatorPrefill: () => void;
}

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [version, setVersion] = useState("1.0.0");
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [samples, setSamples] = useState<SampleInfo[]>([]);
  const [basins, setBasins] = useState<BasinSummary[]>([]);
  const [activeBasinId, setActiveBasinIdState] = useState<string | null>(null);
  const [activeSeries, setActiveSeries] = useState<BasinPayload["series"] | null>(null);
  const [unit, setUnitState] = useState<Unit>("m3/s");
  const [activeTab, setActiveTab] = useState<TabId>("data");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [simulatorPrefill, setSimulatorPrefill] = useState<SimulatorPrefill | null>(null);

  const activeBasin = basins.find((b) => b.basin_id === activeBasinId) || null;

  const refreshBasinSeries = useCallback(
    async (basinId: string, targetUnit?: Unit) => {
      const u = targetUnit ?? unit;
      try {
        const payload = await api.getBasin(basinId, u);
        setActiveSeries(payload.series);
        setBasins((prev) =>
          prev.some((b) => b.basin_id === payload.summary.basin_id)
            ? prev.map((b) => (b.basin_id === payload.summary.basin_id ? payload.summary : b))
            : [...prev, payload.summary]
        );
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      }
    },
    [unit]
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [health, modelList, sampleList, basinList] = await Promise.all([
          api.health(),
          api.listModels(false),
          api.listSamples(),
          api.listBasins(),
        ]);
        if (cancelled) return;
        setVersion(health.version);
        setModels(modelList);
        setSamples(sampleList);
        setBasins(basinList);
        if (basinList.length > 0) {
          setActiveBasinIdState(basinList[0].basin_id);
          const payload = await api.getBasin(basinList[0].basin_id, "m3/s");
          if (!cancelled) setActiveSeries(payload.series);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const setActiveBasinId = useCallback(
    (id: string | null) => {
      setActiveBasinIdState(id);
      if (id) {
        void refreshBasinSeries(id, unit);
      } else {
        setActiveSeries(null);
      }
    },
    [refreshBasinSeries, unit]
  );

  const setUnit = useCallback(
    (next: Unit) => {
      setUnitState(next);
      if (activeBasinId) {
        void refreshBasinSeries(activeBasinId, next);
      }
    },
    [activeBasinId, refreshBasinSeries]
  );

  const registerBasinPayload = useCallback(
    (payload: BasinPayload) => {
      setBasins((prev) => {
        const idx = prev.findIndex((b) => b.basin_id === payload.summary.basin_id);
        if (idx >= 0) {
          const copy = [...prev];
          copy[idx] = payload.summary;
          return copy;
        }
        return [...prev, payload.summary];
      });
      setActiveBasinIdState(payload.summary.basin_id);
      if (payload.series.unit === unit) {
        setActiveSeries(payload.series);
      } else {
        void refreshBasinSeries(payload.summary.basin_id, unit);
      }
    },
    [refreshBasinSeries, unit]
  );

  const loadSampleById = useCallback(
    async (sampleId: string) => {
      setError(null);
      const payload = await api.loadSample(sampleId);
      registerBasinPayload(payload);
      return payload.summary;
    },
    [registerBasinPayload]
  );

  const deleteBasinById = useCallback(
    async (basinId: string) => {
      await api.deleteBasin(basinId);
      setBasins((prev) => {
        const next = prev.filter((b) => b.basin_id !== basinId);
        if (activeBasinId === basinId) {
          const replacement = next[0]?.basin_id ?? null;
          setActiveBasinIdState(replacement);
          if (replacement) {
            void refreshBasinSeries(replacement, unit);
          } else {
            setActiveSeries(null);
          }
        }
        return next;
      });
    },
    [activeBasinId, refreshBasinSeries, unit]
  );

  const sendToSimulator = useCallback((prefill: SimulatorPrefill) => {
    setSimulatorPrefill(prefill);
    setActiveBasinIdState(prefill.basinId);
    setActiveTab("simulator");
  }, []);

  const consumeSimulatorPrefill = useCallback(() => {
    setSimulatorPrefill(null);
  }, []);

  return (
    <WorkspaceContext.Provider
      value={{
        version,
        models,
        samples,
        basins,
        activeBasinId,
        activeBasin,
        activeSeries,
        unit,
        setUnit,
        activeTab,
        setActiveTab,
        loading,
        error,
        clearError: () => setError(null),
        setActiveBasinId,
        loadSampleById,
        registerBasinPayload,
        deleteBasinById,
        refreshBasinSeries,
        simulatorPrefill,
        sendToSimulator,
        consumeSimulatorPrefill,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used within WorkspaceProvider");
  return ctx;
}
