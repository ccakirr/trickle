import json
import pytest
import importlib

from trickle.load import load_jsonl
from trickle.exceptions import ConfigurationError


def read_errors(error_file):
    return [
        json.loads(line)
        for line in error_file.read_text(
            encoding="utf-8"
        ).splitlines()
    ]


@pytest.fixture
def read_records(data_file, error_file, schema, max_record_size):
    def reader(limit=max_record_size):
        return list(load_jsonl(
            data_file,
            error_file,
            limit,
            schema
        ))

    return reader


def test_valid_records(data_file, error_file, read_records):
    expected = [
        {"id": 1, "text": "Hello world"},
        {"id": 2, "text": "Hello developer"},
        {"id": 3, "text": "Hello trickle"}
    ]

    data_file.write_text(
        "\n".join(json.dumps(record) for record in expected) + "\n",
        encoding="utf-8"
    )

    records = read_records()

    assert len(records) == 3
    assert records == expected
    assert error_file.exists()
    assert read_errors(error_file) == []


def test_invalid_json(data_file, error_file, read_records):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}\n'
        'invalid json\n'
        '{"id": 3, "text": "World"}\n',
        encoding="utf-8"
    )

    records = read_records()
    errors = read_errors(error_file)

    assert records == [
        {"id": 1, "text": "Hello"},
        {"id": 3, "text": "World"}
    ]
    assert len(errors) == 1
    assert errors[0]["error_code"] == "INVALID_JSON"
    assert errors[0]["line_number"] == 2


def test_invalid_encoding(data_file, error_file, read_records):
    data_file.write_bytes(
        b'{"id": 1, "text": "Hello"}\n'
        b'\xff\xfe\xfa\n'
        b'{"id": 3, "text": "World"}\n'
    )

    records = read_records()
    errors = read_errors(error_file)

    assert records == [
        {"id": 1, "text": "Hello"},
        {"id": 3, "text": "World"}
    ]
    assert len(errors) == 1
    assert errors[0]["error_code"] == "INVALID_ENCODING"
    assert errors[0]["line_number"] == 2


def test_empty_file(data_file, error_file, read_records):
    data_file.write_bytes(b"")

    records = read_records()

    assert records == []
    assert read_errors(error_file) == []


def test_empty_line(data_file, error_file, read_records):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}\n'
        '\n'
        '{"id": 3, "text": "World"}\n',
        encoding="utf-8"
    )

    records = read_records()
    errors = read_errors(error_file)

    assert len(records) == 2
    assert len(errors) == 1
    assert errors[0]["error_code"] == "INVALID_JSON"
    assert errors[0]["line_number"] == 2


def test_schema_mismatch(data_file, error_file, read_records):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}\n'
        '{"id": 2}\n'
        '{"id": "3", "text": "World"}\n'
        '[1, 2, 3]\n'
        '{"id": 5, "text": "Python"}\n',
        encoding="utf-8"
    )

    records = read_records()
    errors = read_errors(error_file)

    assert records == [
        {"id": 1, "text": "Hello"},
        {"id": 5, "text": "Python"}
    ]
    assert len(errors) == 3

    assert [error["error_code"] for error in errors] == [
        "MISSING_FIELD",
        "INVALID_TYPE",
        "INVALID_RECORD_TYPE"
    ]

    assert [error["line_number"] for error in errors] == [
        2, 3, 4
    ]


