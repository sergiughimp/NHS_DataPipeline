from __future__ import annotations

from abc import ABC, abstractmethod
import pandas as pd


class DataStep(ABC):
    """Abstract base class for a single pipeline step."""

    @abstractmethod
    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform df and return the result."""
        raise NotImplementedError