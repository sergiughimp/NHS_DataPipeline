from __future__ import annotations

import logging
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)


def load_single_file(file_path: str) -> pd.DataFrame:
    """Load a single CSV file from a given file path."""
    return pd.read_csv(file_path)


def load_and_combine_folder(folder_path: str, output_file: str) -> pd.DataFrame:
    """Load all CSVs in folder, align columns, clean period, remove totals, sort by month.

    Output is saved to output_file (e.g., nhs_combined_2024_2025.csv).
    """
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")

    csv_files = sorted([p for p in folder.iterdir() if p.suffix.lower() == ".csv"])
    logger.info("Found %d CSV files in %s", len(csv_files), folder)

    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in: {folder}")

    def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out.columns = [c.strip().lower().replace(" ", "_") for c in out.columns]
        return out

    combined_df = pd.DataFrame()

    for path in csv_files:
        df = pd.read_csv(path)
        df = standardize_columns(df)

        # Remove 'MSitAE-' prefix if present
        if "period" in df.columns:
            df["period"] = df["period"].astype(str).str.replace(r"^MSitAE-", "", regex=True)

        if combined_df.empty:
            combined_df = df
        else:
            missing_cols = set(combined_df.columns) - set(df.columns)
            for col in missing_cols:
                df[col] = pd.NA
            df = df[combined_df.columns]
            combined_df = pd.concat([combined_df, df], ignore_index=True)

    # Remove 'Total' rows (prefer label columns)
    possible_cols = [c for c in ["org_name", "org_code", "parent_org", "period"] if c in combined_df.columns]
    if possible_cols:
        mask = combined_df[possible_cols].astype(str).apply(
            lambda s: s.str.contains("Total", case=False, na=False)
        ).any(axis=1)
        combined_df = combined_df.loc[~mask].reset_index(drop=True)
    else:
        mask = combined_df.apply(
            lambda row: row.astype(str).str.contains("Total", case=False, na=False).any(),
            axis=1,
        )
        combined_df = combined_df.loc[~mask].reset_index(drop=True)

    # Sort newest first using period (robust to JANUARY-2025 / January-2025)
    if "period" in combined_df.columns:
        tmp = combined_df["period"].astype(str).str.strip()
        tmp = tmp.str.replace(r"^MSitAE-", "", regex=True)
        tmp = tmp.str.replace(
            r"^([A-Za-z]+)-(\d{4})$",
            lambda m: f"{m.group(1).title()}-{m.group(2)}",
            regex=True,
        )
        combined_df["_period_date"] = pd.to_datetime(tmp, format="%B-%Y", errors="coerce")
        combined_df = combined_df.sort_values(by="_period_date", ascending=False).drop(columns=["_period_date"])

    combined_df.to_csv(output_file, index=False)
    logger.info("Combined CSV saved as %s", output_file)

    return combined_df.reset_index(drop=True)