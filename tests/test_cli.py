import json
import pytest

from trickle.cli import main


@pytest.fixture
def files(tmp_path):
    paths = {
        "input": tmp_path / "dataset.jsonl",
        "output": tmp_path / "output.jsonl",
        "errors": tmp_path / "errors.jsonl",
        "schema": tmp_path / "schema.json"
    }

    paths["input"].write_text(
        '{"id": 1, "text": "Hello"}\n'
        '{"id": 2, "text": "Python"}\n'
        'invalid json\n'
        '{"id": 3, "text": 123}\n'
        '{"id": 4, "text": "Trickle"}\n',
        encoding="utf-8"
    )

    paths["schema"].write_text(
        '{"id": "int", "text": "str"}',
        encoding="utf-8"
    )

    return paths


def run_cli(files, extra_args=None):
    args = []

    for name, path in files.items():
        if path is not None:
            args.extend([f"--{name}", str(path)])

    if extra_args:
        args.extend(extra_args)

    return main(args)


def read_jsonl(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]


def test_cli_success(files, caplog):
    with caplog.at_level("INFO"):
        assert run_cli(files, ["--batch-size", "2"]) == 0

    records = read_jsonl(files["output"])
    errors = read_jsonl(files["errors"])

    assert [record["id"] for record in records] == [1, 2, 4]
    assert len(errors) == 2

    assert errors[0]["error_code"] == "INVALID_JSON"
    assert errors[1]["error_code"] == "INVALID_TYPE"

    assert "Total records: 5" in caplog.text
    assert "Accepted records: 3" in caplog.text
    assert "Rejected records: 2" in caplog.text


def test_cli_empty_input(files):
    files["input"].write_text("", encoding="utf-8")

    assert run_cli(files) == 0
    assert read_jsonl(files["output"]) == []
    assert read_jsonl(files["errors"]) == []


def test_cli_without_schema(files):
    files["schema"] = None

    assert run_cli(files) == 0
    assert len(read_jsonl(files["output"])) == 4
    assert len(read_jsonl(files["errors"])) == 1


@pytest.mark.parametrize(
    "content",
    [
        "invalid json",
        '["int", "str"]',
        '{"id": "unsupported"}',
        '{"id": 123}'
    ]
)
def test_cli_invalid_schema(files, content):
    files["schema"].write_text(content, encoding="utf-8")

    assert run_cli(files) == 1
    assert not files["output"].exists()


def test_cli_missing_schema(files):
    files["schema"].unlink()

    assert run_cli(files) == 1
    assert not files["output"].exists()


def test_cli_missing_input(files):
    files["input"].unlink()

    assert run_cli(files) == 1
    assert not files["output"].exists()


@pytest.mark.parametrize(
    "first, second",
    [
        ("output", "input"),
        ("errors", "input"),
        ("errors", "output"),
        ("output", "schema")
    ]
)
def test_cli_path_conflict(files, first, second):
    original_input = files["input"].read_bytes()
    original_schema = files["schema"].read_bytes()

    files[first] = files[second]

    assert run_cli(files) == 1

    assert files["input"].read_bytes() == original_input
    assert files["schema"].read_bytes() == original_schema


@pytest.mark.parametrize(
    "argument",
    ["--batch-size", "--max-record-size"]
)
def test_cli_invalid_size(files, argument):
    assert run_cli(files, [argument, "0"]) == 1
    assert not files["output"].exists()


def test_cli_missing_required_arguments():
    with pytest.raises(SystemExit) as exc_info:
        main([])

    assert exc_info.value.code == 2
