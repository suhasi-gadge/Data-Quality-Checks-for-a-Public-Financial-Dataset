
I implemented the data quality checks for a public financial OHLCV stock-price dataset using Python and Pandas. The repository includes:

- `src/data_quality_checks.py`: Python script with completeness, uniqueness, validity, consistency, accuracy/reasonableness, and coverage checks.
- `data/sample_aapl_prices_dirty.csv`: Reproducible sample dataset using the public stock-price OHLCV schema.
- `reports/data_quality_summary_report.md`: Generated summary report with issue counts and affected record samples.
- `reports/data_quality_summary.csv`: Machine-readable summary of all checks.
- `reports/data_quality_issue_records.csv`: Affected-record samples for failed checks.
- `README.md`: Setup instructions, run commands, explanation of checks, and output interpretation.

The script can be run on the included sample file or directly against the public Stooq CSV URL for AAPL daily stock prices.
