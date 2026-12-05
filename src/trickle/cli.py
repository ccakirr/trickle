import argparse
import json
import logging

from pathlib import Path
from contextlib import closing
from itertools import combinations

from trickle.schema import load_schema
from trickle.exceptions import ConfigurationError
from trickle.validation import validate_config
from trickle.load import load_jsonl
from trickle.pipeline import Pipeline
from trickle.transforms import Batch


logger = logging.getLogger(__name__)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trickle",
        description="Stream and validate large JSONL files."
    )

    parser.add_argument(
        "--input", type=str, required=True,
        help="Input JSONL file."
    )

    parser.add_argument(
        "--output", type=str, required=True,
        help="Output JSONL file."
    )

    parser.add_argument(
        "--errors", type=str, required=True,
        help="Rejected records file."
    )

    parser.add_argument(
        "--batch-size", type=int, default=32,
        help="Number of records per batch."
    )

    parser.add_argument(
        "--max-record-size", type=int, default=65536,
        help="Maximum record size in bytes."
    )

    parser.add_argument(
        "--schema", type=str, default=None,
        help="Optional JSON schema file."
    )

    return parser


def _validate_paths(args: argparse.Namespace) -> None:
    paths = [
        Path(args.input),
        Path(args.output),
        Path(args.errors)
    ]

    if args.schema is not None:
        paths.append(Path(args.schema))

    for first, second in combinations(paths, 2):
        if first.resolve() == second.resolve() or (
            first.exists()
            and second.exists()
            and first.samefile(second)
        ):
            raise ConfigurationError(
                message=f"Conflicting paths: {first} and {second}",
                error_code="FILE_PATH_CONFLICT"
            )


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        _validate_paths(args)

        schema = load_schema(args.schema)

        validate_config(
            max_record_size=args.max_record_size,
            schema=schema,
            data_path=args.input,
            error_path=args.errors
        )

        validate_config(
            max_record_size=args.max_record_size,
            schema=schema,
            data_path=args.input,
            error_path=args.output
        )

        pipeline = Pipeline([
            Batch(batch_size=args.batch_size)
        ])

        records = load_jsonl(
            args.input,
            args.errors,
            args.max_record_size,
            schema
        )

        written = 0

        logger.info("Processing started.")

        with closing(records) as source:
            with open(args.output, "w", encoding="utf-8") as output:
                for batch in pipeline.transform(source):
                    for record in batch:
                        output.write(
                            json.dumps(record, ensure_ascii=False) + "\n"
                        )
                        written += 1

        with open(args.errors, "r", encoding="utf-8") as errors:
            rejected = sum(1 for _ in errors)

        logger.info("Processing completed.")
        logger.info("Total records: %d", written + rejected)
        logger.info("Accepted records: %d", written)
        logger.info("Rejected records: %d", rejected)

        return 0

    except ConfigurationError as exc:
        logger.error("%s: %s", exc.error_code, exc)
        return 1

    except (OSError, ValueError) as exc:
        logger.error("Processing failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
