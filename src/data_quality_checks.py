"""
Financial Data Quality Checks
Dataset: Daily OHLCV stock price data using Stooq's public CSV format.

Run examples:
    python src/data_quality_checks.py --input data/sample_aapl_prices_dirty.csv --output-dir reports
    python src/data_quality_checks.py --download-url "https://stooq.com/q/d/l/?s=aapl.us&i=d" --output-dir reports
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd

REQUIRED_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]
PRICE_COLUMNS = ["Open", "High", "Low", "Close"]


@dataclass
class CheckResult:
    check_name: str
    dimension: str
    severity: str
    issue_count: int
    affected_record_count: int
    description: str
    affected_records_sample: str


def load_dataset(input_path: Optional[str], download_url: Optional[str]) -> pd.DataFrame:
    """Load data from a local CSV file or public CSV URL."""
    if input_path:
        return pd.read_csv(input_path)
    if download_url:
        return pd.read_csv(download_url)
    raise ValueError("Provide either --input or --download-url.")


def sample_records(df: pd.DataFrame, max_rows: int = 10) -> str:
    """Return a compact JSON sample of affected records."""
    if df.empty:
        return "[]"
    safe = df.head(max_rows).copy()
    for col in safe.columns:
        safe[col] = safe[col].astype(str)
    return json.dumps(safe.to_dict(orient="records"), indent=2)


def add_result(
    results: List[CheckResult],
    check_name: str,
    dimension: str,
    severity: str,
    affected_df: pd.DataFrame,
    description: str,
    issue_count: Optional[int] = None,
) -> None:
    results.append(
        CheckResult(
            check_name=check_name,
            dimension=dimension,
            severity=severity,
            issue_count=int(issue_count if issue_count is not None else len(affected_df)),
            affected_record_count=int(len(affected_df)),
            description=description,
            affected_records_sample=sample_records(affected_df),
        )
    )


def run_quality_checks(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Run all data quality checks and return summary + issue details."""
    df = raw_df.copy()
    df["_row_number"] = range(2, len(df) + 2)  # CSV row numbers assuming row 1 is header

    results: List[CheckResult] = []
    issue_detail_frames: List[pd.DataFrame] = []

    # 1. Schema completeness: required columns exist.
    missing_columns = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    schema_issue_df = pd.DataFrame({"missing_column": missing_columns})
    add_result(
        results,
        "required_column_presence",
        "Completeness / Schema",
        "critical" if missing_columns else "pass",
        schema_issue_df,
        "Checks whether all required OHLCV columns exist: Date, Open, High, Low, Close, Volume.",
        issue_count=len(missing_columns),
    )

    # Stop checks safely if critical schema is missing.
    available_required = [c for c in REQUIRED_COLUMNS if c in df.columns]
    if not all(c in df.columns for c in REQUIRED_COLUMNS):
        summary = pd.DataFrame([asdict(r) for r in results])
        return summary, pd.DataFrame()

    # Preserve original values, then coerce types for validation.
    df["Date_parsed"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in PRICE_COLUMNS + ["Volume"]:
        df[f"{col}_numeric"] = pd.to_numeric(df[col], errors="coerce")

    # 2. Completeness: null / blank required fields.
    null_mask = df[available_required].isna() | (df[available_required].astype(str).apply(lambda s: s.str.strip()) == "")
    affected = df[null_mask.any(axis=1)]
    add_result(
        results,
        "required_field_completeness",
        "Completeness",
        "high" if len(affected) else "pass",
        affected[["_row_number"] + available_required],
        "Identifies rows with null or blank values in required financial fields.",
        issue_count=int(null_mask.sum().sum()),
    )

    # 3. Uniqueness: one record per trading date.
    dup_mask = df.duplicated(subset=["Date"], keep=False)
    affected = df[dup_mask].sort_values("Date")
    add_result(
        results,
        "duplicate_trading_dates",
        "Uniqueness",
        "high" if len(affected) else "pass",
        affected[["_row_number", "Date", "Open", "High", "Low", "Close", "Volume"]],
        "Checks whether the dataset has duplicate records for the same trading date.",
    )

    # 4. Date validity and chronological consistency.
    invalid_date = df[df["Date_parsed"].isna()]
    add_result(
        results,
        "date_format_validity",
        "Validity",
        "high" if len(invalid_date) else "pass",
        invalid_date[["_row_number", "Date"]],
        "Checks whether Date values can be parsed as valid dates.",
    )

    valid_dates = df.dropna(subset=["Date_parsed"]).copy()
    valid_dates["previous_date"] = valid_dates["Date_parsed"].shift(1)
    out_of_order = valid_dates[
        valid_dates["previous_date"].notna() & (valid_dates["Date_parsed"] < valid_dates["previous_date"])
    ]
    add_result(
        results,
        "chronological_order",
        "Consistency",
        "medium" if len(out_of_order) else "pass",
        out_of_order[["_row_number", "Date", "previous_date"]],
        "Checks whether rows are ordered chronologically by trading date.",
    )

    # 5. Numeric validity: prices positive and volume non-negative.
    numeric_invalid_mask = pd.Series(False, index=df.index)
    for col in PRICE_COLUMNS:
        numeric_invalid_mask |= df[f"{col}_numeric"].isna() | (df[f"{col}_numeric"] <= 0)
    numeric_invalid_mask |= df["Volume_numeric"].isna() | (df["Volume_numeric"] < 0)
    affected = df[numeric_invalid_mask]
    add_result(
        results,
        "numeric_domain_validity",
        "Validity",
        "critical" if len(affected) else "pass",
        affected[["_row_number", "Date", "Open", "High", "Low", "Close", "Volume"]],
        "Validates that OHLC prices are positive numeric values and Volume is a non-negative numeric value.",
    )

    # 6. OHLC logical consistency.
    ohlc_mask = (
        (df["High_numeric"] < df[["Open_numeric", "Low_numeric", "Close_numeric"]].max(axis=1))
        | (df["Low_numeric"] > df[["Open_numeric", "High_numeric", "Close_numeric"]].min(axis=1))
    )
    affected = df[ohlc_mask]
    add_result(
        results,
        "ohlc_price_consistency",
        "Consistency",
        "critical" if len(affected) else "pass",
        affected[["_row_number", "Date", "Open", "High", "Low", "Close"]],
        "Checks that High is at least Open/Low/Close and Low is at most Open/High/Close.",
    )

    # 7. Reasonableness / accuracy proxy: unusually large close-to-close movement.
    ordered = df.dropna(subset=["Date_parsed", "Close_numeric"]).sort_values("Date_parsed").copy()
    ordered["previous_close"] = ordered["Close_numeric"].shift(1)
    ordered["close_pct_change"] = (ordered["Close_numeric"] / ordered["previous_close"] - 1).abs()
    spike_threshold = 0.20
    affected = ordered[ordered["close_pct_change"] > spike_threshold]
    add_result(
        results,
        "close_price_outlier_check",
        "Accuracy / Reasonableness",
        "medium" if len(affected) else "pass",
        affected[["_row_number", "Date", "Close", "previous_close", "close_pct_change"]],
        f"Flags close-to-close price moves greater than {spike_threshold:.0%}; these may be real market events or data errors requiring review.",
    )

    # 8. Timeliness / coverage: large unexpected gaps in trading-date sequence.
    # Weekends and common non-trading periods are expected; gaps over 7 calendar days are flagged.
    ordered_dates = df.dropna(subset=["Date_parsed"]).sort_values("Date_parsed").copy()
    ordered_dates["previous_date"] = ordered_dates["Date_parsed"].shift(1)
    ordered_dates["calendar_gap_days"] = (ordered_dates["Date_parsed"] - ordered_dates["previous_date"]).dt.days
    affected = ordered_dates[ordered_dates["calendar_gap_days"] > 7]
    add_result(
        results,
        "trading_date_gap_check",
        "Timeliness / Coverage",
        "medium" if len(affected) else "pass",
        affected[["_row_number", "Date", "previous_date", "calendar_gap_days"]],
        "Flags calendar gaps greater than 7 days between consecutive records, which may indicate missing trading periods or incomplete extraction.",
    )

    summary = pd.DataFrame([asdict(r) for r in results])

    for result in results:
        sample_json = result.affected_records_sample
        try:
            sample_rows = json.loads(sample_json)
            if sample_rows:
                detail_df = pd.DataFrame(sample_rows)
                detail_df.insert(0, "check_name", result.check_name)
                issue_detail_frames.append(detail_df)
        except json.JSONDecodeError:
            pass

    issue_details = pd.concat(issue_detail_frames, ignore_index=True) if issue_detail_frames else pd.DataFrame()
    return summary, issue_details


def write_markdown_report(summary: pd.DataFrame, output_path: Path, source_label: str) -> None:
    total_issues = int(summary["issue_count"].sum())
    failing_checks = int((summary["issue_count"] > 0).sum())

    lines = [
        "# Financial Dataset Data Quality Summary Report",
        "",
        f"**Dataset source:** {source_label}",
        "",
        "## Executive Summary",
        "",
        f"- Total checks executed: {len(summary)}",
        f"- Checks with issues: {failing_checks}",
        f"- Total issues found: {total_issues}",
        "",
        "## Check Results",
        "",
        summary.drop(columns=["affected_records_sample"]).to_markdown(index=False),
        "",
        "## Affected Records Samples",
        "",
    ]

    for _, row in summary.iterrows():
        if row["issue_count"] > 0:
            lines.extend(
                [
                    f"### {row['check_name']}",
                    "",
                    f"- Dimension: {row['dimension']}",
                    f"- Severity: {row['severity']}",
                    f"- Issue count: {row['issue_count']}",
                    "",
                    "```json",
                    row["affected_records_sample"],
                    "```",
                    "",
                ]
            )

    output_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run data quality checks on public financial OHLCV data.")
    parser.add_argument("--input", help="Path to local CSV file.")
    parser.add_argument("--download-url", help="Public CSV URL to download and validate.")
    parser.add_argument("--output-dir", default="reports", help="Directory where reports will be written.")
    args = parser.parse_args()

    df = load_dataset(args.input, args.download_url)
    source_label = args.input or args.download_url or "unknown"

    summary, issue_details = run_quality_checks(df)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    summary_csv = output_dir / "data_quality_summary.csv"
    issues_csv = output_dir / "data_quality_issue_records.csv"
    markdown_report = output_dir / "data_quality_summary_report.md"

    summary.to_csv(summary_csv, index=False)
    issue_details.to_csv(issues_csv, index=False)
    write_markdown_report(summary, markdown_report, source_label)

    print("\nData Quality Check Summary")
    print("=" * 32)
    print(summary[["check_name", "dimension", "severity", "issue_count", "affected_record_count"]].to_string(index=False))
    print("\nReports generated:")
    print(f"- {summary_csv}")
    print(f"- {issues_csv}")
    print(f"- {markdown_report}")


if __name__ == "__main__":
    main()
