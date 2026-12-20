interface MetricBadgeProps {
  label: string;
  value: number | null | undefined;
  type?: "efficiency" | "rmse" | "plain";
  subtitle?: string;
  digits?: number;
  unit?: string;
}

function getTone(value: number | null | undefined, type: string) {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "bg-slate-50 border-slate-200 text-slate-500";
  }
  if (type === "efficiency") {
    if (value >= 0.75) return "bg-emerald-50/70 border-emerald-200 text-emerald-800";
    if (value >= 0.5) return "bg-cyan-50/70 border-cyan-200 text-cyan-800";
    if (value >= 0.0) return "bg-amber-50/70 border-amber-200 text-amber-800";
    return "bg-rose-50/70 border-rose-200 text-rose-800";
  }
  return "bg-white border-slate-200 text-slate-900";
}

export function MetricBadge({
  label,
  value,
  type = "plain",
  subtitle,
  digits = 3,
  unit,
}: MetricBadgeProps) {
  const formatted =
    value === null || value === undefined || !Number.isFinite(value)
      ? "—"
      : value.toFixed(digits);
  return (
    <div className={`rounded-xl border px-4 py-3 shadow-sm transition-colors ${getTone(value, type)}`}>
      <div className="text-[11px] font-semibold uppercase tracking-wider opacity-70">
        {label}
      </div>
      <div className="mt-1 flex items-baseline gap-1">
        <span className="text-2xl font-bold tabular-nums tracking-tight">{formatted}</span>
        {unit && formatted !== "—" && (
          <span className="text-xs font-medium opacity-70">{unit}</span>
        )}
      </div>
      {subtitle && <div className="mt-0.5 text-[11px] opacity-65">{subtitle}</div>}
    </div>
  );
}

export function formatScore(val: number | null | undefined, digits = 3): string {
  if (val === null || val === undefined || !Number.isFinite(val)) return "—";
  return val.toFixed(digits);
}

export function formatVolume(val: number): string {
  if (!Number.isFinite(val)) return "—";
  const abs = Math.abs(val);
  if (abs >= 1e9) return `${(val / 1e9).toFixed(2)}B m³`;
  if (abs >= 1e6) return `${(val / 1e6).toFixed(2)}M m³`;
  if (abs >= 1e3) return `${(val / 1e3).toFixed(1)}k m³`;
  return `${val.toFixed(1)} m³`;
}
