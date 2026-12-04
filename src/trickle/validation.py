import os

from pathlib import Path
from .exceptions import SchemaValidationError, ConfigurationError


def validate_schema(record, schema):
    items = schema.keys()

    if type(record) is not dict:
        raise SchemaValidationError(
            message="Record must be a dictionary.",
            error_code="INVALID_RECORD_TYPE"
        )

    if not (set(items).issubset(record)):
        raise SchemaValidationError(
            message="Missing field in record.",
            error_code="MISSING_FIELD"
        )

    if not (all(type(record[k]) is schema[k] for k in items)):
        raise SchemaValidationError(
            message="Field type mismatch in record.",
            error_code="INVALID_TYPE",
        )


def validate_config(
    max_record_size,
    schema,
    data_path,
    error_path
):
    try:
        data_file = Path(data_path)
        error_file = Path(error_path)
    except TypeError:
        raise ConfigurationError(
            message="Invalid path of data or error file.",
            error_code="INVALID_PATH"
        )

    if type(max_record_size) is not int or max_record_size <= 0:
        raise ConfigurationError(
            message="Invalid max record size.",
            error_code="INVALID_MAX_RECORD_SIZE"
        )

    if type(schema) is not dict:
        raise ConfigurationError(
            message="Invalid schema.",
            error_code="INVALID_SCHEMA"
        )

    if not all(type(k) is str for k in schema.keys()):
        raise ConfigurationError(
            message="Invalid schema key.",
            error_code="INVALID_SCHEMA_KEY"
        )

    if not all(isinstance(v, type) for v in schema.values()):
        raise ConfigurationError(
            message="Invalid schema type.",
            error_code="INVALID_SCHEMA_TYPE"
        )

    if not data_file.exists():
        raise ConfigurationError(
            message="Input file path not found.",
            error_code="INPUT_FILE_NOT_FOUND"
        )

    if not data_file.is_file():
        raise ConfigurationError(
            message="Invalid input file.",
            error_code="INVALID_INPUT_PATH"
        )

    if not error_file.parent.is_dir():
        raise ConfigurationError(
            message="Invalid output file path.",
            error_code="INVALID_OUTPUT_PATH"
        )

    if error_file.exists():
        if not (error_file.is_file()):
            raise ConfigurationError(
                message="Invalid output file.",
                error_code="INVALID_OUTPUT_FILE"
            )

        if os.path.samefile(error_file, data_file):
            raise ConfigurationError(
                message="Output file path and input file path are same.",
                error_code="FILE_PATH_CONFLICT"
            )
