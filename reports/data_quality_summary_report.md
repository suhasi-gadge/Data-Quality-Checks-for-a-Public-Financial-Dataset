# Financial Dataset Data Quality Summary Report

**Dataset source:** data/sample_aapl_prices_dirty.csv

## Executive Summary

- Total checks executed: 9
- Checks with issues: 6
- Total issues found: 10

## Check Results

| check_name                  | dimension                 | severity   |   issue_count |   affected_record_count | description                                                                                                                               |
|:----------------------------|:--------------------------|:-----------|--------------:|------------------------:|:------------------------------------------------------------------------------------------------------------------------------------------|
| required_column_presence    | Completeness / Schema     | pass       |             0 |                       0 | Checks whether all required OHLCV columns exist: Date, Open, High, Low, Close, Volume.                                                    |
| required_field_completeness | Completeness              | high       |             1 |                       1 | Identifies rows with null or blank values in required financial fields.                                                                   |
| duplicate_trading_dates     | Uniqueness                | high       |             2 |                       2 | Checks whether the dataset has duplicate records for the same trading date.                                                               |
| date_format_validity        | Validity                  | high       |             1 |                       1 | Checks whether Date values can be parsed as valid dates.                                                                                  |
| chronological_order         | Consistency               | pass       |             0 |                       0 | Checks whether rows are ordered chronologically by trading date.                                                                          |
| numeric_domain_validity     | Validity                  | critical   |             2 |                       2 | Validates that OHLC prices are positive numeric values and Volume is a non-negative numeric value.                                        |
| ohlc_price_consistency      | Consistency               | critical   |             2 |                       2 | Checks that High is at least Open/Low/Close and Low is at most Open/High/Close.                                                           |
| close_price_outlier_check   | Accuracy / Reasonableness | medium     |             2 |                       2 | Flags close-to-close price moves greater than 20%; these may be real market events or data errors requiring review.                       |
| trading_date_gap_check      | Timeliness / Coverage     | pass       |             0 |                       0 | Flags calendar gaps greater than 7 days between consecutive records, which may indicate missing trading periods or incomplete extraction. |

## Affected Records Samples

### required_field_completeness

- Dimension: Completeness
- Severity: high
- Issue count: 1

```json
[
  {
    "_row_number": "11",
    "Date": "2024-01-16",
    "Open": "182.16",
    "High": "nan",
    "Low": "180.93",
    "Close": "183.63",
    "Volume": "65603000"
  }
]
```

### duplicate_trading_dates

- Dimension: Uniqueness
- Severity: high
- Issue count: 2

```json
[
  {
    "_row_number": "12",
    "Date": "2024-01-17",
    "Open": "181.27",
    "High": "182.93",
    "Low": "180.3",
    "Close": "182.68",
    "Volume": "47317400"
  },
  {
    "_row_number": "13",
    "Date": "2024-01-17",
    "Open": "181.27",
    "High": "182.93",
    "Low": "180.3",
    "Close": "182.68",
    "Volume": "47317400"
  }
]
```

### date_format_validity

- Dimension: Validity
- Severity: high
- Issue count: 1

```json
[
  {
    "_row_number": "31",
    "Date": "not-a-date"
  }
]
```

### numeric_domain_validity

- Dimension: Validity
- Severity: critical
- Issue count: 2

```json
[
  {
    "_row_number": "11",
    "Date": "2024-01-16",
    "Open": "182.16",
    "High": "nan",
    "Low": "180.93",
    "Close": "183.63",
    "Volume": "65603000"
  },
  {
    "_row_number": "19",
    "Date": "2024-01-25",
    "Open": "195.22",
    "High": "196.27",
    "Low": "193.11",
    "Close": "194.17",
    "Volume": "-54822100"
  }
]
```

### ohlc_price_consistency

- Dimension: Consistency
- Severity: critical
- Issue count: 2

```json
[
  {
    "_row_number": "21",
    "Date": "2024-01-29",
    "Open": "192.01",
    "High": "191.0",
    "Low": "190.63",
    "Close": "191.73"
  },
  {
    "_row_number": "36",
    "Date": "2024-02-20",
    "Open": "181.79",
    "High": "182.43",
    "Low": "180.0",
    "Close": "140.0"
  }
]
```

### close_price_outlier_check

- Dimension: Accuracy / Reasonableness
- Severity: medium
- Issue count: 2

```json
[
  {
    "_row_number": "36",
    "Date": "2024-02-20",
    "Close": "140.0",
    "previous_close": "182.31",
    "close_pct_change": "0.23207723108990186"
  },
  {
    "_row_number": "37",
    "Date": "2024-02-21",
    "Close": "182.32",
    "previous_close": "140.0",
    "close_pct_change": "0.30228571428571427"
  }
]
```
