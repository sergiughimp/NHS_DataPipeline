from __future__ import annotations

import pandas as pd
import altair as alt


def _base_altair_theme() -> None:
    """Enable a minimal Altair theme/renderer."""
    alt.themes.enable("none")
    alt.renderers.enable("default")


def _period_date(df: pd.DataFrame) -> pd.Series:
    s = df["period"].astype(str).str.strip()
    s = s.str.replace(r"^MSitAE-", "", regex=True)
    s = s.str.replace(
        r"^([A-Za-z]+)-(\d{4})$",
        lambda m: f"{m.group(1).title()}-{m.group(2)}",
        regex=True,
    )
    return pd.to_datetime(s, format="%B-%Y", errors="coerce")


def chart_time_series_rolling(monthly: pd.DataFrame):
    """Altair: Total attendances + 3-month rolling average (interactive)."""
    _base_altair_theme()

    if "period" not in monthly.columns:
        raise ValueError("monthly must contain 'period'")

    df = monthly.copy()

    if "total_attendances" not in df.columns:
        cols = set(df.columns)
        direct_total = next(
            (c for c in cols if c in {"total_attendances", "total_a&e_attendances", "total_a_and_e_attendances"}),
            None,
        )
        if direct_total:
            df["total_attendances"] = pd.to_numeric(df[direct_total], errors="coerce").fillna(0)
        else:
            def pick(sub: str, avoid: str = "over_4hrs") -> str | None:
                for c in df.columns:
                    if sub in c and avoid not in c:
                        return c
                return None

            a1 = pick("attendances_type_1")
            a2 = pick("attendances_type_2")
            ao = pick("attendances_other")

            if a1 and a2 and ao:
                df["total_attendances"] = (
                    pd.to_numeric(df[a1], errors="coerce").fillna(0)
                    + pd.to_numeric(df[a2], errors="coerce").fillna(0)
                    + pd.to_numeric(df[ao], errors="coerce").fillna(0)
                )

    if "total_attendances" not in df.columns:
        raise ValueError(
            "monthly must contain 'total_attendances' OR attendance columns like "
            "'...attendances_type_1', '...attendances_type_2', '...attendances_other'. "
            f"Available columns: {sorted(df.columns)}"
        )

    df["period_date"] = pd.to_datetime(df["period"], format="%B-%Y", errors="coerce")
    df = df.dropna(subset=["period_date"]).sort_values("period_date")
    df["rolling_3m"] = df["total_attendances"].rolling(window=3, min_periods=1).mean()

    hover = alt.selection_point(
        name="hover_att",
        fields=["period_date"],
        nearest=True,
        on="mouseover",
        empty=False,
        clear="mouseout",
    )

    base = alt.Chart(df).encode(
        x=alt.X("period_date:T", title="Month", axis=alt.Axis(format="%b %Y", labelAngle=-35)),
        tooltip=[
            alt.Tooltip("period:N", title="Period"),
            alt.Tooltip("total_attendances:Q", title="Attendances", format=",.0f"),
            alt.Tooltip("rolling_3m:Q", title="3M Rolling Avg", format=",.0f"),
        ],
    )

    raw_line = base.mark_line().encode(y=alt.Y("total_attendances:Q", title="Attendances"))
    rolling_line = base.mark_line(strokeDash=[6, 4]).encode(y="rolling_3m:Q")

    points = (
        base.mark_point(size=70)
        .encode(y="total_attendances:Q", opacity=alt.condition(hover, alt.value(1), alt.value(0)))
        .add_params(hover)
    )

    rule = base.mark_rule().encode(x="period_date:T", opacity=alt.condition(hover, alt.value(0.35), alt.value(0)))

    return (
        (raw_line + rolling_line + points + rule)
        .properties(
            title="Total A&E Attendances (Monthly) with 3-Month Rolling Average",
            width="container",
            height=520,
        )
        .interactive()
    )


