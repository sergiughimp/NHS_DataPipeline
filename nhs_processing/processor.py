from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
import pandas as pd

from .analysis import add_kpis, build_monthly_summary
from .loader import load_and_combine_folder, load_single_file
from .pipeline import DataPipeline
from .steps import (
    CleanPeriodStep,
    CoerceNumericStep,
    DropDuplicatesStep,
    FillMissingNumericStep,
    RemoveTotalsRowsStep,
    SortByPeriodMonthYearStep,
    StandardizeColumnsStep,
    ValidateBasicRulesStep,
)


@dataclass
class DataProcessingPipeline:
    """End-to-end pipeline: loading, preprocessing, analysis, visualisation.

    Designed to be imported and used from notebooks/scripts.
    """

    preprocessing: DataPipeline = field(default_factory=DataPipeline)
    _raw_df: Optional[pd.DataFrame] = field(default=None, init=False, repr=False)
    _processed_df: Optional[pd.DataFrame] = field(default=None, init=False, repr=False)

    # --------------------
    # 1) DATA LOADING
    # --------------------
    def load_data(self, file_path: str) -> "DataProcessingPipeline":
        """Load data from a given file path (CSV)."""
        self._raw_df = load_single_file(file_path)
        return self

    def load_folder_and_combine(
        self,
        folder_path: str,
        output_file: str = "nhs_combined_2024_2025.csv",
    ) -> "DataProcessingPipeline":
        """Load all monthly CSV files from a folder and combine into one DataFrame."""
        self._raw_df = load_and_combine_folder(folder_path, output_file=output_file)
        return self

    # --------------------
    # 2) PREPROCESS CONFIG
    # --------------------
    def configure_default_nhs_preprocessing(self) -> "DataProcessingPipeline":
        """Configure default preprocessing steps for the NHS A&E dataset."""
        self.preprocessing = (
            DataPipeline()
            .add_step(StandardizeColumnsStep())
            .add_step(CleanPeriodStep(period_col="period"))
            .add_step(RemoveTotalsRowsStep(token="Total"))
            .add_step(CoerceNumericStep())
            .add_step(DropDuplicatesStep())
            .add_step(FillMissingNumericStep(strategy="zero"))
            .add_step(SortByPeriodMonthYearStep(period_col="period"))
            .add_step(ValidateBasicRulesStep())
        )
        return self

    def add_step(self, step) -> "DataProcessingPipeline":
        """Add a custom preprocessing step."""
        self.preprocessing.add_step(step)
        return self

    def run(self) -> "DataProcessingPipeline":
        """Run preprocessing steps on the loaded data."""
        if self._raw_df is None:
            raise ValueError("No data loaded. Use load_data() or load_folder_and_combine() first.")
        self._processed_df = self.preprocessing.process(self._raw_df)
        return self

    # --------------------
    # 3) ACCESSORS
    # --------------------
    def get_raw_df(self) -> pd.DataFrame:
        """Return the raw DataFrame."""
        if self._raw_df is None:
            raise ValueError("No data loaded.")
        return self._raw_df.copy()

    def get_processed_df(self) -> pd.DataFrame:
        """Return the processed DataFrame."""
        if self._processed_df is None:
            raise ValueError("Pipeline not run yet. Call run() first.")
        return self._processed_df.copy()

    def get_monthly_summary(self) -> pd.DataFrame:
        """Return monthly aggregated summary with KPIs (if available)."""
        monthly = build_monthly_summary(self.get_processed_df())
        return add_kpis(monthly)

    # --------------------
    # 4) VISUALISATIONS
    # --------------------
    def chart_time_series_rolling(self):
        from .visualisation import chart_time_series_rolling
        return chart_time_series_rolling(self.get_monthly_summary())

    def chart_breach_rate(self):
        from .visualisation import chart_breach_rate
        return chart_breach_rate(self.get_monthly_summary())

    def chart_dual_axis_attendance_vs_breach(self):
        from .visualisation import chart_dual_axis_attendance_vs_breach
        return chart_dual_axis_attendance_vs_breach(self.get_monthly_summary())

    def chart_correlation_heatmap(self):
        from .visualisation import chart_correlation_heatmap
        return chart_correlation_heatmap(self.get_processed_df())

    def chart_pressure_vs_performance(self):
        from .visualisation import chart_pressure_vs_performance
        return chart_pressure_vs_performance(self.get_monthly_summary())