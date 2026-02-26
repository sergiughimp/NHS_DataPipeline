from pathlib import Path

from nhs_processing import DataProcessingPipeline
import matplotlib.pyplot as plt
import altair as alt

# Ensure Altair renders properly
alt.renderers.enable("default")


def main() -> None:
    # Create reports folder if it doesn't exist
    reports_path = Path("reports")
    reports_path.mkdir(exist_ok=True)

    # Build and run pipeline
    pipeline = (
        DataProcessingPipeline()
        .load_folder_and_combine(
            "dataNHS",
            output_file="nhs_combined_2024_2025.csv",
        )
        .configure_default_nhs_preprocessing()
        .run()
    )

    print("\nData ready. Saving visualisations...\n")

    # 1️⃣ Total Attendances + Rolling Average
    attendances_rolling_chart = pipeline.chart_time_series_rolling()
    attendances_rolling_chart.save(
        reports_path / "01_attendances_rolling_average.html"
    )

    # 2️⃣ 4-Hour Breach Rate Trend
    breach_rate_trend_chart = pipeline.chart_breach_rate()
    breach_rate_trend_chart.save(
        reports_path / "02_breach_rate_trend.html"
    )

    # 3️⃣ Dual-Axis: Attendances vs Breach Rate
    attendance_vs_breach_chart = (
        pipeline.chart_dual_axis_attendance_vs_breach()
    )
    attendance_vs_breach_chart.write_html(
        reports_path / "03_attendance_vs_breach_dual_axis.html"
    )

    # 4️⃣ Correlation Heatmap
    correlation_heatmap_figure = pipeline.chart_correlation_heatmap()
    correlation_heatmap_figure.savefig(
        reports_path / "04_correlation_heatmap.png",
        bbox_inches="tight",
        dpi=300,
    )
    plt.close()

    print("All visualisations saved inside the 'reports' folder.")


if __name__ == "__main__":
    main()