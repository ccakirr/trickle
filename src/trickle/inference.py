from trickle.protocols import ModelProtocol
from collections.abc import Iterable, Iterator
from typing import Any
from trickle.exceptions import PredictionError


class InferenceEngine():
    def __init__(self, model: ModelProtocol):
        self.model = model

    def predict(self, batches: Iterable[list[Any]]) -> Iterator[list[Any]]:
        for batch in batches:
            prediction = self.model.predict(batch)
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

            yield prediction
