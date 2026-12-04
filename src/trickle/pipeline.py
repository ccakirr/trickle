from trickle.protocols import Transform
from typing import Iterator, Iterable


class Pipeline():
    def __init__(self, transforms: list[Transform]):
        self.transforms = transforms.copy()

    def transform(self, records: Iterable) -> Iterator:
        records = iter(records)
        for transform in self.transforms:
            records = transform.transform(records)
        return records
