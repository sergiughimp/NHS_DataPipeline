# NHS A&E Data Processing Pipeline (2024–2025)

A modular Python library for loading, cleaning, analysing, and visualising NHS **A&E Attendances and Emergency Admissions (2024–25)** data.

Built for the **Advanced Programming with Data** coursework, this library follows a clean, extensible architecture and is designed to be imported directly into a Jupyter Notebook or other analysis environments.

---

## Purpose

This project provides a reusable data processing framework that enables analysts to:

- Combine multiple monthly NHS CSV files into a unified dataset
- Apply consistent and validated preprocessing steps
- Generate monthly KPI summaries
- Produce professional visualisations for reporting and analysis

The system ensures **reproducibility, modularity, and analytical clarity**.

---

## Architecture Overview

The project follows the **Pipeline Pattern**.

Each preprocessing operation is implemented as a small, focused class that follows a common interface:

```python
class DataStep:
    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        ...
```

These steps are chained together using a `DataPipeline`, creating a structured and extensible processing flow.

### Why this matters

- Encourages separation of concerns
- Improves testability
- Makes extensions easy (add new `DataStep` without modifying the pipeline engine)
- Promotes reusable analytical workflows

---

## Project Structure

### `nhs_processing/loader.py`

Handles file ingestion:

- Load a single CSV
- Combine a folder of monthly CSV files
- Ensure consistent schema before preprocessing

---

### `nhs_processing/steps.py`

Contains modular preprocessing components:

- Standardise column names
- Clean period strings (handles `MSitAE-` prefix and uppercase months)
- Remove "Total" rows
- Convert numeric columns safely
- Remove duplicate rows
- Fill missing numeric values
- Sort chronologically
- Attach validation report to `df.attrs["quality_report"]`

Each step performs one clearly defined transformation.

---

### `nhs_processing/analysis.py`

Builds monthly aggregated summaries and KPIs:

- `total_attendances`
- `over_4hrs_total`
- `breach_rate_pct`

This module converts raw operational data into decision-ready metrics.

---

### `nhs_processing/visualisation.py`

Provides multiple charting approaches using:

- Altair
- Plotly
- Matplotlib
- Seaborn

Designed for both exploratory analysis and executive reporting.

---

### `nhs_processing/processor.py`

High-level API — `DataProcessingPipeline` — that performs the full workflow:

```
Load → Preprocess → Aggregate → Visualise
```

This simplifies notebook usage and keeps analysis scripts clean.

---

##  Visualisations

### 1. Total Attendances + 3-Month Rolling Average (Altair)

**What it shows:** Monthly demand with a smoothed trend to highlight seasonality and peaks.

**Impact:** Supports capacity planning and identification of sustained pressure periods.

---

### 2. 4-Hour Breach Rate Trend + Target Line (Altair)

**What it shows:** Performance over time, rolling average trend, and comparison against policy target.

**Impact:** Helps assess service quality stability and detect deterioration or improvement phases.

---

### 3. Dual-Axis: Attendances vs Breach Rate (Plotly)

**What it shows:** Demand and performance simultaneously.

**Impact:** Makes it easier to evaluate whether performance issues correlate with rising demand.

---

### 4. Correlation Heatmap (Matplotlib/Seaborn)

**What it shows:** Relationships between numeric variables.

**Impact:** Supports exploratory analysis and hypothesis generation.

---

### 5. Pressure vs Performance Scatter (Plotly)

**What it shows:** Relationship between workload (attendances) and breach rate.

**Impact:** Reveals whether increased demand systematically reduces performance.

---

### Overall Analyst Value

These visual tools enable:

- Evidence-based reporting
- Identification of seasonal pressure
- Monitoring against service standards
- More consistent monthly dashboards
- Clear communication with stakeholders

---

## Testing

Unit tests validate individual steps and the full pipeline.

### Why Testing Matters

Each `DataStep` is independently testable (`process(df) → df`), preventing regressions when extending functionality.

### Validated behaviours include:

- Period cleaning
- Duplicate removal
- Missing value handling
- Totals row filtering
- KPI correctness

---

## Design Pattern Summary

The project implements the **Pipeline Pattern**:

- `DataStep` defines a common transformation interface
- Each preprocessing operation is modular and isolated
- `DataPipeline` chains transformations in order
- `DataProcessingPipeline` provides a clean end-to-end API

This design improves maintainability, reusability, scalability, and code clarity.

---

## Installation

It is recommended to use a virtual environment:

```bash
python -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows

pip install -r requirements.txt
```

### `requirements.txt`

```
pandas
altair
plotly
matplotlib
seaborn
pytest
```

---

## Extensibility

The pipeline can be extended by:

- Adding new `DataStep` classes
- Adding new KPIs in `analysis.py`
- Creating additional visualisations
- Integrating new NHS datasets
