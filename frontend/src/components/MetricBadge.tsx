interface MetricBadgeProps {
  label: string;
  value: number | null | undefined;
  type?: "efficiency" | "rmse" | "plain";
  subtitle?: string;
  digits?: number;
  unit?: string;
}

function getStatusDot(value: number | null | undefined): string | null {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  if (value >= 0.75) return "bg-[#2f5d46]";
  if (value >= 0.5) return "bg-[#1f4e79]";
  if (value >= 0.0) return "bg-[#9a6b2f]";
  return "bg-[#8b2e2e]";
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
  const dotColor = type === "efficiency" ? getStatusDot(value) : null;

  return (
    <div className="rounded border border-stone-200 bg-white px-3.5 py-2.5">
      <div className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-[0.08em] text-stone-500">
        {dotColor && <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${dotColor}`} />}
        <span>{label}</span>
      </div>
      <div className="mt-1 flex items-baseline gap-1">
        <span className="font-mono text-xl font-semibold tabular-nums tracking-tight text-stone-900">
          {formatted}
        </span>
        {unit && formatted !== "—" && (
          <span className="text-[11px] font-normal text-stone-500">{unit}</span>
        )}
      </div>
      {subtitle && <div className="mt-0.5 text-[11px] text-stone-500">{subtitle}</div>}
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
