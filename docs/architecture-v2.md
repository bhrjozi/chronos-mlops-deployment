# UniTS-Hub Chronos-2 Architecture

## Scope

UniTS-Hub is a single-model REST service for Chronos-2. It exposes model and
task discovery alongside a generic invocation endpoint and a direct
forecasting endpoint. MCP and the former `/predict` and `/predict/csv`
compatibility routes are not part of the service.

## Runtime

The FastAPI application in `app/main.py` handles bearer-token authentication,
health reporting, request validation, logging, and the REST routes. The
`ChronosProvider` in `app/providers/chronos.py` loads the checkpoint and
implements the `forecast_quantile` task. The checkpoint is stored at
`<MODELS_DIR>/chronos`; Docker builds prepare and bundle that asset.

The provider interface remains intentionally small:

- `load(model_path, device)`
- `descriptor()`
- `task_schemas()`
- `invoke(task, payload)`

## REST contract

`GET /health` is unauthenticated for container health checks. Other routes
require `Authorization: Bearer <API_KEY>`.

- `GET /models/current`
- `GET /models/current/schema`
- `GET /models/current/tasks/{task}/schema`
- `POST /models/current/invoke`
- `POST /chronos/forecast`

The supported task is `forecast_quantile`. Inputs contain one univariate
`series`, a positive `horizon`, and optional strictly increasing quantiles
between zero and one. The response provides the median in `mean` and values
for supported requested quantiles.

## Configuration and deployment

`MODEL_TYPE` accepts `chronos`, `chronos2`, and `chronos-2`; all resolve to
the Chronos-2 checkpoint in `<MODELS_DIR>/chronos`. `API_KEY` configures
REST bearer authentication. Docker and Compose keep their deployment
configuration but build and select Chronos-2 only. The CI workflow runs the
same test and lint checks without model-specific extras.
