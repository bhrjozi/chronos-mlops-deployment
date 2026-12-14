# API Parameters

UniTS-Hub accepts one univariate Chronos-2 history per request.

## Request

Both `POST /chronos/forecast` and `POST /models/current/invoke` use the same
forecast input. For generic invocation, wrap that input in an object with
`task: "forecast_quantile"` and `input`.

- `series`: non-empty array of historical numeric values.
- `horizon`: positive number of future steps.
- `quantiles`: optional, strictly increasing values between zero and one.
  Defaults to `[0.1, 0.5, 0.9]`.

## Response

The direct route returns `mean` and `quantiles`. `mean` is Chronos-2's median
forecast; `quantiles` maps requested levels to forecast arrays. The invoke
route wraps this result in `model`, `task`, `output`, and `metadata`.

## Operational guidance

Forecast uncertainty generally increases with horizon. Choose a horizon suited
to the planning use case, provide sufficient relevant history, and scale
service replicas to meet throughput requirements.
