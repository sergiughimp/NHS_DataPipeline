from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import re
import pandas as pd

from .abc import DataStep


@dataclass(frozen=True)
class StandardizeColumnsStep(DataStep):
    """Normalize column names for reliable downstream processing."""

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        cols: list[str] = []
        for c in out.columns:
            c = c.strip().lower()
            c = c.replace("&", "and")
            c = re.sub(r"[^\w]+", "_", c)
            c = re.sub(r"_+", "_", c).strip("_")
            cols.append(c)
        out.columns = cols
        return out


@dataclass(frozen=True)
class CleanPeriodStep(DataStep):
    """Remove 'MSitAE-' prefix and normalize period strings to 'Month-YYYY' (Title case month)."""

    period_col: str = "period"

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        if self.period_col not in out.columns:
            return out

        s = out[self.period_col].astype(str).str.strip()
        s = s.str.replace(r"^MSitAE-", "", regex=True)
        s = s.str.replace(
            r"^([A-Za-z]+)-(\d{4})$",
            lambda m: f"{m.group(1).title()}-{m.group(2)}",
            regex=True,
        )
        out[self.period_col] = s
        return out


@dataclass(frozen=True)
class RemoveTotalsRowsStep(DataStep):
    """Remove rows that represent totals (case-insensitive)."""

    token: str = "Total"

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()

        candidate_cols = [c for c in ["org_name", "org_code", "parent_org", "period"] if c in out.columns]
        if candidate_cols:
            mask = out[candidate_cols].astype(str).apply(
                lambda s: s.str.contains(self.token, case=False, na=False)
            ).any(axis=1)
        else:
            mask = out.apply(
                lambda row: row.astype(str).str.contains(self.token, case=False, na=False).any(),
                axis=1,
            )
        return out.loc[~mask].reset_index(drop=True)


@dataclass(frozen=True)
class CoerceNumericStep(DataStep):
    """Coerce non-id columns to numeric where possible (keeps ids as-is)."""

    id_cols: tuple[str, ...] = ("period", "org_code", "parent_org", "org_name")

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for col in out.columns:
            if col in self.id_cols:
                continue
            if out[col].dtype == "object":
                out[col] = pd.to_numeric(out[col], errors="coerce")
        return out


@dataclass(frozen=True)
class DropDuplicatesStep(DataStep):
    """Drop duplicated rows. If subset not provided, choose a sensible default key."""

    subset: Optional[list[str]] = None

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        subset = self.subset
        if subset is None:
            if {"period", "org_code"}.issubset(df.columns):
                subset = ["period", "org_code"]
            elif {"period", "org_name"}.issubset(df.columns):
                subset = ["period", "org_name"]
        return df.drop_duplicates(subset=subset).reset_index(drop=True)


@dataclass(frozen=True)
class FillMissingNumericStep(DataStep):
    """Fill missing numeric values using a strategy: zero/mean/median."""

    strategy: str = "zero"

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        numeric_cols = out.select_dtypes(include="number").columns

        if self.strategy == "zero":
            out[numeric_cols] = out[numeric_cols].fillna(0)
        elif self.strategy == "mean":
            out[numeric_cols] = out[numeric_cols].apply(lambda s: s.fillna(s.mean()))
        elif self.strategy == "median":
            out[numeric_cols] = out[numeric_cols].apply(lambda s: s.fillna(s.median()))
        else:
            raise ValueError("strategy must be one of: 'zero', 'mean', 'median'")

        return out


@dataclass(frozen=True)
class SortByPeriodMonthYearStep(DataStep):
    """Sort by period Month-Year (e.g., February-2025) descending."""

    period_col: str = "period"

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        if self.period_col not in out.columns:
            return out.reset_index(drop=True)

        helper = "_period_date"
        out[helper] = pd.to_datetime(out[self.period_col], format="%B-%Y", errors="coerce")
        out = out.sort_values(by=helper, ascending=False).drop(columns=[helper])
        return out.reset_index(drop=True)


@dataclass(frozen=True)
class ValidateBasicRulesStep(DataStep):
    """Non-failing validation. Writes a small report to df.attrs['quality_report']."""

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        issues: list[str] = []

        num = out.select_dtypes(include="number")
        if not num.empty and (num < 0).any().any():
            issues.append("Found negative values in numeric columns.")

        att_cols = [
            "a_and_e_attendances_type_1",
            "a_and_e_attendances_type_2",
            "a_and_e_attendances_other_a_and_e_department",
        ]
        over_cols = [
            "attendances_over_4hrs_type_1",
            "attendances_over_4hrs_type_2",
            "attendances_over_4hrs_other_department",
        ]
        if set(att_cols).issubset(out.columns) and set(over_cols).issubset(out.columns):
            total_att = out[att_cols].fillna(0).sum(axis=1)
            total_over = out[over_cols].fillna(0).sum(axis=1)
            if (total_over > total_att).any():
                issues.append("Some rows have over_4hrs_total > total_attendances (data inconsistency).")

        out.attrs["quality_report"] = {"issues": issues, "issue_count": len(issues)}
        return out