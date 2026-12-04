import pytest


@pytest.fixture
def data_file(tmp_path):
    path = tmp_path / "data.jsonl"
    path.touch()
    return path


@pytest.fixture
def error_file(tmp_path):
    return tmp_path / "errors.jsonl"


@pytest.fixture
def schema():
    return {
        "id": int,
        "text": str
    }


@pytest.fixture
def max_record_size():
    return 1024


@pytest.fixture
def tracked_source():
    def create(records):
        consumed = []

        def generate():
            for record in records:
                consumed.append(record)
                yield record

        return generate(), consumed

    return create
