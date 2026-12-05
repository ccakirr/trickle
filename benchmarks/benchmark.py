import json
import time
import tracemalloc
import platform
import tempfile

from pathlib import Path
from generate_dataset import generate_dataset
from trickle.cli import main


def count_lines(path: Path) -> int:
    with path.open("rb") as f:
        return sum(1 for _ in f)


def run_benchmark(size: int) -> dict:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        dataset = root / "dataset.jsonl"
        output = root / "output.jsonl"
        errors = root / "errors.jsonl"
        schema = root / "schema.json"

        expected = generate_dataset(dataset, size)

        schema.write_text(
            json.dumps({"id": "int", "text": "str"}),
            encoding="utf-8"
        )

        args = [
            "--input", str(dataset),
            "--output", str(output),
            "--errors", str(errors),
            "--schema", str(schema),
            "--batch-size", "32",
            "--max-record-size", "65536"
        ]

        # Measure execution time without memory profiler.
        start = time.perf_counter()
        exit_code = main(args)
        elapsed = time.perf_counter() - start

        assert exit_code == 0
        assert count_lines(output) == expected["accepted"]
        assert count_lines(errors) == expected["rejected"]

        # Separate run for peak Python memory.
        tracemalloc.start()

        try:
            exit_code = main(args)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        assert exit_code == 0

        accepted = count_lines(output)
        rejected = count_lines(errors)

        assert accepted == expected["accepted"]
        assert rejected == expected["rejected"]
        assert accepted + rejected == size

        return {
            "records": size,
            "dataset_mib": dataset.stat().st_size / 1024**2,
            "accepted": accepted,
            "rejected": rejected,
            "elapsed_seconds": elapsed,
            "records_per_second": size / elapsed,
            "peak_memory_mib": peak / 1024**2,
            "batch_size": 32,
            "max_record_size": 65536
        }


def main_benchmark():
    results = []

    for size in [100_000, 1_000_000]:
        print(f"\nBenchmarking {size:,} records...")

        result = run_benchmark(size)
        results.append(result)

        print(json.dumps(result, indent=4))

    memory_ratio = (
        results[1]["peak_memory_mib"]
        / results[0]["peak_memory_mib"]
    )

    time_ratio = (
        results[1]["elapsed_seconds"]
        / results[0]["elapsed_seconds"]
    )

    report = {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "architecture": platform.machine()
        },
        "results": results,
        "comparison": {
            "dataset_scale": 10,
            "memory_ratio": memory_ratio,
            "time_ratio": time_ratio
        }
    }

    report_path = Path(__file__).with_name("results.json")

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nBenchmark completed.")
    print(f"Memory ratio: {memory_ratio:.2f}x")
    print(f"Time ratio: {time_ratio:.2f}x")
    print(f"Results saved to: {report_path}")


if __name__ == "__main__":
    main_benchmark()
