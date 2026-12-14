---
name: unitshub-agent
description: Call the Chronos-2 forecasting REST API exposed by a UniTS-Hub deployment.
---

# UniTS-Hub Agent

Use this skill when an agent needs to forecast a univariate time series with a
UniTS-Hub deployment.

## REST workflow

1. Call `GET /models/current` to confirm the active model and supported task.
2. Read `GET /models/current/tasks/forecast_quantile/schema` if the request
   shape is uncertain.
3. Call `POST /models/current/invoke` or the direct `POST /chronos/forecast`
   endpoint.

Except for `GET /health`, requests require
`Authorization: Bearer <API_KEY>`.

Direct forecast example:

```json
{
  "series": [1.0, 2.0, 3.0, 4.0],
  "horizon": 8,
  "quantiles": [0.1, 0.5, 0.9]
}
```

Generic invocation wraps that input as:

```json
{
  "task": "forecast_quantile",
  "input": {
    "series": [1.0, 2.0, 3.0, 4.0],
    "horizon": 8,
    "quantiles": [0.1, 0.5, 0.9]
  }
}
```

The response `mean` is the median forecast. `quantiles` contains the requested
forecast levels. UniTS-Hub serves Chronos-2 only over REST.
