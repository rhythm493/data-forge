from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    id: str
    title: str
    body: str
    metadata: dict[str, object]


class Ingestor(ABC):
    @abstractmethod
    def read(self) -> list[Record]: ...
