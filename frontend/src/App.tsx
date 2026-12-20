import React from "react";
import {
  Activity,
  BarChart3,
  Database,
  Droplets,
  SlidersHorizontal,
  Target,
  Trophy,
  X,
} from "lucide-react";
import { WorkspaceProvider, useWorkspace } from "./context/WorkspaceContext";
import { ArenaView } from "./views/ArenaView";
import { CalibrationView } from "./views/CalibrationView";
import { DataView } from "./views/DataView";
import { SensitivityView } from "./views/SensitivityView";
import { SimulatorView } from "./views/SimulatorView";
import { WaterUseView } from "./views/WaterUseView";
import type { TabId } from "./types";

const NAV_ITEMS: Array<{ id: TabId; label: string; icon: React.ComponentType<{ className?: string }>; desc: string }> = [
  { id: "data", label: "Data & Catchments", icon: Database, desc: "Samples, CSV upload & forcings" },
  { id: "simulator", label: "Model Explorer", icon: SlidersHorizontal, desc: "Live sliders & diagnostics" },
  { id: "calibration", label: "Calibration Studio", icon: Target, desc: "DE, LHS & multi-start" },
  { id: "arena", label: "Model Arena", icon: Trophy, desc: "Multi-basin comparison" },
  { id: "sensitivity", label: "Sensitivity Lab", icon: Activity, desc: "Morris & Sobol indices" },
  { id: "water-use", label: "Water-Use Lab", icon: Droplets, desc: "Priority & LP allocation" },
];

function Shell() {
  const {
    version,
    basins,
    activeBasinId,
    activeBasin,
    setActiveBasinId,
    unit,
    setUnit,
    activeTab,
    setActiveTab,
    error,
    clearError,
    loadSampleById,
  } = useWorkspace();

  const currentNav = NAV_ITEMS.find((n) => n.id === activeTab)!;

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex items-center gap-3 border-b border-slate-100 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-hydro-800 text-white shadow-sm">
            <Droplets className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-slate-900">HydroStudio</div>
            <div className="text-[11px] font-medium text-slate-400">v{version} · Workbench</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`flex w-full items-start gap-3 rounded-xl px-3 py-2.5 text-left transition ${
                  active
                    ? "bg-hydro-50 text-hydro-800 ring-1 ring-hydro-200"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                }`}
              >
                <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${active ? "text-hydro-700" : "text-slate-400"}`} />
                <div>
                  <div className="text-xs font-semibold">{item.label}</div>
                  <div className="text-[11px] opacity-70">{item.desc}</div>
                </div>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-4 text-[11px] text-slate-400">
          <div className="flex items-center gap-1.5 font-medium text-slate-500">
            <BarChart3 className="h-3.5 w-3.5" />
            14 Python models ready
          </div>
          <p className="mt-1 leading-snug">
            47 optional MARRMoT structures available via Octave.
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white/95 px-5 py-3 backdrop-blur">
          <div className="flex items-center gap-3">
            <div>
              <h1 className="text-base font-bold text-slate-900">{currentNav.label}</h1>
              <p className="hidden text-xs text-slate-500 sm:block">{currentNav.desc}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {basins.length > 0 ? (
              <select
                value={activeBasinId ?? ""}
                onChange={(e) => setActiveBasinId(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
              >
                {basins.map((b) => (
                  <option key={b.basin_id} value={b.basin_id}>
                    {b.label} ({b.timestep})
                  </option>
                ))}
              </select>
            ) : (
              <button
                type="button"
                onClick={() => void loadSampleById("temperate_daily")}
                className="rounded-xl bg-hydro-50 px-3 py-1.5 text-xs font-semibold text-hydro-700 hover:bg-hydro-100"
              >
                + Quick-Load Sample
              </button>
            )}

            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5 text-xs">
              {(["m3/s", "mm"] as const).map((u) => (
                <button
                  key={u}
                  type="button"
                  onClick={() => setUnit(u)}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition ${
                    unit === u ? "bg-white text-hydro-800 shadow-sm" : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {u === "m3/s" ? "m³/s" : "mm"}
                </button>
              ))}
            </div>

            {activeBasin && (
              <span className="hidden rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600 md:inline-block tabular-nums">
                {activeBasin.area_km2} km² · {activeBasin.n_steps} steps
              </span>
            )}
          </div>
        </header>

        {/* Mobile nav strip */}
        <div className="flex gap-1.5 overflow-x-auto border-b border-slate-200 bg-white px-4 py-2 lg:hidden">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setActiveTab(item.id)}
              className={`shrink-0 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                activeTab === item.id ? "bg-hydro-700 text-white" : "bg-slate-100 text-slate-600"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="mx-5 mt-4 flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-800">
            <span>{error}</span>
            <button type="button" onClick={clearError} className="text-rose-600 hover:text-rose-900">
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        <main className="flex-1 p-5">
          {activeTab === "data" && <DataView />}
          {activeTab === "simulator" && <SimulatorView />}
          {activeTab === "calibration" && <CalibrationView />}
          {activeTab === "arena" && <ArenaView />}
          {activeTab === "sensitivity" && <SensitivityView />}
          {activeTab === "water-use" && <WaterUseView />}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <WorkspaceProvider>
      <Shell />
    </WorkspaceProvider>
  );
}
