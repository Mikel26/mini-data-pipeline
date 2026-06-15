"""Abstract base class shared by all source extractors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar, Generic, TypeVar

T = TypeVar("T")


class BaseExtractor(ABC, Generic[T]):
    """Base for source extractors.

    Subclasses set ``source`` and implement ``extract`` returning the parsed
    JSON payload (a ``dict`` for FX, a ``list[dict]`` for crypto).
    """

    source: ClassVar[str] = "base"

    @abstractmethod
    def extract(self) -> T:
        """Fetch and return the raw JSON payload from the source API."""
        raise NotImplementedError