def test_exact_size_limit(data_file, error_file, read_records):
    expected = {"id": 1, "text": "Türkçe"}

    raw_data = (
        json.dumps(expected, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    data_file.write_bytes(raw_data)

    records = read_records(limit=len(raw_data))

    assert records == [expected]
    assert read_errors(error_file) == []


def test_oversized_record(data_file, error_file, read_records):
    limit = 100

    raw_data = (
        json.dumps({
            "id": 1,
            "text": "A" * 500
        }) + "\n"
    ).encode("utf-8")

    data_file.write_bytes(raw_data)

    records = read_records(limit=limit)
    errors = read_errors(error_file)

    assert records == []
    assert len(errors) == 1
    assert errors[0]["error_code"] == "RECORD_TOO_LARGE"
    assert errors[0]["actual_size"] == len(raw_data)
    assert errors[0]["max_record_size"] == limit
    assert errors[0]["line_number"] == 1


def test_oversized_record_recovery(
    data_file, error_file, read_records
):
    oversized = {
        "id": 1,
        "text": "A" * 1000
    }

    valid = {
        "id": 2,
        "text": "Hello"
    }

    data_file.write_text(
        json.dumps(oversized) + "\n"
        + json.dumps(valid) + "\n",
        encoding="utf-8"
    )

    records = read_records(limit=100)
    errors = read_errors(error_file)

    assert records == [valid]
    assert len(errors) == 1
    assert errors[0]["error_code"] == "RECORD_TOO_LARGE"
    assert errors[0]["line_number"] == 1


def test_oversized_record_exact_chunk(
    data_file, error_file, read_records
):
    oversized = (
        json.dumps({
            "id": 1,
            "text": "A" * 100
        }) + "\n"
    ).encode("utf-8")

    valid = {"id": 2, "text": "Hello"}

    valid_bytes = (
        json.dumps(valid) + "\n"
    ).encode("utf-8")

    limit = len(oversized) - 1

    data_file.write_bytes(oversized + valid_bytes)

    records = read_records(limit=limit)
    errors = read_errors(error_file)

    assert records == [valid]
    assert len(errors) == 1
    assert errors[0]["error_code"] == "RECORD_TOO_LARGE"
    assert errors[0]["actual_size"] == len(oversized)
    assert errors[0]["line_number"] == 1


def test_no_trailing_newline(
    data_file, error_file, read_records
):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}',
        encoding="utf-8"
    )

    records = read_records()

    assert records == [
        {"id": 1, "text": "Hello"}
    ]
    assert read_errors(error_file) == []


def test_line_numbers(data_file, error_file, read_records):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}\n'
        'invalid json\n'
        '{"id": 3, "text": "World"}\n'
        '{"id": 4}\n'
        'another invalid json\n',
        encoding="utf-8"
    )

    records = read_records()
    errors = read_errors(error_file)

    assert len(records) == 2
    assert len(errors) == 3

    assert [error["line_number"] for error in errors] == [
        2, 4, 5
    ]


def test_error_file_format(data_file, error_file, read_records):
    data_file.write_text(
        'invalid json\n'
        '{"id": 2}\n'
        'another invalid json\n',
        encoding="utf-8"
    )

    records = read_records()

    lines = error_file.read_text(
        encoding="utf-8"
    ).splitlines()

    assert records == []
    assert len(lines) == 3

    for line in lines:
        error = json.loads(line)

        assert type(error) is dict
        assert "line_number" in error
        assert "error_code" in error


def test_generator_cleanup(
    data_file,
    error_file,
    schema,
    max_record_size,
    monkeypatch
):
    data_file.write_text(
        '{"id": 1, "text": "Hello"}\n'
        '{"id": 2, "text": "World"}\n',
        encoding="utf-8"
    )

    opened_files = []
    original_open = open

    def tracked_open(*args, **kwargs):
        file = original_open(*args, **kwargs)
        opened_files.append(file)
        return file

    load_module = importlib.import_module("trickle.load")

    monkeypatch.setattr(
        load_module,
        "open",
        tracked_open,
        raising=False
    )

    generator = load_jsonl(
        data_file,
        error_file,
        max_record_size,
        schema
    )

    try:
        assert next(generator) == {
            "id": 1,
            "text": "Hello"
        }

        assert len(opened_files) == 2
        assert all(
            not file.closed for file in opened_files
        )

    finally:
        generator.close()

    assert all(
        file.closed for file in opened_files
    )


def test_input_preservation(
    data_file,
    schema,
    max_record_size
):
    original_data = b'{"id": 1, "text": "Hello"}\n'

    data_file.write_bytes(original_data)

    with pytest.raises(ConfigurationError) as exc_info:
        list(load_jsonl(
            data_file,
            data_file,
            max_record_size,
            schema
        ))

    assert exc_info.value.error_code == "FILE_PATH_CONFLICT"
    assert data_file.read_bytes() == original_data