def chart_breach_rate(monthly: pd.DataFrame):
    """Altair: Breach rate (%) + rolling + target line (interactive)."""
    _base_altair_theme()

    required = {"period", "breach_rate_pct"}
    if not required.issubset(monthly.columns):
        raise ValueError("monthly must contain 'period' and 'breach_rate_pct'")

    df = monthly.copy()
    df["period_date"] = _period_date(df)
    df = df.dropna(subset=["period_date"]).sort_values("period_date")
    df["breach_rate_rolling_3m"] = df["breach_rate_pct"].rolling(window=3, min_periods=1).mean()

    target_breach_pct = 5.0

    hover = alt.selection_point(
        name="hover_br",
        fields=["period_date"],
        nearest=True,
        on="mouseover",
        empty=False,
        clear="mouseout",
    )

    base = alt.Chart(df).encode(
        x=alt.X("period_date:T", title="Month", axis=alt.Axis(format="%b %Y", labelAngle=-35)),
        tooltip=[
            alt.Tooltip("period:N", title="Period"),
            alt.Tooltip("breach_rate_pct:Q", title="Breach rate (%)", format=".2f"),
            alt.Tooltip("breach_rate_rolling_3m:Q", title="3M Rolling (%)", format=".2f"),
        ],
    )

    breach_line = base.mark_line().encode(y=alt.Y("breach_rate_pct:Q", title="Breach rate (%)"))
    rolling_line = base.mark_line(strokeDash=[6, 4]).encode(y="breach_rate_rolling_3m:Q")

    target_rule = alt.Chart(pd.DataFrame({"y": [target_breach_pct]})).mark_rule(strokeDash=[4, 4]).encode(y="y:Q")
    target_label = (
        alt.Chart(pd.DataFrame({"y": [target_breach_pct], "label": [f"Target ≤ {target_breach_pct:.0f}%"]}))
        .mark_text(align="left", dx=8, dy=-8)
        .encode(y="y:Q", text="label:N")
    )

    points = (
        base.mark_point(size=70)
        .encode(y="breach_rate_pct:Q", opacity=alt.condition(hover, alt.value(1), alt.value(0)))
        .add_params(hover)
    )

    rule = base.mark_rule().encode(x="period_date:T", opacity=alt.condition(hover, alt.value(0.35), alt.value(0)))

    return (
        (breach_line + rolling_line + target_rule + target_label + points + rule)
        .properties(
            title="4-Hour Breach Rate (%) Over Time with Target + 3-Month Rolling Trend",
            width="container",
            height=520,
        )
        .interactive()
    )


def chart_dual_axis_attendance_vs_breach(monthly: pd.DataFrame):
    """Plotly: Dual-axis (attendances vs breach rate)."""
    import plotly.graph_objects as go

    required = {"total_attendances", "breach_rate_pct", "period"}
    if not required.issubset(monthly.columns):
        raise ValueError("monthly must contain total_attendances, breach_rate_pct, period")

    df = monthly.copy()
    df["period_date"] = _period_date(df)
    df = df.dropna(subset=["period_date"]).sort_values("period_date")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["period_date"], y=df["total_attendances"], name="Total attendances"))
    fig.add_trace(go.Scatter(x=df["period_date"], y=df["breach_rate_pct"], name="Breach rate (%)", yaxis="y2"))

    fig.update_layout(
        title="Attendances vs Breach Rate (%)",
        xaxis_title="Month",
        yaxis=dict(title="Total attendances"),
        yaxis2=dict(title="Breach rate (%)", overlaying="y", side="right"),
        hovermode="x unified",
    )
    return fig


def chart_correlation_heatmap(df: pd.DataFrame):
    """Seaborn: Correlation heatmap of numeric columns."""
    import matplotlib.pyplot as plt
    import seaborn as sns

    corr = df.select_dtypes(include="number").corr()
    fig = plt.figure()
    sns.heatmap(corr, annot=False)
    plt.title("Correlation Heatmap (Numeric Columns)")
    return fig


def chart_pressure_vs_performance(monthly: pd.DataFrame):
    """Plotly: Scatter (Attendances vs Breach rate)."""
    import plotly.express as px

    required = {"period", "total_attendances", "breach_rate_pct"}
    if not required.issubset(monthly.columns):
        raise ValueError("monthly must contain period, total_attendances, breach_rate_pct")

    df = monthly.copy()
    df["period_date"] = _period_date(df)
    df = df.dropna(subset=["period_date"]).sort_values("period_date")

    return px.scatter(
        df,
        x="total_attendances",
        y="breach_rate_pct",
        hover_name="period",
        title="Pressure vs Performance: Attendances vs Breach Rate (%)",
        labels={"total_attendances": "Total attendances", "breach_rate_pct": "Breach rate (%)"},
    )