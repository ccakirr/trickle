import json
import pytest

from unittest.mock import Mock, call

from trickle.inference import InferenceEngine
from trickle.adapters import CallableAdapter, BatchPredictAdapter
from trickle.exceptions import PredictionError
from trickle.pipeline import Pipeline
from trickle.transforms import Filter, Map, Dedup, Batch
from trickle.load import load_jsonl


class CustomModel:
    def __init__(self, predictor):
        self.predictor = predictor

    def predict(self, batch):
        return self.predictor(batch)

    def metadata(self):
        return {
            "name": "custom_model",
            "adapter": "custom"
        }


@pytest.mark.parametrize(
    "adapter_class, predictor",
    [
        (CallableAdapter, lambda x: x ** 2),
        (BatchPredictAdapter, lambda batch: [x ** 2 for x in batch])
    ]
)
def test_model_interchangeability(adapter_class, predictor):
    model = adapter_class(predictor, "square_model")

    engine = InferenceEngine(model)

    batches = [
        [1, 2, 3],
        [4, 5],
        [6]
    ]

    assert list(engine.predict(batches)) == [
        [1, 4, 9],
        [16, 25],
        [36]
    ]


def test_inference_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([
        [1, 2],
        [3, 4],
        [5, 6]
    ])

    predictor = Mock(
        side_effect=lambda batch: [x * 10 for x in batch]
    )

    model = CustomModel(predictor)
    engine = InferenceEngine(model)

    results = engine.predict(source)

    assert consumed == []
    predictor.assert_not_called()

    assert next(results) == [10, 20]
    assert consumed == [[1, 2]]

    predictor.assert_called_once_with([1, 2])

    assert next(results) == [30, 40]
    assert consumed == [[1, 2], [3, 4]]

    assert predictor.call_args_list == [
        call([1, 2]),
        call([3, 4])
    ]


def test_inference_empty_input():
    predictor = Mock(return_value=[])

    model = CustomModel(predictor)
    engine = InferenceEngine(model)

    assert list(engine.predict([])) == []

    predictor.assert_not_called()


@pytest.mark.parametrize("prediction", [None, "invalid", (1, 2)])
def test_inference_invalid_prediction_type(prediction):
    model = CustomModel(lambda batch: prediction)

    engine = InferenceEngine(model)

    with pytest.raises(PredictionError) as exc_info:
        list(engine.predict([[1, 2]]))

    assert exc_info.value.error_code == "INVALID_PREDICTION_TYPE"


@pytest.mark.parametrize("prediction", [[1], [1, 2, 3]])
def test_inference_prediction_count_mismatch(prediction):
    model = CustomModel(lambda batch: prediction)

    engine = InferenceEngine(model)

    with pytest.raises(PredictionError) as exc_info:
        list(engine.predict([[1, 2]]))

    assert exc_info.value.error_code == "PREDICTION_COUNT_MISMATCH"


def test_inference_stops_after_invalid_prediction(tracked_source):
    source, consumed = tracked_source([
        [1, 2],
        [3, 4],
        [5, 6]
    ])

    predictor = Mock(
        side_effect=[
            [10, 20],
            None,
            [50, 60]
        ]
    )

    model = CustomModel(predictor)
    engine = InferenceEngine(model)

    results = engine.predict(source)

    assert next(results) == [10, 20]

    with pytest.raises(PredictionError) as exc_info:
        next(results)

    assert exc_info.value.error_code == "INVALID_PREDICTION_TYPE"

    assert consumed == [[1, 2], [3, 4]]
    assert predictor.call_count == 2

    with pytest.raises(StopIteration):
        next(results)


def test_inference_propagates_model_error():
    def failing_predictor(batch):
        raise RuntimeError("Model failed")

    model = CustomModel(failing_predictor)
    engine = InferenceEngine(model)

    with pytest.raises(RuntimeError, match="Model failed"):
        list(engine.predict([[1, 2]]))


def test_end_to_end_inference(
    data_file,
    error_file,
    schema,
    max_record_size
):
    data_file.write_text(
        '{"id": 1, "text": "HELLO"}\n'
        '{"id": 2, "text": "SPAM MESSAGE"}\n'
        'invalid json\n'
        '{"id": 3, "text": "HELLO"}\n'
        '{"id": 4, "text": "PYTHON"}\n'
        '{"id": 5, "text": "HI"}\n',
        encoding="utf-8"
    )

    records = load_jsonl(
        data_file,
        error_file,
        max_record_size,
        schema
    )

    pipeline = Pipeline([
        Filter(lambda r: len(r["text"]) >= 3),
        Map(lambda r: r["text"].lower()),
        Dedup(key=lambda x: x, window_size=100),
        Batch(batch_size=2)
    ])

    model = CallableAdapter(
        predictor=lambda text: (
            "SPAM" if "spam" in text else "NOT_SPAM"
        ),
        name="spam_classifier"
    )

    engine = InferenceEngine(model)

    batches = pipeline.transform(records)
    results = list(engine.predict(batches))

    assert results == [
        ["NOT_SPAM", "SPAM"],
        ["NOT_SPAM"]
    ]

    errors = [
        json.loads(line)
        for line in error_file.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert len(errors) == 1
    assert errors[0]["error_code"] == "INVALID_JSON"
    assert errors[0]["line_number"] == 3
