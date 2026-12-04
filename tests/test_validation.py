import pytest

from trickle.validation import validate_schema
from trickle.exceptions import SchemaValidationError


def test_valid_record():
    record = {
        "id": 1,
        "text": "Hello"
    }

    schema = {
        "id": int,
        "text": str
    }

    assert validate_schema(record, schema) is None


def test_missing_field():
    record = {
        "id": 1,
    }

    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        SchemaValidationError,
        validate_schema,
        record, schema
    )

    assert exc_info.type == SchemaValidationError
    assert exc_info.value.error_code == "MISSING_FIELD"


def test_extra_field():
    record = {
        "id": 1,
        "text": "Hello",
        "score": 0.95
    }

    schema = {
        "id": int,
        "text": str
    }

    assert validate_schema(record, schema) is None


def test_invalid_type():
    record = {
        "id": "1",
        "text": "Hello",
    }

    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        SchemaValidationError,
        validate_schema,
        record, schema
    )

    assert exc_info.type == SchemaValidationError
    assert exc_info.value.error_code == "INVALID_TYPE"


def test_boolean_as_integer():
    record = {
        "id": False,
        "text": "Hello",
    }

    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        SchemaValidationError,
        validate_schema,
        record, schema
    )

    assert exc_info.type == SchemaValidationError
    assert exc_info.value.error_code == "INVALID_TYPE"


def test_invalid_record_type():
    record = [1, 2, 3]

    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        SchemaValidationError,
        validate_schema,
        record, schema
    )

    assert exc_info.type == SchemaValidationError
    assert exc_info.value.error_code == "INVALID_RECORD_TYPE"


def test_null_record():
    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        SchemaValidationError,
        validate_schema,
        None, schema
    )

    assert exc_info.type == SchemaValidationError
    assert exc_info.value.error_code == "INVALID_RECORD_TYPE"


def test_empty_schema():
    record = {
        "id": False,
        "text": "Hello",
    }

    assert validate_schema(record, {}) is None
