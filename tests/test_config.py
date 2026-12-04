import pytest

from trickle.validation import validate_config
from trickle.exceptions import ConfigurationError


def test_valid_config(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()
    error_file.touch()

    assert validate_config(
        max_record_size,
        schema,
        data_file,
        error_file
    ) is None


def test_negative_record_size(tmp_path):
    max_record_size = -100
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )

    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_MAX_RECORD_SIZE"


def test_zero_record_size(tmp_path):
    max_record_size = 0
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )

    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_MAX_RECORD_SIZE"


def test_boolean_record_size(tmp_path):
    max_record_size = True
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_MAX_RECORD_SIZE"


def test_invalid_schema(tmp_path):
    max_record_size = 100
    schema = ["id", "text"]
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_SCHEMA"


def test_invalid_schema_key(tmp_path):
    max_record_size = 100
    schema = {
        1: int,
        2: str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_SCHEMA_KEY"


def test_invalid_schema_type(tmp_path):
    max_record_size = 100
    schema = {
        "id": int,
        "text": "hello world"
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_SCHEMA_TYPE"


def test_invalid_path():
    max_record_size = 100
    schema = {
        "id": int,
        "text": str
    }

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        None,
        None
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_PATH"


def test_missing_input_file(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INPUT_FILE_NOT_FOUND"


def test_input_is_directory(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path
    error_file = tmp_path / "error.json"

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_INPUT_PATH"


def test_new_output_file(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    assert validate_config(
        max_record_size,
        schema,
        data_file,
        error_file
    ) is None


def test_invalid_output_directory(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "errors/error.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_OUTPUT_PATH"


def test_output_is_directory(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "INVALID_OUTPUT_FILE"


def test_same_file(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "data.json"

    data_file.touch()

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "FILE_PATH_CONFLICT"


def test_same_file_alias(tmp_path):
    max_record_size = 5
    schema = {
        "id": int,
        "text": str
    }
    data_file = tmp_path / "data.json"
    error_file = tmp_path / "error.json"

    data_file.touch()

    error_file.hardlink_to(data_file)

    exc_info = pytest.raises(
        ConfigurationError,
        validate_config,
        max_record_size,
        schema,
        data_file,
        error_file
    )
    assert exc_info.type == ConfigurationError
    assert exc_info.value.error_code == "FILE_PATH_CONFLICT"
