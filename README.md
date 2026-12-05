# Trickle

Stream, validate and transform large JSONL datasets with bounded
memory usage.

Pure Python. Zero runtime dependencies. Pluggable model contracts.

## Overview

Trickle is a lightweight streaming data processing and inference
library designed for memory-efficient machine learning workflows.

Instead of loading entire datasets into memory, Trickle processes
records lazily through composable transformation pipelines and
model-independent inference interfaces.

## Features

- Memory-efficient JSONL streaming
- Schema and configuration validation
- Record size limits
- Structured error reporting
- Composable transformation pipelines
- Filter, Map, Batch and bounded Dedup transformations
- Model-independent batch inference
- Extensible model adapters
- Command-line interface
- Zero third-party runtime dependencies
- 138 passing automated tests

## Architecture

```mermaid
flowchart TD
    A[JSONL Dataset] --> B[Streaming Reader]
    B --> C[Schema Validation]
    C -->|Invalid| D[Error Stream]
    C -->|Valid| E[Transform Pipeline]
    E --> F[Filter]
    F --> G[Map]
    G --> H[Dedup]
    H --> I[Batch]
    I --> J[Inference Engine]
    J --> K[ModelProtocol]
    K --> L[CallableAdapter]
    K --> M[BatchPredictAdapter]
    K --> N[Custom Model]
```

## Installation

Clone the repository and install the package locally:

```bash
pip install .
```

For development:

```bash
pip install -e ".[dev]"
```

## CLI Usage

Create a schema.json file:

```json
{
    "id": "int",
    "text": "str"
}
```

Run Trickle:

```bash
trickle \
    --input dataset.jsonl \
    --output output.jsonl \
    --errors errors.jsonl \
    --schema schema.json \
    --batch-size 32
```

The CLI streams valid records into the output file and writes
rejected records into a separate error file.

## Python API

### Streaming and transformation

```python
from contextlib import closing

from trickle.load import load_jsonl
from trickle.pipeline import Pipeline
from trickle.transforms import Filter, Map, Dedup, Batch

schema = {
    "id": int,
    "text": str
}

pipeline = Pipeline([
    Filter(lambda r: bool(r["text"].strip())),
    Map(lambda r: r["text"].lower()),
    Dedup(key=lambda text: text, window_size=1000),
    Batch(batch_size=32)
])

with closing(
    load_jsonl(
        "dataset.jsonl",
        "errors.jsonl",
        65536,
        schema
    )
) as records:
    for batch in pipeline.transform(records):
        print(batch)
```

### Model inference

```python
from trickle.adapters import CallableAdapter
from trickle.inference import InferenceEngine
from trickle.pipeline import Pipeline
from trickle.transforms import Batch

model = CallableAdapter(
    predictor=lambda x: x ** 2,
    name="square_model"
)

pipeline = Pipeline([
    Batch(batch_size=3)
])

engine = InferenceEngine(model)

batches = pipeline.transform(range(1, 9))

for predictions in engine.predict(batches):
    print(predictions)
```

Output:

```text
[1, 4, 9]
[16, 25, 36]
[49, 64]
```

## API Contract

### Transform

A transformation consumes an iterable and returns an iterator.

```python
transform(records: Iterable) -> Iterator
```

Transformations are composed sequentially using Pipeline.

### ModelProtocol

Models must implement the following methods:

```python
predict(batch: list[Any]) -> list[Any]
metadata() -> dict[str, Any]
```

Predictions must preserve input order and contain exactly one
result per input record.

Models do not need to inherit from Trickle's adapter classes.

### Error Handling

Trickle uses structured exceptions and machine-readable
error codes for configuration, schema validation and
prediction contract failures.

Invalid input records are written into a separate JSONL
error stream.

## Benchmarks

Benchmarks were executed on Apple Silicon using Python 3.14.7.

| Metric | 100K Records | 1M Records |
|---|---:|---:|
| Dataset size | 4.28 MiB | 43.59 MiB |
| Execution time | 0.285 s | 2.695 s |
| Peak traced memory | 0.659 MiB | 0.754 MiB |
| Records per second | 351,323 | 371,020 |
| Accepted records | 80,000 | 800,000 |
| Rejected records | 20,000 | 200,000 |

Increasing the record count by 10x resulted in:

- 1.14x peak traced memory
- 9.47x execution time
- Exact agreement with expected record counts

These results support bounded-memory and approximately
linear-time processing under fixed configuration.

Memory was measured using tracemalloc and represents traced
Python allocations, not total process RSS.

Timing and memory measurements were performed separately.
Results are based on a single benchmark execution using
deterministic synthetic datasets.

Raw results are available in benchmarks/results.json.

Reproduce the benchmark:

```bash
python benchmarks/benchmark.py
```

## Testing

```bash
python -m pytest -v
```

Current test suite:

138 passed

Tests cover:

- JSONL streaming and error recovery
- Schema and configuration validation
- Generator cleanup
- Lazy evaluation
- Transformation composition
- Mutable state isolation
- Model interchangeability
- Prediction contract enforcement
- CLI and end-to-end integration

## Known Limitations

- JSONL is the only supported dataset format.
- Schema validation supports basic Python types.
- Deduplication uses a bounded FIFO window rather than
  global deduplication.
- Processing is synchronous.
- CLI inference is not currently supported.
- Model inference is available through the Python API.
- Output files may contain partial results after failures.
- Existing output files may be overwritten.
- Memory usage also depends on user-defined transformations
  and model implementations.

## Data Sources

Benchmark datasets are generated synthetically.
No external datasets are required.

## License

See LICENSE for details.