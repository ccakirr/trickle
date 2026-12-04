import json
from .validation import validate_schema, validate_config
from .exceptions import SchemaValidationError


def load_jsonl(
    data_path: str,
    error_path: str,
    max_record_size: int,
    schema: dict
):
    validate_config(max_record_size, schema, data_path, error_path)
    with open(data_path, "rb") as df:
        with open(error_path, "w") as ef:
            line = 1
            raw_data = None
            while raw_data := df.readline(max_record_size + 1):
                if len(raw_data) == max_record_size + 1:
                    total_size = len(raw_data)
                    if not raw_data.endswith(b'\n'):
                        while tmp := df.readline(max_record_size):
                            total_size += len(tmp)
                            if tmp.endswith(b'\n'):
                                break
                    json.dump({
                        "line_number": line,
                        "actual_size": total_size,
                        "max_record_size": max_record_size,
                        "error_code": "RECORD_TOO_LARGE",
                    }, ef)
                    ef.write("\n")
                else:
                    try:
                        record = json.loads(raw_data.decode("utf-8"))
                        validate_schema(record, schema)
                        yield record
                    except json.JSONDecodeError as e:
                        json.dump(
                            {
                                "line_number": line,
                                "error_code": "INVALID_JSON",
                                "error": str(e)
                            }, ef
                        )
                        ef.write("\n")
                    except UnicodeDecodeError as e:
                        json.dump(
                            {
                                "line_number": line,
                                "error_code": "INVALID_ENCODING",
                                "error": str(e)
                            }, ef
                        )
                        ef.write("\n")
                    except SchemaValidationError as e:
                        json.dump(
                            {
                                "line_number": line,
                                "raw_data": record,
                                "error_code": e.error_code,
                                "error": str(e)
                            }, ef
                        )
                        ef.write("\n")
                line += 1
