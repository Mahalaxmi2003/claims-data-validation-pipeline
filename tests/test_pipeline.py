import sqlite3
from datetime import date

import pandas as pd
import pytest

from claims_pipeline.cleaner import clean_claims
from claims_pipeline.loader import load_claims
from claims_pipeline.masking import mask_id, mask_name, mask_report
from claims_pipeline.validator import validate_claims

TODAY = date(2026, 6, 1)  # fixed date so tests always give the same result


def make_claims(rows):
    cols = ["claim_id", "member_id", "patient_name", "provider_id",
            "service_date", "billed_amount", "paid_amount", "diagnosis_code"]
    return pd.DataFrame(rows, columns=cols, dtype=str)


GOOD = ["CLM1", "MBR001", "Anita Sharma", "PRV1", "2026-03-14", "4500", "4000", "J45.9"]


def validate(rows):
    return validate_claims(clean_claims(make_claims(rows)), today=TODAY)


# ---------- cleaning ----------
def test_cleaning_trims_and_uppercases_ids():
    cleaned = clean_claims(make_claims([["clm9", " mbr777 ", "Ravi", "prv2", "2026-01-01", "10", "5", "R51"]]))
    assert cleaned.loc[0, "member_id"] == "MBR777"
    assert cleaned.loc[0, "claim_id"] == "CLM9"


# ---------- validation ----------
def test_clean_record_passes():
    valid, errors = validate([GOOD])
    assert len(valid) == 1 and errors.empty


@pytest.mark.parametrize("field_index, bad_value, expected_reason", [
    (1, "", "Missing member ID"),
    (3, "", "Missing provider ID"),
    (4, "2026-02-30", "Invalid service date"),
    (4, "14/03/2026", "Invalid service date"),
    (4, "2030-01-01", "Service date is in the future"),
    (5, "abc", "Billed amount is missing or not a number"),
    (5, "-250", "Negative billed amount"),
    (6, "9999", "Paid amount is greater than billed amount"),
])
def test_each_rule_rejects_bad_record(field_index, bad_value, expected_reason):
    row = GOOD.copy()
    row[field_index] = bad_value
    valid, errors = validate([row])
    assert valid.empty
    assert expected_reason in errors.iloc[0]["reasons"]


def test_duplicate_claim_keeps_first_only():
    valid, errors = validate([GOOD, GOOD])
    assert len(valid) == 1
    assert errors.iloc[0]["reasons"] == "Duplicate claim ID"
    assert errors.iloc[0]["source_row"] == 3  # second data line in the CSV


def test_all_reasons_are_reported_together():
    row = ["CLM2", "", "X", "", "bad-date", "-5", "0", "R51"]
    _, errors = validate([row])
    reasons = errors.iloc[0]["reasons"]
    for expected in ["Missing member ID", "Missing provider ID", "Invalid service date", "Negative billed amount"]:
        assert expected in reasons


# ---------- masking ----------
def test_mask_id_shows_last_three_only():
    assert mask_id("MBR20451") == "*****451"
    assert mask_id("") == ""
    assert mask_id(None) == ""


def test_mask_name_keeps_initials():
    assert mask_name("Anita Sharma") == "A. S."


def test_mask_report_hides_personal_data():
    masked = mask_report(pd.DataFrame({"member_id": ["MBR20451"], "patient_name": ["Rahul Verma"]}))
    assert masked.loc[0, "member_id"] == "*****451"
    assert masked.loc[0, "patient_name"] == "R. V."


# ---------- loading ----------
def test_load_is_safe_to_rerun():
    valid, _ = validate([GOOD])
    conn = sqlite3.connect(":memory:")
    load_claims(valid, conn, "?")
    load_claims(valid, conn, "?")  # running twice must not duplicate rows
    count = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    assert count == 1
    conn.close()
