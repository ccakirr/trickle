import pytest
from unittest.mock import Mock, call

from trickle.adapters import (
    BaseAdapter,
    CallableAdapter,
    BatchPredictAdapter
)
from trickle.exceptions import ConfigurationError, PredictionError


def test_callable_adapter_prediction():
    predictor = Mock(side_effect=lambda x: x ** 2)

    adapter = CallableAdapter(predictor, "square_model")

    assert adapter.predict([1, 2, 3]) == [1, 4, 9]

    assert predictor.call_args_list == [
        call(1),
        call(2),
        call(3)
    ]


def test_batch_adapter_prediction():
    predictor = Mock(
        side_effect=lambda batch: [x ** 2 for x in batch]
    )

    adapter = BatchPredictAdapter(predictor, "square_model")

    assert adapter.predict([1, 2, 3]) == [1, 4, 9]

    predictor.assert_called_once_with([1, 2, 3])


@pytest.mark.parametrize("prediction", [None, "invalid", (1, 2, 3)])
def test_batch_adapter_invalid_prediction_type(prediction):
    adapter = BatchPredictAdapter(
        lambda batch: prediction,
        "test_model"
    )

    with pytest.raises(PredictionError) as exc_info:
        adapter.predict([1, 2, 3])

    assert exc_info.value.error_code == "INVALID_PREDICTION_TYPE"


@pytest.mark.parametrize("prediction", [[1, 2], [1, 2, 3, 4]])
def test_batch_adapter_prediction_count_mismatch(prediction):
    adapter = BatchPredictAdapter(
        lambda batch: prediction,
        "test_model"
    )

    with pytest.raises(PredictionError) as exc_info:
        adapter.predict([1, 2, 3])

    assert exc_info.value.error_code == "PREDICTION_COUNT_MISMATCH"


@pytest.mark.parametrize(
    "adapter_class",
    [CallableAdapter, BatchPredictAdapter]
)
def test_adapter_empty_batch(adapter_class):
    adapter = adapter_class(lambda x: x, "test_model")

    assert adapter.predict([]) == []


@pytest.mark.parametrize(
    "adapter_class",
    [CallableAdapter, BatchPredictAdapter]
)
@pytest.mark.parametrize("predictor", [None, 123, "invalid"])
def test_adapter_invalid_predictor(adapter_class, predictor):
    with pytest.raises(ConfigurationError) as exc_info:
        adapter_class(predictor, "test_model")

    assert exc_info.value.error_code == "INVALID_PREDICTOR"


@pytest.mark.parametrize(
    "adapter_class",
    [CallableAdapter, BatchPredictAdapter]
)
@pytest.mark.parametrize("name", [None, "", "   ", 123])
def test_adapter_invalid_name(adapter_class, name):
    with pytest.raises(ConfigurationError) as exc_info:
        adapter_class(lambda x: x, name)

    assert exc_info.value.error_code == "INVALID_MODEL_NAME"


@pytest.mark.parametrize(
    "adapter_class, adapter_type",
    [
        (CallableAdapter, "callable"),
        (BatchPredictAdapter, "batch")
    ]
)
def test_adapter_metadata(adapter_class, adapter_type):
    adapter = adapter_class(lambda x: x, "test_model")

    assert adapter.metadata() == {
        "name": "test_model",
        "adapter": adapter_type
    }

    metadata = adapter.metadata()
    metadata["name"] = "changed"

    assert adapter.metadata()["name"] == "test_model"


@pytest.mark.parametrize(
    "adapter_class",
    [CallableAdapter, BatchPredictAdapter]
)
def test_adapter_propagates_predictor_error(adapter_class):
    def failing_predictor(x):
        raise RuntimeError("Model failed")

    adapter = adapter_class(failing_predictor, "test_model")

    with pytest.raises(RuntimeError, match="Model failed"):
        adapter.predict([1, 2, 3])


def test_base_adapter_is_abstract():
    with pytest.raises(TypeError):
        BaseAdapter(
            predictor=lambda x: x,
            name="test_model",
            adapter_type="base"
        )
