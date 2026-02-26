from __future__ import annotations

import pandas as pd


def _parse_period_to_date(period_series: pd.Series) -> pd.Series:
    """Parse 'Month-YYYY' into datetime, robust to uppercase months."""
    s = period_series.astype(str).str.strip()
    s = s.str.replace(r"^MSitAE-", "", regex=True)
    s = s.str.replace(
        r"^([A-Za-z]+)-(\d{4})$",
        lambda m: f"{m.group(1).title()}-{m.group(2)}",
        regex=True,
    )
    return pd.to_datetime(s, format="%B-%Y", errors="coerce")


def build_monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate numeric columns by month ('period').

    Robust version:
    - normalises 'period' (removes MSitAE-, fixes uppercase month)
    - coerces non-key columns to numeric so they are included in groupby sums
    """
    if "period" not in df.columns:
        raise ValueError("Missing required column: 'period'")

    tmp = df.copy()

    # Clean/normalise 'period' and parse to datetime for sorting
    tmp["period"] = tmp["period"].astype(str).str.strip().str.replace(r"^MSitAE-", "", regex=True)
    tmp["_period_date"] = _parse_period_to_date(tmp["period"])

    # Convert non-key columns to numeric when possible
    key_cols = {"period", "_period_date", "org_code", "parent_org", "org_name"}
    for col in tmp.columns:
        if col not in key_cols:
            tmp[col] = pd.to_numeric(tmp[col], errors="coerce")

    numeric_cols = tmp.select_dtypes(include="number").columns

    monthly = (
        tmp.groupby(["period", "_period_date"], as_index=False)[numeric_cols]
        .sum(min_count=1)
        .sort_values("_period_date", ascending=False)
        .drop(columns=["_period_date"])
        .reset_index(drop=True)
    )
    return monthly


def add_kpis(monthly: pd.DataFrame) -> pd.DataFrame:
    """Add useful KPIs for NHS A&E analysis (tolerant to naming variations)."""
    out = monthly.copy()

    def find_first(patterns: list[str]) -> str | None:
        cols = list(out.columns)
        for p in patterns:
            for c in cols:
                if p in c:
                    return c
        return None

    # 1) TOTAL ATTENDANCES
    total_col = find_first(
        [
            "total_attendances",
            "total_a&e_attendances",
            "total_a_and_e_attendances",
            "total_ae_attendances",
        ]
    )

    if total_col:
        out["total_attendances"] = pd.to_numeric(out[total_col], errors="coerce").fillna(0)
    else:
        a1 = find_first(["attendances_type_1", "type_1_attendances"])
        a2 = find_first(["attendances_type_2", "type_2_attendances"])
        ao = find_first(
            [
                "attendances_other_a&e",
                "attendances_other_a_and_e",
                "attendances_other_department",
                "attendances_other",
            ]
        )

        def not_over4(name: str | None) -> str | None:
            if name and "over_4hrs" not in name:
                return name
            return None

        a1, a2, ao = not_over4(a1), not_over4(a2), not_over4(ao)

        if a1 and a2 and ao:
            out["total_attendances"] = (
                pd.to_numeric(out[a1], errors="coerce").fillna(0)
                + pd.to_numeric(out[a2], errors="coerce").fillna(0)
                + pd.to_numeric(out[ao], errors="coerce").fillna(0)
            )

    # 2) OVER 4 HOURS TOTAL + BREACH RATE
    o41 = find_first(["attendances_over_4hrs_type_1", "over_4hrs_type_1"])
    o42 = find_first(["attendances_over_4hrs_type_2", "over_4hrs_type_2"])
    o4o = find_first(["attendances_over_4hrs_other", "over_4hrs_other"])

    if "total_attendances" in out.columns and o41 and o42 and o4o:
        out["over_4hrs_total"] = (
            pd.to_numeric(out[o41], errors="coerce").fillna(0)
            + pd.to_numeric(out[o42], errors="coerce").fillna(0)
            + pd.to_numeric(out[o4o], errors="coerce").fillna(0)
        )
        denom = out["total_attendances"].replace(0, pd.NA)
        out["breach_rate_pct"] = (out["over_4hrs_total"] / denom) * 100

    return out