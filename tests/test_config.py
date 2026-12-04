import pytest

from trickle.validation import validate_config
from trickle.exceptions import ConfigurationError


def test_valid_config(data_file, error_file, schema, max_record_size):
    error_file.touch()

    assert validate_config(
        max_record_size, schema, data_file, error_file
    ) is None


@pytest.mark.parametrize("invalid_size", [-100, 0, True])
def test_invalid_record_size(
    data_file, error_file, schema, invalid_size
):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            invalid_size, schema, data_file, error_file
        )

    assert exc_info.value.error_code == "INVALID_MAX_RECORD_SIZE"


@pytest.mark.parametrize(
    "invalid_schema, expected_error",
    [
        (["id", "text"], "INVALID_SCHEMA"),
        ({1: int, 2: str}, "INVALID_SCHEMA_KEY"),
        ({"id": int, "text": "Hello"}, "INVALID_SCHEMA_TYPE"),
    ]
)
def test_invalid_schema(
    data_file, error_file, max_record_size,
    invalid_schema, expected_error
):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, invalid_schema, data_file, error_file
        )

    assert exc_info.value.error_code == expected_error


def test_invalid_path(schema, max_record_size):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, None, None
        )

    assert exc_info.value.error_code == "INVALID_PATH"


def test_missing_input_file(
    tmp_path, error_file, schema, max_record_size
):
    missing_file = tmp_path / "missing.jsonl"

    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, missing_file, error_file
        )

    assert exc_info.value.error_code == "INPUT_FILE_NOT_FOUND"


def test_input_is_directory(
    tmp_path, error_file, schema, max_record_size
):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, tmp_path, error_file
        )

    assert exc_info.value.error_code == "INVALID_INPUT_PATH"


def test_new_output_file(
    data_file, error_file, schema, max_record_size
):
    assert not error_file.exists()

    assert validate_config(
        max_record_size, schema, data_file, error_file
    ) is None

    assert not error_file.exists()


def test_invalid_output_directory(
    tmp_path, data_file, schema, max_record_size
):
    invalid_output = tmp_path / "errors" / "error.jsonl"

    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, data_file, invalid_output
        )

    assert exc_info.value.error_code == "INVALID_OUTPUT_PATH"


def test_output_is_directory(
    tmp_path, data_file, schema, max_record_size
):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, data_file, tmp_path
        )

    assert exc_info.value.error_code == "INVALID_OUTPUT_FILE"


def test_same_file(data_file, schema, max_record_size):
    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, data_file, data_file
        )

    assert exc_info.value.error_code == "FILE_PATH_CONFLICT"


@pytest.mark.parametrize("link_type", ["hard", "symbolic"])
def test_same_file_alias(
    data_file, error_file, schema, max_record_size, link_type
):
    if link_type == "hard":
        error_file.hardlink_to(data_file)
    else:
        error_file.symlink_to(data_file)

    with pytest.raises(ConfigurationError) as exc_info:
        validate_config(
            max_record_size, schema, data_file, error_file
        )

    assert exc_info.value.error_code == "FILE_PATH_CONFLICT"
