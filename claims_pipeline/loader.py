"""Step 3: load valid claims into the database (MySQL, or SQLite for local runs)."""
import os
import sqlite3

import pandas as pd

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id       VARCHAR(20) PRIMARY KEY,
    member_id      VARCHAR(20) NOT NULL,
    patient_name   VARCHAR(100),
    provider_id    VARCHAR(20) NOT NULL,
    service_date   DATE NOT NULL,
    billed_amount  DECIMAL(12, 2) NOT NULL,
    paid_amount    DECIMAL(12, 2),
    diagnosis_code VARCHAR(10)
)
"""

COLUMNS = ["claim_id", "member_id", "patient_name", "provider_id",
           "service_date", "billed_amount", "paid_amount", "diagnosis_code"]


def get_connection(sqlite_path="claims.db"):
    """Return (connection, placeholder). Uses MySQL when MYSQL_HOST is set."""
    if os.getenv("MYSQL_HOST"):
        import mysql.connector  # pip install mysql-connector-python

        conn = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DATABASE", "claims_db"),
        )
        return conn, "%s"
    return sqlite3.connect(sqlite_path), "?"


def load_claims(valid: pd.DataFrame, conn, placeholder="?") -> int:
    """Insert valid claims. Re-running the pipeline will not create duplicates."""
    cur = conn.cursor()
    cur.execute(CREATE_TABLE)

    rows = []
    for rec in valid[COLUMNS].itertuples(index=False):
        rows.append((
            rec.claim_id, rec.member_id, rec.patient_name, rec.provider_id,
            rec.service_date.strftime("%Y-%m-%d"), float(rec.billed_amount),
            None if pd.isna(rec.paid_amount) else float(rec.paid_amount),
            rec.diagnosis_code,
        ))

    marks = ", ".join([placeholder] * len(COLUMNS))
    verb = "INSERT IGNORE" if placeholder == "%s" else "INSERT OR IGNORE"
    cur.executemany(f"{verb} INTO claims ({', '.join(COLUMNS)}) VALUES ({marks})", rows)
    conn.commit()
    return cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else len(rows)
