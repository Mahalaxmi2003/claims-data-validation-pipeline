# Healthcare Claims Data Validation Pipeline

A Python pipeline that reads insurance claims from CSV files, **cleans** the data, **validates** it against business rules, **loads** only valid records into a database (MySQL or SQLite), and writes an **error report** explaining why each rejected record failed.

Personal health information (member IDs and patient names) is **masked** in logs and reports.

## Pipeline Steps
```
CSV file ──► clean ──► validate ──┬──► valid records ──► MySQL / SQLite
                                  └──► rejected records ──► error_report.csv (masked)
```

## Validation Rules
| Rule | Example of a failing value |
|---|---|
| Missing member ID | empty `member_id` |
| Missing provider ID | empty `provider_id` |
| Invalid service date | `2026-02-30`, `04/11/2026` |
| Service date is in the future | `2030-01-10` |
| Billed amount missing or not a number | `abc` |
| Negative billed amount | `-250.00` |
| Paid amount greater than billed amount | paid 2500, billed 2200 |
| Duplicate claim ID | same `claim_id` twice (first one is kept) |

A record that breaks several rules gets **all** the reasons listed, so the data can be fixed in one go.

## Tech Stack
Python 3 · pandas · SQL · MySQL / SQLite · pytest · logging

## Project Structure
```
claims-data-validation-pipeline/
├── sample_data/claims_sample.csv   # 15 sample claims, 9 with deliberate errors
├── claims_pipeline/
│   ├── cleaner.py      # trim spaces, upper-case IDs, parse dates and amounts
│   ├── validator.py    # business rules -> valid / rejected
│   ├── masking.py      # hide member IDs and patient names
│   ├── loader.py       # insert into MySQL or SQLite (safe to re-run)
│   └── run.py          # runs the whole pipeline
└── tests/test_pipeline.py          # 16 pytest tests
```

## How to Run
```bash
pip install -r requirements.txt
python -m claims_pipeline.run sample_data/claims_sample.csv
```

Output:
```
INFO Read 15 records from sample_data/claims_sample.csv
WARNING Rejected row 6 (claim CLM1005, member *****455): Negative billed amount; Paid amount is greater than billed amount
WARNING Rejected row 8 (claim CLM1006, member *****456): Duplicate claim ID
...
INFO Summary: {'total': 15, 'valid': 6, 'rejected': 9, 'loaded': 6}
```

The error report is saved to `output/error_report.csv`:
```
source_row,claim_id,member_id,reasons
5,CLM1004,*****454,Invalid service date
11,CLM1009,*****459,Paid amount is greater than billed amount
```

### Load into MySQL instead of SQLite
```bash
export MYSQL_HOST=localhost MYSQL_USER=root MYSQL_PASSWORD=yourpassword MYSQL_DATABASE=claims_db
python -m claims_pipeline.run sample_data/claims_sample.csv
```

## Run Tests
```bash
pytest -v
```

## What I Learned
- Cleaning messy real-world data with pandas (whitespace, mixed case, bad dates, text in number columns)
- Writing validation rules as vectorised pandas checks instead of row-by-row loops
- Keeping the original CSV line number so every error can be traced back
- Protecting sensitive data by masking it before logging
- Making database loads idempotent (`INSERT IGNORE`) so re-running does not create duplicates
