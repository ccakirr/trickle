import json

from trickle.pipeline import Pipeline
from trickle.transforms import Filter, Map, Batch, Dedup
from trickle.load import load_jsonl


def test_pipeline_composition():
    pipeline = Pipeline([
        Filter(lambda x: x % 2 == 0),
        Map(lambda x: x * 10),
        Dedup(key=lambda x: x, window_size=10),
        Batch(batch_size=2)
    ])

    records = [1, 2, 2, 3, 4, 4, 6]

    assert list(pipeline.transform(records)) == [
        [20, 40],
        [60]
    ]


def test_pipeline_transform_order():
    first = Pipeline([
        Map(lambda x: x + 1),
        Filter(lambda x: x % 2 == 0)
    ])

    second = Pipeline([
        Filter(lambda x: x % 2 == 0),
        Map(lambda x: x + 1)
    ])

    assert list(first.transform([1, 2, 3])) == [2, 4]
    assert list(second.transform([1, 2, 3])) == [3]


def test_empty_pipeline():
    pipeline = Pipeline([])

    result = pipeline.transform([1, 2, 3])

    assert iter(result) is result
    assert list(result) == [1, 2, 3]


def test_pipeline_custom_transform():
    class Square:
        def transform(self, records):
            for record in records:
                yield record ** 2

    pipeline = Pipeline([Square()])

    assert list(pipeline.transform([1, 2, 3])) == [
        1, 4, 9
    ]


def test_pipeline_lazy_evaluation(tracked_source):
    source, consumed = tracked_source([1, 2, 3, 4, 5, 6])

    pipeline = Pipeline([
        Filter(lambda x: x % 2 == 0),
        Map(lambda x: x * 10),
        Batch(batch_size=2)
    ])

    result = pipeline.transform(source)

    assert consumed == []

    assert next(result) == [20, 40]
    assert consumed == [1, 2, 3, 4]

    assert next(result) == [60]
    assert consumed == [1, 2, 3, 4, 5, 6]

    assert list(result) == []


def test_pipeline_transform_list_isolation():
    transforms = [Map(lambda x: x * 2)]

    pipeline = Pipeline(transforms)

    transforms.append(Map(lambda x: x + 100))

    assert list(pipeline.transform([1, 2])) == [2, 4]


def test_nested_pipeline():
    inner = Pipeline([
        Map(lambda x: x * 2),
        Filter(lambda x: x > 2)
    ])

    outer = Pipeline([
        inner,
        Batch(batch_size=2)
    ])

    assert list(outer.transform([1, 2, 3, 4])) == [
        [4, 6],
        [8]
    ]


def test_pipeline_reader_integration(
    data_file, error_file, schema, max_record_size
):
    data_file.write_text(
        '{"id": 1, "text": "HELLO"}\n'
        'invalid json\n'
        '{"id": 2, "text": "WORLD"}\n'
        '{"id": 3, "text": "HELLO"}\n',
        encoding="utf-8"
    )

    records = load_jsonl(
        data_file,
        error_file,
        max_record_size,
        schema
    )

    pipeline = Pipeline([
        Map(lambda x: x["text"].lower()),
        Dedup(key=lambda x: x, window_size=10),
        Batch(batch_size=2)
    ])

    result = list(pipeline.transform(records))

    assert result == [["hello", "world"]]

    errors = [
        json.loads(line)
        for line in error_file.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert len(errors) == 1
    assert errors[0]["error_code"] == "INVALID_JSON"
    assert errors[0]["line_number"] == 2
