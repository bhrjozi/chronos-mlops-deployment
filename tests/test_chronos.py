import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
import torch
from pydantic import ValidationError

from app.providers.chronos import ChronosProvider
from app.schemas import ChronosForecastRequest, ChronosForecastResponse


def test_provider_loads_mocked_chronos_pipeline(monkeypatch, tmp_path):
    pipeline = SimpleNamespace(quantiles=[0.1, 0.5, 0.9])
    from_pretrained = Mock(return_value=pipeline)
    chronos_module = ModuleType("chronos")
    chronos_module.BaseChronosPipeline = SimpleNamespace(from_pretrained=from_pretrained)
    monkeypatch.setitem(sys.modules, "chronos", chronos_module)

    provider = ChronosProvider()
    assert provider.loaded is False
    assert provider.pipeline is None

    provider.load(str(tmp_path), "cpu")

    from_pretrained.assert_called_once_with(
        str(tmp_path),
        device_map="cpu",
        torch_dtype=torch.float32,
    )
    assert provider.loaded is True
    assert provider.device == "cpu"
    assert provider.pipeline is pipeline
    assert provider.quantiles == [0.1, 0.5, 0.9]


def test_provider_returns_chronos2_quantile_forecast():
    provider = ChronosProvider()
    provider.quantiles = [0.1, 0.5, 0.9]
    provider.pipeline = Mock()
    provider.pipeline.predict.return_value = [
        np.array(
            [
                [10.0, 11.0, 12.0],
                [20.0, 21.0, 22.0],
                [30.0, 31.0, 32.0],
            ]
        )
    ]

    result = provider.invoke(
        "forecast_quantile",
        {
            "series": [1.0, 2.0, 3.0],
            "horizon": 3,
            "quantiles": [0.1, 0.5, 0.9],
        },
    )

    provider.pipeline.predict.assert_called_once()
    contexts = provider.pipeline.predict.call_args.args[0]
    assert len(contexts) == 1
    assert contexts[0].tolist() == [1.0, 2.0, 3.0]
    assert provider.pipeline.predict.call_args.kwargs == {"prediction_length": 3}
    assert result == {
        "forecasts": [
            {
                "mean": [20.0, 21.0, 22.0],
                "quantiles": {
                    "0.1": [10.0, 11.0, 12.0],
                    "0.5": [20.0, 21.0, 22.0],
                    "0.9": [30.0, 31.0, 32.0],
                },
            }
        ]
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"series": [], "horizon": 1},
        {"series": [1.0], "horizon": 0},
        {"series": [1.0], "horizon": 1, "quantiles": [0.9, 0.1]},
    ],
)
def test_forecast_request_rejects_invalid_values(payload):
    with pytest.raises(ValidationError):
        ChronosForecastRequest.model_validate(payload)


def test_forecast_response_rejects_mismatched_quantile_lengths():
    with pytest.raises(ValidationError, match="Each quantile forecast must match mean length"):
        ChronosForecastResponse.model_validate({"mean": [20.0, 21.0], "quantiles": {"0.9": [30.0]}})
