from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app
from app.providers.base import ModelProvider
from app.schemas import (
    ChronosForecastRequest,
    ChronosForecastResponse,
    ModelDescriptor,
    TaskDefinition,
)


class FakeProvider(ModelProvider):
    def __init__(self) -> None:
        super().__init__()
        self.loaded = True

    def load(self, model_path: str, device: str) -> None:
        self.loaded = True

    def descriptor(self) -> ModelDescriptor:
        return ModelDescriptor(
            id="chronos",
            name="Chronos-2",
            version="2",
            description="Test Chronos-2 provider.",
            input_modes=["univariate"],
            output_modes=["quantile_forecast"],
            tasks=[
                TaskDefinition(
                    name="forecast_quantile",
                    title="Quantile Forecast",
                    description="Forecast a univariate time series.",
                    input_schema=ChronosForecastRequest.model_json_schema(),
                    output_schema=ChronosForecastResponse.model_json_schema(),
                )
            ],
        )

    def task_schemas(self):
        return {
            "forecast_quantile": {
                "input": ChronosForecastRequest.model_json_schema(),
                "output": ChronosForecastResponse.model_json_schema(),
            }
        }

    def invoke(self, task: str, payload: dict):
        horizon = int(payload["horizon"])
        mean = [float(index) for index in range(horizon)]
        return {
            "forecasts": [
                {
                    "mean": mean,
                    "quantiles": {
                        "0.1": [value - 1 for value in mean],
                        "0.5": mean,
                        "0.9": [value + 1 for value in mean],
                    },
                }
            ]
        }


@contextmanager
def create_test_client():
    app = create_app(
        settings=Settings(model_type="chronos", api_key="test-key"),
        provider=FakeProvider(),
    )
    with TestClient(app) as client:
        yield client


AUTH = {"Authorization": "Bearer test-key"}


def test_health_is_public_and_reports_chronos():
    with create_test_client() as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ready"
        assert response.json()["model"] == "chronos"


def test_health_reports_not_ready_when_provider_is_not_loaded():
    with create_test_client() as client:
        client.app.state.provider.loaded = False
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "not_ready"


def test_current_model_requires_auth_and_describes_chronos():
    with create_test_client() as client:
        assert client.get("/models/current").status_code == 401
        assert client.get("/models/current", headers={"Authorization": "Bearer wrong-key"}).status_code == 401
        response = client.get("/models/current", headers=AUTH)
        assert response.status_code == 200
        assert response.json()["id"] == "chronos"
        assert [task["name"] for task in response.json()["tasks"]] == ["forecast_quantile"]


def test_invoke_model_v2():
    with create_test_client() as client:
        response = client.post(
            "/models/current/invoke",
            headers=AUTH,
            json={
                "task": "forecast_quantile",
                "input": {"series": [1.0, 2.0, 3.0], "horizon": 2},
            },
        )
        assert response.status_code == 200
        assert response.json()["task"] == "forecast_quantile"
        assert response.json()["output"]["forecasts"][0]["mean"] == [0.0, 1.0]


def test_chronos_model_route():
    with create_test_client() as client:
        response = client.post(
            "/chronos/forecast",
            headers=AUTH,
            json={
                "series": [1.0, 2.0, 3.0],
                "horizon": 2,
                "quantiles": [0.1, 0.5, 0.9],
            },
        )
        assert response.status_code == 200
        assert response.json()["mean"] == [0.0, 1.0]
        assert response.json()["quantiles"]["0.9"] == [1.0, 2.0]


def test_chronos_route_requires_auth_and_valid_forecast_input():
    payload = {"series": [1.0, 2.0], "horizon": 2}
    with create_test_client() as client:
        assert client.post("/chronos/forecast", json=payload).status_code == 401
        response = client.post(
            "/chronos/forecast",
            headers=AUTH,
            json={"series": [], "horizon": 2},
        )
        assert response.status_code == 422


@pytest.mark.parametrize(
    "route",
    [
        "/timesfm/forecast",
        "/kronos/forecast-ohlcv",
        "/timestral/forecast",
        "/predict",
        "/predict/csv",
        "/mcp",
    ],
)
def test_removed_routes_are_not_exposed(route):
    with create_test_client() as client:
        response = client.post(route, headers=AUTH, json={})
        assert response.status_code == 404


def test_quantiles_must_be_strictly_increasing():
    with pytest.raises(ValidationError, match="strictly increasing"):
        ChronosForecastRequest(series=[1.0], horizon=1, quantiles=[0.9, 0.1])
