#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def build_url(base_url: str, path: str) -> str:
    return urllib.parse.urljoin(f"{base_url.rstrip('/')}/", path.lstrip("/"))


def request_json(
    method: str,
    url: str,
    api_key: str | None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, method=method, headers=headers, data=body)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {url} failed with status={exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{method} {url} failed: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{method} {url} returned invalid JSON.") from exc

    if not isinstance(result, dict):
        raise RuntimeError(f"{method} {url} returned an unexpected JSON value.")
    return result


def verify(base_url: str, api_key: str, horizon: int) -> None:
    health = request_json("GET", build_url(base_url, "/health"), None)
    if health.get("status") not in {"ready", "not_ready"}:
        raise AssertionError("health.status should be ready or not_ready")

    model = request_json("GET", build_url(base_url, "/models/current"), api_key)
    if model.get("id") != "chronos":
        raise AssertionError(f"Expected Chronos-2 model id 'chronos', got {model.get('id')!r}")

    schema = request_json("GET", build_url(base_url, "/models/current/schema"), api_key)
    if schema.get("model", {}).get("id") != "chronos":
        raise AssertionError("model schema does not match the active model")
    if "forecast_quantile" not in schema.get("schemas", {}):
        raise AssertionError("forecast_quantile schema is missing")

    forecast_input = {
        "series": [210.0, 212.5, 211.2, 214.8, 217.4, 216.1, 219.3, 221.0],
        "horizon": horizon,
        "quantiles": [0.1, 0.5, 0.9],
    }

    direct = request_json(
        "POST",
        build_url(base_url, "/chronos/forecast"),
        api_key,
        forecast_input,
    )
    if len(direct.get("mean", [])) != horizon:
        raise AssertionError("direct forecast mean length does not match horizon")
    for level in ("0.1", "0.5", "0.9"):
        if len(direct.get("quantiles", {}).get(level, [])) != horizon:
            raise AssertionError(f"direct forecast quantile {level} length does not match horizon")

    invoked = request_json(
        "POST",
        build_url(base_url, "/models/current/invoke"),
        api_key,
        {"task": "forecast_quantile", "input": forecast_input},
    )
    forecast = invoked.get("output", {}).get("forecasts", [{}])[0]
    if invoked.get("task") != "forecast_quantile" or len(forecast.get("mean", [])) != horizon:
        raise AssertionError("invoke forecast does not match the requested horizon")


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test a deployed Chronos-2 UniTS-Hub API.")
    parser.add_argument("--base-url", default="http://localhost:8000", help="UniTS-Hub service base URL.")
    parser.add_argument("--api-key", default="unitshub-secret", help="REST bearer API key.")
    parser.add_argument("--horizon", type=int, default=3, help="Forecast horizon.")
    args = parser.parse_args()

    if args.horizon <= 0:
        parser.error("--horizon must be a positive integer")
    try:
        verify(args.base_url, args.api_key, args.horizon)
    except Exception as exc:
        print(f"[fail] {exc}", file=sys.stderr)
        return 1
    print("[pass] Chronos-2 API smoke test completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
