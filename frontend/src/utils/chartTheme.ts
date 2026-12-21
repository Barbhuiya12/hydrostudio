import type * as echarts from "echarts";

/**
 * Restrained publication-grade color palette inspired by Water Resources Research
 * and classic scientific print typography.
 */
export const CHART_COLORS = {
  simulated: "#1f4e79",
  simulatedLight: "#7a99b8",
  observed: "#292524",
  observedMuted: "#57534e",
  observedFill: "#d6d3d1",
  precip: "#64748b",
  pet: "#9a6b2f",
  temperature: "#8b3a3a",
  envFlow: "#3b6b54",
  groundwater: "#2c5282",
  reservoir: "#4a6b5d",
  pendingReturns: "#9a6b2f",
  unmet: "#9b3a3a",
  referenceLine: "#a8a29e",
  ink: "#1c1917",
  axisLine: "#a8a29e",
  axisLabel: "#44403c",
  splitLine: "#e7e5e4",
  warmupArea: "rgba(120,113,108,0.10)",
  validationArea: "rgba(31,78,121,0.07)",
  simulatedArea: "rgba(31,78,121,0.06)",
  scatterFill: "rgba(31,78,121,0.48)",
  series: [
    "#1f4e79",
    "#8b3a3a",
    "#3b6b54",
    "#9a6b2f",
    "#5b4b8a",
    "#475569",
    "#2f6f7e",
    "#7c5c3b",
  ],
} as const;

const FONT_FAMILY = "Inter, ui-sans-serif, system-ui, -apple-system, sans-serif";

function styleAxis(axis: Record<string, unknown>): Record<string, unknown> {
  const existingLine = (axis.axisLine as Record<string, unknown> | undefined) ?? {};
  const existingLineStyle = (existingLine.lineStyle as Record<string, unknown> | undefined) ?? {};
  const existingLabel = (axis.axisLabel as Record<string, unknown> | undefined) ?? {};
  const existingSplit = (axis.splitLine as Record<string, unknown> | undefined) ?? {};
  const existingSplitStyle = (existingSplit.lineStyle as Record<string, unknown> | undefined) ?? {};
  const existingNameStyle = (axis.nameTextStyle as Record<string, unknown> | undefined) ?? {};
  const existingTick = (axis.axisTick as Record<string, unknown> | undefined) ?? {};
  const existingTickStyle = (existingTick.lineStyle as Record<string, unknown> | undefined) ?? {};

  return {
    ...axis,
    axisLine: {
      ...existingLine,
      lineStyle: {
        color: CHART_COLORS.axisLine,
        width: 1,
        ...existingLineStyle,
      },
    },
    axisTick: {
      ...existingTick,
      lineStyle: {
        color: CHART_COLORS.axisLine,
        ...existingTickStyle,
      },
    },
    axisLabel: {
      color: CHART_COLORS.axisLabel,
      fontSize: 11,
      fontFamily: FONT_FAMILY,
      ...existingLabel,
    },
    nameTextStyle: {
      color: CHART_COLORS.observedMuted,
      fontSize: 11,
      fontFamily: FONT_FAMILY,
      ...existingNameStyle,
    },
    splitLine:
      existingSplit.show === false
        ? existingSplit
        : {
            ...existingSplit,
            lineStyle: {
              color: CHART_COLORS.splitLine,
              type: "dashed",
              width: 1,
              ...existingSplitStyle,
            },
          },
  };
}

function normalizeAxisOption(axis: unknown): unknown {
  if (!axis) return axis;
  if (Array.isArray(axis)) {
    return axis.map((a) => (a && typeof a === "object" ? styleAxis(a as Record<string, unknown>) : a));
  }
  if (typeof axis === "object") {
    return styleAxis(axis as Record<string, unknown>);
  }
  return axis;
}

/**
 * Merges quiet academic styling defaults into an ECharts option object
 * without clobbering per-chart layout, series, or axis definitions.
 */
export function applyAcademicTheme(option: echarts.EChartsCoreOption): echarts.EChartsCoreOption {
  const opt = option as Record<string, unknown>;
  const existingText = (opt.textStyle as Record<string, unknown> | undefined) ?? {};
  const existingTooltip = (opt.tooltip as Record<string, unknown> | undefined) ?? {};
  const existingLegend = (opt.legend as Record<string, unknown> | undefined) ?? {};
  const existingLegendText = (existingLegend.textStyle as Record<string, unknown> | undefined) ?? {};

  const dataZoom = Array.isArray(opt.dataZoom)
    ? opt.dataZoom.map((dz) => {
        if (!dz || typeof dz !== "object") return dz;
        const item = dz as Record<string, unknown>;
        if (item.type !== "slider") return item;
        return {
          borderColor: "#e7e5e4",
          backgroundColor: "#fafaf9",
          fillerColor: "rgba(31,78,121,0.10)",
          handleStyle: { color: "#78716c", borderColor: "#57534e" },
          moveHandleStyle: { color: "#a8a29e" },
          dataBackground: {
            lineStyle: { color: "#d6d3d1", width: 1 },
            areaStyle: { color: "#f5f5f4" },
          },
          selectedDataBackground: {
            lineStyle: { color: "#7a99b8", width: 1 },
            areaStyle: { color: "rgba(31,78,121,0.08)" },
          },
          textStyle: { color: "#78716c", fontSize: 10 },
          ...item,
        };
      })
    : opt.dataZoom;

  return {
    ...opt,
    backgroundColor: "transparent",
    color: opt.color ?? [...CHART_COLORS.series],
    textStyle: {
      color: CHART_COLORS.observed,
      fontFamily: FONT_FAMILY,
      fontSize: 11,
      ...existingText,
    },
    tooltip: {
      backgroundColor: "#ffffff",
      borderColor: "#d6d3d1",
      borderWidth: 1,
      textStyle: {
        color: CHART_COLORS.ink,
        fontFamily: FONT_FAMILY,
        fontSize: 11,
      },
      extraCssText: "box-shadow: none; border-radius: 3px;",
      axisPointer: {
        lineStyle: { color: "#a8a29e", width: 1, type: "dashed" },
        crossStyle: { color: "#a8a29e", width: 1, type: "dashed" },
        ...((existingTooltip.axisPointer as Record<string, unknown> | undefined) ?? {}),
      },
      ...existingTooltip,
    },
    ...(opt.legend
      ? {
          legend: {
            itemWidth: 14,
            itemHeight: 8,
            itemGap: 14,
            ...existingLegend,
            textStyle: {
              color: CHART_COLORS.axisLabel,
              fontFamily: FONT_FAMILY,
              fontSize: 11,
              ...existingLegendText,
            },
          },
        }
      : {}),
    xAxis: normalizeAxisOption(opt.xAxis),
    yAxis: normalizeAxisOption(opt.yAxis),
    ...(dataZoom ? { dataZoom } : {}),
  } as echarts.EChartsCoreOption;
}
