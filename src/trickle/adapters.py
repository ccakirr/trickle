from trickle.exceptions import ConfigurationError
from collections.abc import Callable
from typing import Any
from trickle.exceptions import PredictionError
from abc import ABC, abstractmethod


class BaseAdapter(ABC):
    def __init__(
        self,
        predictor: Callable[[Any], Any],
        name: str,
        adapter_type
    ):
        super().__init__()
        if callable(predictor):
            self.predictor = predictor
        else:
            raise ConfigurationError(
                message="Predictor is not callable.",
                error_code="INVALID_PREDICTOR"
            )

        if isinstance(name, str) and name.strip():
            self.name = name
        else:
            raise ConfigurationError(
                message="Invalid model name.",
                error_code="INVALID_MODEL_NAME"
            )
        if isinstance(adapter_type, str) and adapter_type.strip():
            self.adapter_type = adapter_type
        else:
            raise ConfigurationError(
                message="Invalid adapter type.",
                error_code="INVALID_ADAPTER_TYPE"
            )

    def metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "adapter": self.adapter_type
        }

    @abstractmethod
    def predict(self, batch: list[Any]) -> list[Any]:
        ...


class CallableAdapter(BaseAdapter):
    def __init__(self, predictor: Callable[[Any], Any], name: str):
        super().__init__(predictor, name, "callable")

    def predict(self, batch: list[Any]) -> list[Any]:
        predictions = []
        for x in batch:
            predictions.append(self.predictor(x))

        return predictions


class BatchPredictAdapter(BaseAdapter):
    def __init__(self, predictor: Callable[[list[Any]], list[Any]], name: str):
        super().__init__(predictor, name, "batch")

    def predict(self, batch: list[Any]) -> list[Any]:
        prediction = self.predictor(batch)
        if not isinstance(prediction, list):
            raise PredictionError(
                message="Prediction must be a list.",
                error_code="INVALID_PREDICTION_TYPE"
            )

        if len(prediction) != len(batch):
            raise PredictionError(
                message="Prediction count does not match batch size.",
                error_code="PREDICTION_COUNT_MISMATCH"
            )

        return prediction
