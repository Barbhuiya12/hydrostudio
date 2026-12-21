import { X } from "lucide-react";
import { WorkspaceProvider, useWorkspace } from "./context/WorkspaceContext";
import { ArenaView } from "./views/ArenaView";
import { CalibrationView } from "./views/CalibrationView";
import { DataView } from "./views/DataView";
import { SensitivityView } from "./views/SensitivityView";
import { SimulatorView } from "./views/SimulatorView";
import { WaterUseView } from "./views/WaterUseView";
import type { TabId } from "./types";

const NAV_ITEMS: Array<{
  id: TabId;
  index: string;
  label: string;
  desc: string;
}> = [
  { id: "data", index: "01", label: "Data & Catchments", desc: "Samples, CSV import & forcings" },
  { id: "simulator", index: "02", label: "Model Explorer", desc: "Parameters & diagnostics" },
  { id: "calibration", index: "03", label: "Calibration Studio", desc: "DE, LHS & multi-start" },
  { id: "arena", index: "04", label: "Model Arena", desc: "Multi-basin comparison" },
  { id: "sensitivity", index: "05", label: "Sensitivity Lab", desc: "Morris & Sobol indices" },
  { id: "water-use", index: "06", label: "Water-Use Lab", desc: "Priority & LP allocation" },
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
    <div className="flex min-h-screen bg-[#f9f8f5] text-stone-900">
      {/* Editorial Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-stone-200 bg-[#f4f2ec] lg:flex">
        <div className="border-b border-stone-200 px-5 py-5">
          <div className="font-serif text-xl font-semibold tracking-tight text-stone-900">
            HydroStudio
          </div>
          <div className="mt-0.5 font-mono text-[11px] text-stone-500">
            v{version} · Hydrology Workbench
          </div>
        </div>

        <nav className="flex-1 py-3">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`flex w-full items-start gap-3 border-l-2 px-5 py-2.5 text-left transition ${
                  active
                    ? "border-stone-900 bg-white/90 text-stone-950"
                    : "border-transparent text-stone-600 hover:bg-stone-200/40 hover:text-stone-900"
                }`}
              >
                <span
                  className={`mt-0.5 font-mono text-[10px] tabular-nums ${
                    active ? "text-stone-900" : "text-stone-400"
                  }`}
                >
                  {item.index}
                </span>
                <div>
                  <div className={`text-[13px] leading-tight ${active ? "font-semibold" : "font-medium"}`}>
                    {item.label}
                  </div>
                  <div className="mt-0.5 text-[11px] text-stone-500">{item.desc}</div>
                </div>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-stone-200 px-5 py-4 text-[11px] text-stone-500">
          <div className="font-medium text-stone-700">61 native Python models</div>
          <p className="mt-1 leading-relaxed">
            14 core lumped structures and 47 MARRMoT v2.1.1 structures.
          </p>
          <p className="mt-2 font-mono text-[10px] text-stone-400">
            License: GPL-3.0-only
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-[#f9f8f5]/95 px-6 py-3.5 backdrop-blur-sm">
          <div className="flex items-baseline gap-3">
            <span className="hidden font-mono text-xs text-stone-400 sm:inline">
              §{currentNav.index}
            </span>
            <div>
              <h1 className="font-serif text-lg font-semibold leading-tight text-stone-900">
                {currentNav.label}
              </h1>
              <p className="hidden text-xs text-stone-500 sm:block">{currentNav.desc}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {basins.length > 0 ? (
              <select
                value={activeBasinId ?? ""}
                onChange={(e) => setActiveBasinId(e.target.value)}
                className="academic-input px-2.5 py-1.5 text-xs font-medium"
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
                className="academic-btn-secondary"
              >
                Load Sample Catchment
              </button>
            )}

            <div className="inline-flex rounded border border-stone-300 bg-white p-0.5 text-xs">
              {(["m3/s", "mm"] as const).map((u) => (
                <button
                  key={u}
                  type="button"
                  onClick={() => setUnit(u)}
                  className={`rounded-sm px-2.5 py-1 font-mono text-[11px] transition ${
                    unit === u
                      ? "bg-stone-900 text-white"
                      : "text-stone-600 hover:text-stone-900"
                  }`}
                >
                  {u === "m3/s" ? "m³/s" : "mm"}
                </button>
              ))}
            </div>

            {activeBasin && (
              <span className="hidden font-mono text-[11px] text-stone-500 tabular-nums md:inline-block">
                {activeBasin.area_km2} km² · {activeBasin.n_steps} steps
              </span>
            )}
          </div>
        </header>

        {/* Mobile nav strip */}
        <div className="flex gap-1 overflow-x-auto border-b border-stone-200 bg-[#f4f2ec] px-4 py-2 lg:hidden">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setActiveTab(item.id)}
              className={`shrink-0 rounded px-2.5 py-1 text-xs font-medium ${
                activeTab === item.id
                  ? "bg-stone-900 text-white"
                  : "text-stone-600 hover:bg-stone-200/60"
              }`}
            >
              {item.index}. {item.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="mx-auto mt-4 w-full max-w-[1440px] px-6">
            <div className="flex items-center justify-between rounded border border-stone-300 border-l-2 border-l-[#8b2e2e] bg-white px-4 py-2.5 text-xs text-stone-800">
              <span>{error}</span>
              <button
                type="button"
                onClick={clearError}
                className="text-stone-400 hover:text-stone-800"
                aria-label="Dismiss error"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-6">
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
