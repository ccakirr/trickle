import pytest

from trickle.transforms import Filter, Map, Batch, Dedup
from trickle.exceptions import ConfigurationError


def test_filter_valid_records():
    transform = Filter(lambda x: x % 2 == 0)

    assert list(transform.transform([1, 2, 3, 4])) == [2, 4]


def test_filter_empty_input():
    transform = Filter(lambda x: True)

    assert list(transform.transform([])) == []


def test_filter_invalid_predicate():
    with pytest.raises(ConfigurationError) as exc_info:
        Filter(None)

    assert exc_info.value.error_code == "INVALID_PREDICATE"


def test_filter_preserves_record():
    record = {"id": 1, "text": "Hello"}
    transform = Filter(lambda x: True)

    result = next(transform.transform([record]))

    assert result is record


def test_filter_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([1, 2, 3, 4])
    transform = Filter(lambda x: x % 2 == 0)

    result = transform.transform(source)

    assert consumed == []

    assert next(result) == 2
    assert consumed == [1, 2]


def test_map_valid_records():
    transform = Map(lambda x: x * 10)

    assert list(transform.transform([1, 2, 3])) == [10, 20, 30]


def test_map_type_conversion():
    transform = Map(lambda x: x["text"])

    records = [
        {"text": "Hello"},
        {"text": "World"}
    ]

    assert list(transform.transform(records)) == ["Hello", "World"]


def test_map_empty_input():
    transform = Map(lambda x: x)

    assert list(transform.transform([])) == []


def test_map_invalid_mapper():
    with pytest.raises(ConfigurationError) as exc_info:
        Map(None)

    assert exc_info.value.error_code == "INVALID_MAPPER"


def test_map_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([1, 2, 3])
    transform = Map(lambda x: x * 10)

    result = transform.transform(source)

    assert consumed == []

    assert next(result) == 10
    assert consumed == [1]


def test_batch_exact_size():
    transform = Batch(batch_size=2)

    assert list(transform.transform([1, 2, 3, 4])) == [
        [1, 2],
        [3, 4]
    ]


def test_batch_partial_size():
    transform = Batch(batch_size=2)

    assert list(transform.transform([1, 2, 3, 4, 5])) == [
        [1, 2],
        [3, 4],
        [5]
    ]


def test_batch_empty_input():
    transform = Batch(batch_size=3)

    assert list(transform.transform([])) == []


def test_batch_size_one():
    transform = Batch(batch_size=1)

    assert list(transform.transform([1, 2, 3])) == [
        [1], [2], [3]
    ]


@pytest.mark.parametrize("invalid_size", [0, -1, True, None, "3"])
def test_batch_invalid_size(invalid_size):
    with pytest.raises(ConfigurationError) as exc_info:
        Batch(batch_size=invalid_size)

    assert exc_info.value.error_code == "INVALID_BATCH_SIZE"


def test_batch_independent_lists():
    transform = Batch(batch_size=2)

    first, second = list(transform.transform([1, 2, 3, 4]))

    assert first is not second

    first.append(100)

    assert second == [3, 4]


def test_batch_state_isolation():
    transform = Batch(batch_size=2)

    first = transform.transform([1, 2, 3])
    second = transform.transform([4, 5, 6])

    assert next(first) == [1, 2]
    assert next(second) == [4, 5]

    assert next(first) == [3]
    assert next(second) == [6]

    assert list(first) == []
    assert list(second) == []


def test_batch_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([1, 2, 3, 4, 5])
    transform = Batch(batch_size=2)

    result = transform.transform(source)

    assert consumed == []

    assert next(result) == [1, 2]
    assert consumed == [1, 2]

    assert next(result) == [3, 4]
    assert consumed == [1, 2, 3, 4]


def test_dedup_duplicate_records():
    transform = Dedup(key=lambda x: x, window_size=10)

    assert list(transform.transform([1, 1, 2, 2, 3])) == [
        1, 2, 3
    ]


def test_dedup_window_eviction():
    transform = Dedup(key=lambda x: x, window_size=3)

    records = ["A", "B", "C", "D", "A", "D"]

    assert list(transform.transform(records)) == [
        "A", "B", "C", "D", "A"
    ]


def test_dedup_fifo_order():
    transform = Dedup(key=lambda x: x, window_size=2)

    records = ["A", "B", "A", "C", "A"]

    assert list(transform.transform(records)) == [
        "A", "B", "C", "A"
    ]


def test_dedup_custom_key():
    transform = Dedup(
        key=lambda x: x["id"],
        window_size=10
    )

    records = [
        {"id": 1, "text": "Hello"},
        {"id": 1, "text": "World"},
        {"id": 2, "text": "Python"}
    ]

    assert list(transform.transform(records)) == [
        records[0],
        records[2]
    ]


def test_dedup_empty_input():
    transform = Dedup(key=lambda x: x, window_size=3)

    assert list(transform.transform([])) == []


def test_dedup_invalid_key():
    with pytest.raises(ConfigurationError) as exc_info:
        Dedup(key=None, window_size=3)

    assert exc_info.value.error_code == "INVALID_KEY"


@pytest.mark.parametrize("invalid_size", [0, -1, True, None, "3"])
def test_dedup_invalid_window_size(invalid_size):
    with pytest.raises(ConfigurationError) as exc_info:
        Dedup(key=lambda x: x, window_size=invalid_size)

    assert exc_info.value.error_code == "INVALID_WINDOW_SIZE"


def test_dedup_state_isolation():
    transform = Dedup(key=lambda x: x, window_size=3)

    first = transform.transform([1, 1, 2])
    second = transform.transform([1, 2])

    assert next(first) == 1
    assert next(second) == 1

    assert list(first) == [2]
    assert list(second) == [2]


def test_dedup_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([1, 1, 2, 3])

    transform = Dedup(key=lambda x: x, window_size=3)
    result = transform.transform(source)

    assert consumed == []

    assert next(result) == 1
    assert consumed == [1]

    assert next(result) == 2
    assert consumed == [1, 1, 2]
