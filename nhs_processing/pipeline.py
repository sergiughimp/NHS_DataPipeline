from __future__ import annotations

from typing import Optional
import pandas as pd

from .abc import DataStep


class DataPipeline:
    """A pipeline that chains multiple DataStep transformations."""

    def __init__(self, steps: Optional[list[DataStep]] = None):
        self._steps: list[DataStep] = steps or []

    def add_step(self, step: DataStep) -> "DataPipeline":
        """Add a step to the pipeline (supports chaining)."""
        self._steps.append(step)
        return self

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run all steps in sequence."""
        result = df
        for step in self._steps:
            result = step.process(result)
        return result