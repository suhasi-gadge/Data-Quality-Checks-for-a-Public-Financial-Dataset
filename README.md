# Public Financial Dataset Data Quality Checks

This repository implements automated data quality checks for a public financial dataset using Python and Pandas.

## Dataset

The project uses daily OHLCV stock-price data in the public Stooq CSV format. Stooq provides downloadable historical market data for stocks, ETFs, indices, forex, commodities, and other instruments.

Default live dataset example:

```text
https://stooq.com/q/d/l/?s=aapl.us&i=d
```

This URL downloads Apple Inc. daily stock prices with the columns:

```text
Date, Open, High, Low, Close, Volume
```

For reproducible grading, this repository also includes:

```text
data/sample_aapl_prices_dirty.csv
```

The sample file follows the same public OHLCV schema but contains realistic data-quality defects so the checks demonstrate visible findings.

## Data Quality Dimensions Covered

The script checks the following dimensions:

| # | Dimension | Check | Why it matters |
|---|---|---|---|
| 1 | Completeness / Schema | Required column presence | Analytics pipelines fail or produce incorrect output if expected fields are missing. |
| 2 | Completeness | Null or blank required fields | Missing prices, dates, or volume values break calculations and ML features. |
| 3 | Uniqueness | Duplicate trading dates | Daily OHLCV data should have one record per instrument per trading date. |
| 4 | Validity | Date parsing and format validity | Invalid dates prevent time-series ordering and period aggregations. |
| 5 | Consistency | Chronological row order | Many time-series calculations assume records are ordered by date. |
| 6 | Validity | Numeric domain checks | Prices should be positive and volume should not be negative. |
| 7 | Consistency | OHLC relationship checks | High should be greater than or equal to Open/Low/Close, and Low should be less than or equal to Open/High/Close. |
| 8 | Accuracy / Reasonableness | Large close-to-close movement outliers | Very large daily changes may be true events, but they require review because they can also indicate bad records or adjusted/unadjusted price mismatches. |
| 9 | Timeliness / Coverage | Large date-gap detection | Unexpected gaps may indicate incomplete extraction or missing trading periods. |

## Repository Structure

```text
financial-data-quality-checks/
├── data/
│   └── sample_aapl_prices_dirty.csv
├── reports/
│   ├── data_quality_summary.csv
│   ├── data_quality_issue_records.csv
│   └── data_quality_summary_report.md
├── src/
│   └── data_quality_checks.py
├── requirements.txt
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone <your-github-repository-link>
cd financial-data-quality-checks
```

### 2. Create and activate a virtual environment

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## How to Run

### Option A: Run on the included reproducible sample

```bash
python src/data_quality_checks.py --input data/sample_aapl_prices_dirty.csv --output-dir reports
```

### Option B: Run directly on live public Stooq data

```bash
python src/data_quality_checks.py --download-url "https://stooq.com/q/d/l/?s=aapl.us&i=d" --output-dir reports
```

## Output Files

After execution, the script creates three files in the `reports/` folder:

| File | Description |
|---|---|
| `data_quality_summary.csv` | One row per data quality check with issue count, affected record count, severity, and description. |
| `data_quality_issue_records.csv` | Sample affected rows for checks that found issues. |
| `data_quality_summary_report.md` | Human-readable Markdown report summarizing all findings. |

## How to Interpret the Output

The console output and report show each check with:

- `check_name`: Name of the validation rule.
- `dimension`: Data quality dimension being tested.
- `severity`: Impact level. `pass` means no issue found.
- `issue_count`: Number of detected issues.
- `affected_record_count`: Number of records affected by that issue.
- `description`: Explanation of what the check validates.
- `affected_records_sample`: Sample rows to help investigate the problem.

Example interpretation:

```text
ohlc_price_consistency | Consistency | critical | 1
```

This means at least one row violates OHLC logic, such as `High` being lower than the `Open`, `Low`, or `Close` price. That row should be corrected, removed, or verified against a trusted source before analytics or ML modeling.

## Notes

- The included sample file is intentionally dirty for demonstration and grading repeatability.
- The same script can validate a fresh public Stooq CSV download by passing `--download-url`.
- Large price-movement flags are not automatically treated as incorrect. They are review candidates because real market events can also cause large movements.
