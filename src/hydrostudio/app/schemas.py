"""Pydantic request schemas for the HydroStudio web API."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class LoadSampleRequest(BaseModel):
    sample_id: str


class CsvImportRequest(BaseModel):
    upload_id: str
    basin_id: str = Field(min_length=1)
    label: str | None = None
    area_km2: float = Field(gt=0)
    latitude: float = Field(default=0.0, ge=-90.0, le=90.0)
    timestep: Literal["daily", "monthly", "annual"] = "daily"
    q_unit: Literal["mm", "m3/s"] = "m3/s"
    columns: dict[str, str | None]


class SimulateRequest(BaseModel):
    basin_id: str
    model: str = "GR4J"
    parameters: dict[str, float] | None = None
    warmup: int = Field(default=0, ge=0)
    unit: Literal["mm", "m3/s"] = "mm"


class CalibrateRequest(BaseModel):
    basin_id: str
    model: str = "GR4J"
    method: Literal["de", "lhs"] = "de"
    objective: str | dict[str, float] = "nse"
    warmup: int = Field(default=365, ge=0)
    calibration_fraction: float | None = Field(default=0.7, gt=0.0, lt=1.0)
    calibration_end: str | None = None
    validation_start: str | None = None
    maxiter: int = Field(default=40, ge=0, le=500)
    popsize: int = Field(default=8, ge=1, le=50)
    samples: int = Field(default=400, ge=1, le=20000)
    seed: int = Field(default=42, ge=0)
    polish: bool = False
    starts: int = Field(default=1, ge=1, le=10)
    bounds: dict[str, list[float]] | None = None
    fixed: dict[str, float] = Field(default_factory=dict)
    unit: Literal["mm", "m3/s"] = "mm"


class CompareRequest(BaseModel):
    basin_ids: list[str] = Field(min_length=1)
    models: list[str] = Field(min_length=1)
    method: Literal["de", "lhs"] = "de"
    objective: str | dict[str, float] = "nse"
    warmup: int | None = Field(default=None, ge=0)
    calibration_fraction: float = Field(default=0.7, gt=0.0, lt=1.0)
    maxiter: int = Field(default=25, ge=0, le=300)
    popsize: int = Field(default=6, ge=1, le=40)
    samples: int = Field(default=250, ge=1, le=10000)
    seed: int = Field(default=42, ge=0)
    unit: Literal["mm", "m3/s"] = "mm"


class SensitivityRequest(BaseModel):
    basin_id: str
    model: str = "GR4J"
    method: Literal["morris", "sobol"] = "morris"
    objective: str | dict[str, float] = "nse"
    warmup: int = Field(default=365, ge=0)
    calibration_fraction: float = Field(default=0.7, gt=0.0, lt=1.0)
    trajectories: int = Field(default=12, ge=2, le=100)
    levels: int = Field(default=4, ge=4, le=16)
    samples: int = Field(default=128, ge=4, le=2048)
    bootstrap: int = Field(default=100, ge=0, le=1000)
    seed: int = Field(default=42, ge=0)
    bounds: dict[str, list[float]] | None = None
    fixed: dict[str, float] = Field(default_factory=dict)


class WaterUseSectorSpec(BaseModel):
    name: str = Field(min_length=1)
    sector_type: Literal["domestic", "irrigation", "industrial", "custom"] = "custom"
    source: Literal["surface", "groundwater", "mixed"] = "mixed"
    priority: int = Field(default=1, ge=0)
    consumption_fraction: float = Field(default=0.5, ge=0.0, le=1.0)
    groundwater_return_fraction: float = Field(default=0.0, ge=0.0, le=1.0)
    return_delay_days: int = Field(default=1, ge=0, le=3650)
    max_withdrawal: float | None = Field(default=None, ge=0.0)
    # Type-specific demand inputs
    demand_m3_day: float | None = Field(default=None, ge=0.0)
    population: float | None = Field(default=None, ge=0.0)
    litres_per_person_day: float = Field(default=100.0, ge=0.0)
    irrigated_area_km2: float | None = Field(default=None, ge=0.0)
    crop_coefficient: float = Field(default=1.0, ge=0.0)
    efficiency: float = Field(default=0.7, gt=0.0, le=1.0)
    effective_rainfall_fraction: float = Field(default=0.8, ge=0.0, le=1.0)


class WaterUseSimulateRequest(BaseModel):
    basin_id: str
    model: str = "GR4J"
    parameters: dict[str, float] | None = None
    allocation: Literal["priority", "lp"] = "priority"
    environmental_flow: float = Field(default=0.0, ge=0.0)
    pumping_capacity: float | None = Field(default=None, ge=0.0)
    external_recharge: float = Field(default=0.0, ge=0.0)
    baseflow_fraction: float = Field(default=0.2, ge=0.0, le=1.0)
    groundwater_recession: float = Field(default=0.03, ge=0.0, le=1.0)
    groundwater_initial: float = Field(default=0.0, ge=0.0)
    groundwater_capacity: float | None = Field(default=None, ge=0.0)
    reservoir_capacity: float = Field(default=0.0, ge=0.0)
    reservoir_initial: float = Field(default=0.0, ge=0.0)
    reservoir_release: float | None = Field(default=None, ge=0.0)
    reservoir_evaporation: float = Field(default=0.0, ge=0.0)
    sectors: list[WaterUseSectorSpec] = Field(default_factory=list)
    max_days: int | None = Field(default=None, ge=1)
