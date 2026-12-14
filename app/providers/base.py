from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from app.schemas import ModelDescriptor


class ModelProvider(ABC):
    def __init__(self) -> None:
        self.loaded = False
        self.device: str | None = None

    @abstractmethod
    def load(self, model_path: str, device: str) -> None:
        pass

    @abstractmethod
    def descriptor(self) -> ModelDescriptor:
        pass

    @abstractmethod
    def task_schemas(self) -> Dict[str, Dict[str, Any]]:
        pass

    @abstractmethod
    def invoke(self, task: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        pass

    def supports_task(self, task: str) -> bool:
        return task in self.task_schemas()
