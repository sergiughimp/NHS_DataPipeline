from __future__ import annotations

from pathlib import Path
import logging
import matplotlib.pyplot as plt

from nhs_processing import DataProcessingPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def print_pipeline_summary(pipeline: DataProcessingPipeline) -> None:
    """Print a clean, human-friendly KPI summary to the terminal."""
    monthly = pipeline.get_monthly_summary()
    processed = pipeline.get_processed_df()

    print("\n" + "=" * 70)
    print("NHS A&E DATA PIPELINE SUMMARY (2024–2025)")
    print("=" * 70)

    print(f"📂 Total Rows Loaded:        {len(processed):,}")
    print(f"📅 Unique Months:            {monthly['period'].nunique()}")
    print(
        f"🏥 Unique Organisations:     {processed['org_code'].nunique() if 'org_code' in processed.columns else 'N/A'}"
    )

    if "total_attendances" in monthly.columns:
        print(f"👥 Total Attendances (Year): {monthly['total_attendances'].sum():,.0f}")
    else:
        print("👥 Total Attendances (Year): N/A (missing total_attendances)")

    if "breach_rate_pct" in monthly.columns:
        print(f"⏱️  Average 4hr Breach Rate:  {monthly['breach_rate_pct'].mean():.2f}%")
    else:
        print("⏱️  Average 4hr Breach Rate:  N/A (missing breach_rate_pct)")

    if "over_4hrs_total" in monthly.columns:
        print(f"🚨 Total >4hr Breaches:      {monthly['over_4hrs_total'].sum():,.0f}")
    else:
        print("🚨 Total >4hr Breaches:      N/A (missing over_4hrs_total)")

    print("-" * 70)

    preview_cols = ["period"]
    if "total_attendances" in monthly.columns:
        preview_cols.append("total_attendances")
    if "breach_rate_pct" in monthly.columns:
        preview_cols.append("breach_rate_pct")

    print("\n📊 Monthly Preview (latest 3):")
    try:
        print(monthly[preview_cols].head(3).to_string(index=False))
    except Exception:
        print("Preview unavailable (unexpected column format).")

    quality = processed.attrs.get("quality_report", {})
    if quality:
        print("\n🔎 Data Quality Report:")
        print(f"Issues Found: {quality.get('issue_count', 0)}")
        for issue in quality.get("issues", []):
            print(f" - {issue}")
    else:
        print("\n🔎 Data Quality Report: Not available")

    print("=" * 70 + "\n")


def main() -> None:
    reports_path = Path("reports")
    reports_path.mkdir(exist_ok=True)

    logger.info("Loading + preprocessing NHS A&E files...")
    pipeline = (
        DataProcessingPipeline()
        .load_folder_and_combine("dataNHS", output_file="nhs_combined_2024_2025.csv")
        .configure_default_nhs_preprocessing()
        .run()
    )

    logger.info("Data ready. Printing summary...")
    print_pipeline_summary(pipeline)

    logger.info("Generating charts...")
    attendances_rolling_chart = pipeline.chart_time_series_rolling()
    breach_rate_chart = pipeline.chart_breach_rate()
    dual_axis_chart = pipeline.chart_dual_axis_attendance_vs_breach()
    correlation_fig = pipeline.chart_correlation_heatmap()
    pressure_vs_perf_chart = pipeline.chart_pressure_vs_performance()

    logger.info("Saving charts to /reports ...")
    attendances_rolling_chart.save(
        reports_path / "01_attendances_rolling_average.html",
        embed_options={"actions": True},
    )
    breach_rate_chart.save(
        reports_path / "02_breach_rate_trend.html",
        embed_options={"actions": True},
    )
    dual_axis_chart.write_html(
        reports_path / "03_attendance_vs_breach_dual_axis.html",
        include_plotlyjs="cdn",
        config={"responsive": True, "scrollZoom": True},
    )
    pressure_vs_perf_chart.write_html(
        reports_path / "04_pressure_vs_performance.html",
        include_plotlyjs="cdn",
        config={"responsive": True, "scrollZoom": True},
    )
    correlation_fig.savefig(
        reports_path / "05_correlation_heatmap.png",
        bbox_inches="tight",
        dpi=300,
    )
    plt.close("all")

    print("✅ Done! Saved outputs to the 'reports' folder.")


if __name__ == "__main__":
    main()