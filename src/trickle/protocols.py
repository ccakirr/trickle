from typing import Protocol, Any
from collections.abc import Iterable, Iterator


class Transform(Protocol):
    def transform(self, records: Iterable) -> Iterator:
        ...


class ModelProtocol(Protocol):
    def predict(self, batch: list[Any]) -> list[Any]:
        ...

    def metadata() -> dict[str, Any]:
        ...
