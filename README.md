# UniTS-Hub

UniTS-Hub serves Chronos-2 through a small, authenticated REST API. Each
deployment loads one Chronos-2 checkpoint and exposes its forecasting
capabilities through model discovery, a generic invoke endpoint, and a direct
forecast endpoint.

## API

`GET /health` is public and reports readiness. All other endpoints require
`Authorization: Bearer <API_KEY>`.

- `GET /models/current` — active model and supported tasks
- `GET /models/current/schema` — model and task schemas
- `GET /models/current/tasks/{task}/schema` — one task schema
- `POST /models/current/invoke` — invoke a discovered task
- `POST /chronos/forecast` — direct Chronos-2 forecast

Example direct request:

```bash
curl -X POST http://localhost:8000/chronos/forecast \
  -H "Authorization: Bearer unitshub-secret" \
  -H "Content-Type: application/json" \
  -d '{
    "series": [120, 125, 118, 131, 135],
    "horizon": 7,
    "quantiles": [0.1, 0.5, 0.9]
  }'
```

The response contains a median forecast in `mean` and requested quantiles:

```json
{
  "mean": [136.1, 137.4, 138.0, 139.2, 140.1, 141.0, 142.3],
  "quantiles": {
    "0.1": [134.2, 135.0, 135.8, 136.7, 137.5, 138.3, 139.0],
    "0.5": [136.1, 137.4, 138.0, 139.2, 140.1, 141.0, 142.3],
    "0.9": [138.4, 139.2, 140.3, 141.6, 142.8, 143.9, 145.1]
  }
}
```

For generic invocation, send the same forecast input under the `input` field:

```json
{
  "task": "forecast_quantile",
  "input": {
    "series": [120, 125, 118, 131, 135],
    "horizon": 7,
    "quantiles": [0.1, 0.5, 0.9]
  }
}
```

## Configuration

| Variable | Description | Default |
| --- | --- | --- |
| `MODEL_TYPE` | Chronos-2 selector: `chronos`, `chronos2`, or `chronos-2` | `chronos` |
| `MODELS_DIR` | Directory containing the Chronos-2 checkpoint | `/app/models` |
| `API_KEY` | Bearer token protecting REST endpoints | `unitshub-secret` |
| `APP_VERSION` | Version returned by the health endpoint | `2.0.0` |

The checkpoint is loaded from `<MODELS_DIR>/chronos` for each supported
`MODEL_TYPE` value.

## Docker

Build a Chronos-2 image with the checkpoint bundled:

```bash
docker build -t unitshub:chronos .
docker run --rm -p 8000:8000 -e API_KEY=unitshub-secret unitshub:chronos
```

Alternatively, start the `chronos` profile in `docker-compose.yml`:

```bash
API_KEY=unitshub-secret docker compose --profile chronos up
```

## Local development

```bash
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Prepare model assets locally with `python scripts/download_models.py`. This
downloads the `amazon/chronos-2` checkpoint into `<MODELS_DIR>/chronos`.

Run the API smoke check against a running service:

```bash
python scripts/api_smoke_test.py --base-url http://localhost:8000 --api-key unitshub-secret
```

Run tests and static checks:

```bash
uv run pytest
uvx ruff@0.17.1 check app tests scripts
uvx ruff@0.17.1 format --check app tests scripts
```
