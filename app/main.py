from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import TypeVar

import dotenv
import torch
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.providers import ModelProvider, create_provider
from app.schemas import (
    ChronosForecastRequest,
    ChronosForecastResponse,
    InvokeRequest,
    InvokeResponse,
    ModelSchemaResponse,
)

dotenv.load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("unitshub")
security = HTTPBearer(auto_error=False)
BodyModel = TypeVar("BodyModel", bound=BaseModel)


def create_app(
    settings: Settings | None = None,
    provider: ModelProvider | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if provider is not None:
            app.state.provider = provider
            yield
            return

        model_provider = create_provider(settings)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Initializing UniTS-Hub with Chronos-2 on device=[%s]", device)
        try:
            model_provider.load(settings.model_path(), device)
            logger.info("Chronos-2 model loaded successfully.")
        except Exception as exc:
            logger.exception("Failed to load Chronos-2 model: %s", exc)
        app.state.provider = model_provider
        yield
        app.state.provider = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    app = FastAPI(
        title="UniTS-Hub",
        version=settings.app_version,
        description="REST API for Chronos-2 time-series forecasting.",
        lifespan=lifespan,
    )
    app.state.settings = settings

    async def get_api_key(
        credentials: HTTPAuthorizationCredentials = Security(security),
    ) -> str:
        token = credentials.credentials if credentials else None
        if token == settings.api_key:
            return token
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")

    def get_provider() -> ModelProvider:
        model_provider = getattr(app.state, "provider", None)
        if model_provider is None:
            raise HTTPException(status_code=503, detail="Model provider is not initialized.")
        if not model_provider.loaded:
            raise HTTPException(
                status_code=503,
                detail=f"Model [{settings.model_type}] is not loaded.",
            )
        return model_provider

    async def parse_json_body(request: Request, model: type[BodyModel]) -> BodyModel:
        try:
            payload = await request.json()
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Request body must be valid JSON.") from exc

        if not isinstance(payload, dict):
            raise HTTPException(status_code=422, detail="Request body must be a JSON object.")

        try:
            return model.model_validate(payload)
        except ValidationError as exc:
            raise RequestValidationError(exc.errors(), body=payload) from exc

    def require_model(current_provider: ModelProvider, model_id: str) -> None:
        active_model = current_provider.descriptor().id
        if active_model != model_id:
            raise HTTPException(
                status_code=404,
                detail=f"Route is only available when model [{model_id}] is active. Current model is [{active_model}].",
            )

    @app.get("/health")
    async def health() -> dict:
        current_provider = getattr(app.state, "provider", None)
        return {
            "status": "ready" if current_provider and current_provider.loaded else "not_ready",
            "model": settings.model_type,
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "version": settings.app_version,
        }

    @app.get("/models/current")
    async def current_model(
        _: str = Depends(get_api_key),
        current_provider: ModelProvider = Depends(get_provider),
    ) -> dict:
        return current_provider.descriptor().model_dump(mode="json")

    @app.get("/models/current/schema", response_model=ModelSchemaResponse)
    async def current_model_schema(
        _: str = Depends(get_api_key),
        current_provider: ModelProvider = Depends(get_provider),
    ) -> ModelSchemaResponse:
        descriptor = current_provider.descriptor()
        return ModelSchemaResponse(model=descriptor, schemas=current_provider.task_schemas())

    @app.get("/models/current/tasks/{task_name}/schema")
    async def task_schema(
        task_name: str,
        _: str = Depends(get_api_key),
        current_provider: ModelProvider = Depends(get_provider),
    ) -> dict:
        schemas = current_provider.task_schemas()
        if task_name not in schemas:
            raise HTTPException(status_code=404, detail=f"Unknown task [{task_name}].")
        return schemas[task_name]

    @app.post("/models/current/invoke", response_model=InvokeResponse)
    async def invoke_model(
        raw_request: Request,
        _: str = Depends(get_api_key),
        current_provider: ModelProvider = Depends(get_provider),
    ) -> InvokeResponse:
        request = await parse_json_body(raw_request, InvokeRequest)
        if not current_provider.supports_task(request.task):
            raise HTTPException(status_code=400, detail=f"Task [{request.task}] is not supported.")
        try:
            output = current_provider.invoke(request.task, request.input)
        except ValueError as exc:
            # Invalid task input is a client error, not an internal failure.
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return InvokeResponse(
            model=current_provider.descriptor().id,
            task=request.task,
            output=output,
            metadata={"api": "rest-v2"},
        )

    @app.post("/chronos/forecast", response_model=ChronosForecastResponse)
    async def chronos_forecast(
        request: ChronosForecastRequest,
        _: str = Depends(get_api_key),
        current_provider: ModelProvider = Depends(get_provider),
    ) -> ChronosForecastResponse:
        require_model(current_provider, "chronos")
        output = current_provider.invoke("forecast_quantile", request.model_dump(mode="json"))
        forecast = output["forecasts"][0]
        return ChronosForecastResponse(mean=forecast["mean"], quantiles=forecast.get("quantiles") or {})

    @app.exception_handler(Exception)
    async def global_exception_handler(_: Request, exc: Exception):
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error", "message": str(exc)},
        )

    return app


app = create_app()
