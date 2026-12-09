"""Run the full pipeline: read CSV -> clean -> validate -> load -> error report.

Usage:
    python -m claims_pipeline.run sample_data/claims_sample.csv
"""
import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

from .cleaner import clean_claims
from .loader import get_connection, load_claims
from .masking import mask_id
from .validator import validate_claims

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("claims_pipeline")


def run(csv_path: str, report_path: str = "output/error_report.csv") -> dict:
    raw = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    log.info("Read %d records from %s", len(raw), csv_path)

    cleaned = clean_claims(raw)
    valid, errors = validate_claims(cleaned)

    for rec in errors.itertuples(index=False):
        # Member IDs are masked so no personal data appears in logs
        log.warning("Rejected row %s (claim %s, member %s): %s",
                    rec.source_row, rec.claim_id, mask_id(rec.member_id), rec.reasons)

    report = errors.copy()
    report["member_id"] = report["member_id"].map(mask_id)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(report_path, index=False)

    conn, ph = get_connection()
    try:
        loaded = load_claims(valid, conn, ph)
    finally:
        conn.close()

    summary = {"total": len(raw), "valid": len(valid), "rejected": len(errors), "loaded": loaded}
    log.info("Summary: %s. Error report written to %s", summary, report_path)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate and load healthcare claims")
    parser.add_argument("csv_path")
    parser.add_argument("--report", default="output/error_report.csv")
    args = parser.parse_args(argv)
    run(args.csv_path, args.report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
