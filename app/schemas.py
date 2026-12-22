from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field, ValidationInfo, field_validator

JsonSchema = Dict[str, Any]


class TaskDefinition(BaseModel):
    name: str = Field(..., description="Stable task identifier.")
    title: str = Field(..., description="Human-readable task name.")
    description: str = Field(..., description="Short description of the task.")
    input_schema: JsonSchema = Field(..., description="JSON Schema for the task input.")
    output_schema: JsonSchema = Field(..., description="JSON Schema for the task output.")


class ModelDescriptor(BaseModel):
    id: str
    name: str
    version: str
    description: str
    input_modes: List[str] = Field(default_factory=list)
    output_modes: List[str] = Field(default_factory=list)
    tasks: List[TaskDefinition] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ModelSchemaResponse(BaseModel):
    model: ModelDescriptor
    schemas: Dict[str, JsonSchema] = Field(default_factory=dict)


class InvokeRequest(BaseModel):
    task: str = Field(..., description="Task name to invoke.")
    input: Dict[str, Any] = Field(..., description="Task input payload.")


class InvokeResponse(BaseModel):
    model: str
    task: str
    output: Dict[str, Any]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class QuantileForecastRequest(BaseModel):
    series: List[float] = Field(..., min_length=1, description="Univariate history.")
    horizon: int = Field(5, gt=0, description="Forecast horizon; defaults to 5 prediction steps.")
    quantiles: List[float] = Field(
        default_factory=lambda: [0.1, 0.5, 0.9],
        description="Requested quantiles, strictly increasing.",
    )

    @field_validator("quantiles")
    @classmethod
    def validate_quantiles(cls, value: List[float]) -> List[float]:
        if not value or any(not 0 < quantile < 1 for quantile in value):
            raise ValueError("quantiles must be non-empty values strictly between 0 and 1")
        if value != sorted(set(value)):
            raise ValueError("quantiles must be strictly increasing")
        return value


class QuantileForecastResponse(BaseModel):
    mean: List[float]
    quantiles: Dict[str, List[float]] = Field(default_factory=dict)

    @field_validator("quantiles")
    @classmethod
    def validate_quantile_lengths(
        cls,
        value: Dict[str, List[float]],
        info: ValidationInfo,
    ) -> Dict[str, List[float]]:
        mean = info.data.get("mean")
        if mean is not None and any(len(series) != len(mean) for series in value.values()):
            raise ValueError("Each quantile forecast must match mean length")
        return value


class ChronosForecastRequest(QuantileForecastRequest):
    """Chronos-2 univariate quantile forecast request."""


class ChronosForecastResponse(QuantileForecastResponse):
    """Chronos-2 univariate quantile forecast response."""


def schema_bundle(input_model: type[BaseModel], output_model: type[BaseModel]) -> Dict[str, Any]:
    return {
        "input": input_model.model_json_schema(),
        "output": output_model.model_json_schema(),
    }
