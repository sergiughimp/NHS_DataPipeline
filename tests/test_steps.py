from __future__ import annotations

import pandas as pd
from nhs_processing.steps import (
    CleanPeriodStep,
    DropDuplicatesStep,
    FillMissingNumericStep,
    RemoveTotalsRowsStep,
)


def test_period_normalization_uppercase():
    df = pd.DataFrame({"period": ["JANUARY-2025", "MSitAE-FEBRUARY-2025"]})
    out = CleanPeriodStep().process(df)
    assert out["period"].tolist() == ["January-2025", "February-2025"]


def test_drop_duplicates_default_key():
    df = pd.DataFrame(
        {"period": ["January-2025", "January-2025"], "org_code": ["A1", "A1"], "x": [1, 2]}
    )
    out = DropDuplicatesStep().process(df)
    assert len(out) == 1


def test_fill_missing_numeric_zero():
    df = pd.DataFrame({"x": [1.0, None]})
    out = FillMissingNumericStep(strategy="zero").process(df)
    assert out["x"].isna().sum() == 0
    assert out.loc[1, "x"] == 0


def test_remove_totals_rows():
    df = pd.DataFrame({"period": ["January-2025", "Total"], "x": [1, 999]})
    out = RemoveTotalsRowsStep(token="Total").process(df)
    assert len(out) == 1