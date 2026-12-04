from collections.abc import Callable, Iterable, Iterator, Hashable
from typing import Any
from trickle.exceptions import ConfigurationError
from collections import deque


class Filter():
    def __init__(self, predicate: Callable[[Any], bool]):
        if callable(predicate):
            self.predicate = predicate
        else:
            raise ConfigurationError(
                message="Predicate is not callable.",
                error_code="INVALID_PREDICATE"
            )

    def transform(self, records: Iterable) -> Iterator:
        for record in records:
            if self.predicate(record):
                yield record


class Map():
    def __init__(self, mapper: Callable[[Any], Any]):
        if callable(mapper):
            self.mapper = mapper
        else:
            raise ConfigurationError(
                message="Mapper is not callable.",
                error_code="INVALID_MAPPER"
            )

    def transform(self, records: Iterable) -> Iterator:
        for record in records:
            yield self.mapper(record)


class Batch():
    def __init__(self, batch_size: int):
        if type(batch_size) is int and batch_size > 0:
            self.batch_size = batch_size
        else:
            raise ConfigurationError(
                message="Batch size must be positive integer.",
                error_code="INVALID_BATCH_SIZE"
            )

    def transform(self, records: Iterable) -> Iterator:
        batch = []
        for record in records:
            batch.append(record)
            if len(batch) == self.batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


class Dedup():
    def __init__(self, key: Callable[[Any], Hashable], window_size):
        if callable(key):
            self.key = key
        else:
            raise ConfigurationError(
                message="Key is not callable.",
                error_code="INVALID_KEY"
            )

        if type(window_size) is int and window_size > 0:
            self.window_size = window_size
        else:
            raise ConfigurationError(
                message="Window size must be positive integer.",
                error_code="INVALID_WINDOW_SIZE"
            )

    def transform(self, records: Iterable) -> Iterator:
        seen = set()
        window = deque()

        for record in records:
            record_key = self.key(record)
            if record_key in seen:
                continue
            if len(window) >= self.window_size:
                old_key = window.popleft()
                seen.remove(old_key)

            window.append(record_key)
            seen.add(record_key)
            yield record
