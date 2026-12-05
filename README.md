
# Trickle

**Memory-efficient streaming data processing for Python.**

[![PyPI](https://img.shields.io/pypi/v/tricklepy?style=flat-square)](https://pypi.org/project/tricklepy/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
![Tests](https://img.shields.io/badge/tests-138%20passed-brightgreen?style=flat-square)
![Dependencies](https://img.shields.io/badge/dependencies-0-blue?style=flat-square)
![Release](https://img.shields.io/badge/release-v0.1.0-blue?style=flat-square)

Stream, validate, transform, and process large JSONL datasets without loading them entirely into memory.

Pure Python. Zero runtime dependencies. Pluggable model contracts.

## Overview

Trickle is a lightweight Python library for streaming data processing and model-independent inference.

It provides composable transformation pipelines, structured validation, bounded-memory processing, and a unified interface for integrating predictive models into data workflows.

Trickle is designed for developers building data-intensive applications, machine learning pipelines, and AI infrastructure where memory efficiency, extensibility, and predictable resource usage matter.

## Features

- **Streaming I/O** — Process JSONL datasets lazily, one record at a time.
- **Schema Validation** — Enforce field requirements and data types.
- **Bounded Memory** — Configurable record size, batch size, and deduplication windows.
- **Composable Pipelines** — Combine filtering, mapping, batching, and deduplication.
- **Model Agnostic** — Integrate models through a structural protocol.
- **Batch Inference** — Process predictions without accumulating entire datasets.
- **Structured Errors** — Separate rejected records with machine-readable error codes.
- **CLI** — Process datasets directly from the terminal.
- **Zero Runtime Dependencies** — Built entirely with the Python standard library.

## Installation

Install from PyPI:

```bash
pip install tricklepy
```

Install from source:

```bash
git clone https://github.com/ccakirr/trickle.git
cd trickle
pip install .
```

For development:

```bash
pip install -e ".[dev]"
```

> The distribution name is `tricklepy`. The Python import name and CLI command are both `trickle`.

## Quick Start

### Streaming Records

```python
from contextlib import closing
from trickle.load import load_jsonl

schema = {
    "id": int,
    "text": str
}

with closing(
    load_jsonl(
        "dataset.jsonl",
        "errors.jsonl",
        65536,
        schema
    )
) as records:
    for record in records:
        print(record)
```

Valid records are yielded lazily. Invalid records are written to a separate JSONL error file.

### Transformation Pipeline

```python
from contextlib import closing
from trickle.load import load_jsonl
from trickle.pipeline import Pipeline
from trickle.transforms import Filter, Map, Dedup, Batch

pipeline = Pipeline([
    Filter(lambda r: bool(r["text"].strip())),
    Map(lambda r: r["text"].lower()),
    Dedup(key=lambda text: text, window_size=1000),
    Batch(batch_size=32)
])

schema = {
    "id": int,
    "text": str
}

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

Transformations are evaluated lazily and composed sequentially.

### Model Inference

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

### Batch Model Adapter

Models that accept complete batches can be integrated using
`BatchPredictAdapter`.

```python
from trickle.adapters import BatchPredictAdapter
from trickle.inference import InferenceEngine

model = BatchPredictAdapter(
    predictor=lambda batch: [x ** 2 for x in batch],
    name="batch_model"
)

engine = InferenceEngine(model)

for predictions in engine.predict([[1, 2, 3], [4, 5]]):
    print(predictions)
```

Switching between adapters does not require modifying the
inference engine.

## Architecture

```mermaid
flowchart TD
    A[JSONL Dataset] --> B[Streaming Reader]
    B --> C{Schema Validation}
    C -->|Invalid| D[Rejected Records]
    C -->|Valid| E[Transform Pipeline]

    E --> F[Filter]
    F --> G[Map]
    G --> H[Bounded Dedup]
    H --> I[Batch]

    I --> J[Inference Engine]
    I --> O[Streaming Output]

    J --> K[ModelProtocol]
    K --> L[CallableAdapter]
    K --> M[BatchPredictAdapter]
    K --> N[Custom Model]
```

The diagram illustrates a possible Python API pipeline.
Transformations can be composed in different orders.
The CLI currently supports validation, batching, and streaming output.

## CLI

Trickle can be used directly from the command line without
writing Python code.

Create a `schema.json` file:

```json
{
    "id": "int",
    "text": "str"
}
```

Run:

```bash
trickle \
    --input dataset.jsonl \
    --output output.jsonl \
    --errors errors.jsonl \
    --schema schema.json \
    --batch-size 32 \
    --max-record-size 65536
```

Example output:

```text
INFO: Processing started.
INFO: Processing completed.
INFO: Total records: 5
INFO: Accepted records: 3
INFO: Rejected records: 2
```

### Arguments

| Argument | Description | Default |
|---|---|---|
| `--input` | Input JSONL file | Required |
| `--output` | Accepted records file | Required |
| `--errors` | Rejected records file | Required |
| `--schema` | JSON schema file | Optional |
| `--batch-size` | Records per batch | 32 |
| `--max-record-size` | Maximum record size in bytes | 65536 |
| `--help` | Display usage information | — |

Without a schema file, Trickle accepts JSON objects without
field-level validation.

## Transformation API

| Component | Description |
|---|---|
| `Filter` | Retains records matching a predicate |
| `Map` | Applies a callable to each record |
| `Batch` | Groups records into fixed-size batches |
| `Dedup` | Removes duplicate keys within a bounded FIFO window |
| `Pipeline` | Composes transformations sequentially |

Custom transformations can be integrated by implementing
the `Transform` protocol.

```python
from collections.abc import Iterable, Iterator
from typing import Protocol


class Transform(Protocol):
    def transform(
        self,
        records: Iterable
    ) -> Iterator:
        ...
```

## Model Contract

Trickle uses structural subtyping to decouple inference
from model implementations.

```python
from typing import Any, Protocol


class ModelProtocol(Protocol):
    def predict(
        self,
        batch: list[Any]
    ) -> list[Any]:
        ...

    def metadata(self) -> dict[str, Any]:
        ...
```

Model implementations must:

- Accept a batch of input records.
- Return predictions as a list.
- Return exactly one prediction per input record.
- Preserve input order.
- Provide model metadata.

Models do not need to inherit from Trickle's adapter classes.

The inference engine validates prediction type and count.
Preserving semantic correspondence and input order remains
the model implementation's responsibility.

## Error Handling

Invalid input records are isolated from accepted records
and written into a separate JSONL error stream.

Supported record-level error codes include:

| Error Code | Description |
|---|---|
| `INVALID_JSON` | Malformed JSON |
| `INVALID_ENCODING` | Invalid UTF-8 encoding |
| `INVALID_RECORD_TYPE` | Record is not a JSON object |
| `MISSING_FIELD` | Required schema field is missing |
| `INVALID_TYPE` | Field does not match the expected type |
| `RECORD_TOO_LARGE` | Record exceeds the configured size limit |

Configuration and prediction errors are represented through
dedicated exception classes.

## Performance

Benchmarks were executed on Apple Silicon (ARM64) using
Python 3.14.7.

| Metric | 100K Records | 1M Records |
|---|---:|---:|
| Dataset size | 4.28 MiB | 43.59 MiB |
| Execution time | 0.285 s | 2.695 s |
| Peak traced memory | 0.659 MiB | 0.754 MiB |
| Records per second | 351,323 | 371,020 |
| Accepted records | 80,000 | 800,000 |
| Rejected records | 20,000 | 200,000 |

### Scaling Characteristics

A 10x increase in record count resulted in:

- **1.14x** peak traced memory
- **9.47x** execution time
- **100%** agreement with expected accepted and rejected counts

```mermaid
xychart-beta
    title "Scaling: 100K to 1M Records"
    x-axis ["Record count", "Execution time", "Peak memory"]
    y-axis "Scaling factor" 0 --> 10
    bar [10, 9.47, 1.14]
```

These results are consistent with approximately linear
execution time and bounded-memory processing under fixed
configuration.

### Benchmark Methodology

- Deterministic synthetic JSONL datasets
- 80% valid records
- 20% malformed or schema-invalid records
- Fixed batch size of 32
- Maximum record size of 65,536 bytes
- Separate timing and memory measurement runs
- Accepted and rejected record count verification

The benchmark measures the CLI validation and output pipeline,
not model inference throughput.

Memory measurements use Python's `tracemalloc` and represent
traced Python allocations rather than total process RSS.

Results are based on a single benchmark execution and may vary
depending on hardware, Python version, and dataset characteristics.

### Reproduce

```bash
python benchmarks/benchmark.py
```

Raw benchmark results:
[benchmarks/results.json](benchmarks/results.json)

## Testing

Trickle currently has **138 passing automated tests**.

```bash
python -m pytest -v
```

| Component | Tests |
|---|---:|
| Schema Validation | 8 |
| Configuration Validation | 16 |
| JSONL Reader | 15 |
| Filter | 5 |
| Map | 5 |
| Batch | 12 |
| Dedup | 13 |
| Pipeline | 8 |
| Model Adapters | 28 |
| Inference Engine | 12 |
| CLI | 16 |
| **Total** | **138** |

The test suite covers lazy evaluation, schema enforcement,
error recovery, generator cleanup, mutable state isolation,
model interchangeability, prediction validation, and
end-to-end integration.

## Project Structure

```text
trickle/
├── benchmarks/
│   ├── benchmark.py
│   ├── generate_dataset.py
│   └── results.json
├── src/
│   └── trickle/
│       ├── __init__.py
│       ├── adapters.py
│       ├── cli.py
│       ├── config.py
│       ├── exceptions.py
│       ├── inference.py
│       ├── load.py
│       ├── pipeline.py
│       ├── protocols.py
│       ├── schema.py
│       ├── transforms.py
│       └── validation.py
├── tests/
├── LICENSE
├── README.md
├── pyproject.toml
└── requirements-dev.lock
```

## Design Principles

- **Streaming First** — Avoid unnecessary materialization.
- **Composition Over Complexity** — Build workflows from small,
  independently testable components.
- **Dependency Inversion** — Depend on contracts rather than
  concrete model implementations.
- **Explicit Error Handling** — Make failures visible and actionable.
- **Minimal Dependencies** — Keep the runtime lightweight.
- **Predictable Resource Usage** — Bound configurable processing state.

## Known Limitations

- JSONL is currently the only supported dataset format.
- Schema validation supports basic Python types.
- Deduplication uses a bounded FIFO window, not global deduplication.
- Processing is synchronous.
- Model inference is available through the Python API, not the CLI.
- Existing output files may be overwritten.
- Output files may contain partial results if processing fails.
- Memory usage depends on record size, batch size, deduplication
  window, and user-defined components.
- The import name `trickle` may conflict with other installed packages
  that expose the same module name.

## Contributing

Issues, suggestions, and pull requests are welcome.

Before submitting changes, install the development dependencies
and run the test suite:

```bash
pip install -e ".[dev]"
python -m pytest
```

## License

Trickle is released under the [MIT License](LICENSE).

## Author

**Caner Çakır**

- [GitHub](https://github.com/ccakirr)
- [LinkedIn](https://www.linkedin.com/in/ccakirr/)
- [Website](https://www.ccakir.com.tr/)

---

**Trickle — Small footprint. Large-scale processing.**
