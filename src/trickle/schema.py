import json
from trickle.exceptions import ConfigurationError


TYPE_REGISTRY = {
    "int": int,
    "str": str,
    "float": float,
    "bool": bool,
    "list": list,
    "dict": dict,
    "null": type(None)
}


def load_schema(path: str | None) -> dict[str, type]:
    if path is None:
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            schema = json.load(f)

        if not isinstance(schema, dict):
            raise ConfigurationError(
                message="Schema must be a JSON object.",
                error_code="INVALID_SCHEMA"
            )

        for k, v in schema.items():
            if not isinstance(v, str) or v not in TYPE_REGISTRY:
                raise ConfigurationError(
                    message="Invalid schema type.",
                    error_code="INVALID_SCHEMA_TYPE"
                )
            schema[k] = TYPE_REGISTRY[v]

        return schema

    except TypeError:
        raise ConfigurationError(
            message="Invalid path of schema file.",
            error_code="INVALID_PATH"
        )

    except FileNotFoundError:
        raise ConfigurationError(
            message="Schema file not found.",
            error_code="SCHEMA_FILE_NOT_FOUND"
        )

    except json.JSONDecodeError:
        raise ConfigurationError(
            message="Invalid schema json.",
            error_code="INVALID_SCHEMA_JSON"
        )

    except UnicodeDecodeError:
        raise ConfigurationError(
            message="Schema cannot read.",
            error_code="SCHEMA_READ_ERROR"
        )

    except OSError:
        raise ConfigurationError(
            message="Schema cannot read.",
            error_code="SCHEMA_READ_ERROR"
        )
