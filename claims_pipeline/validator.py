"""Step 2: apply validation rules and split records into valid and rejected."""
from datetime import date

import pandas as pd


def _rule_results(df: pd.DataFrame, today: date) -> dict:
    """Each rule returns a True/False Series: True means the record FAILS that rule."""
    today_ts = pd.Timestamp(today)
    return {
        "Missing member ID": df["member_id"].isna(),
        "Missing provider ID": df["provider_id"].isna(),
        "Invalid service date": df["service_date"].isna(),
        "Service date is in the future": df["service_date"] > today_ts,
        "Billed amount is missing or not a number": df["billed_amount"].isna(),
        "Negative billed amount": df["billed_amount"] < 0,
        "Paid amount is greater than billed amount": df["paid_amount"] > df["billed_amount"],
        "Duplicate claim ID": df.duplicated(subset="claim_id", keep="first"),
    }


def validate_claims(df: pd.DataFrame, today: date | None = None):
    """Return (valid_df, errors_df).

    errors_df has one row per rejected record with every reason it failed,
    so the data team can fix all problems in one go.
    """
    today = today or date.today()
    results = _rule_results(df, today)

    reasons = {idx: [] for idx in df.index}
    for reason, failed in results.items():
        failed = failed.fillna(False).astype(bool)
        for idx in df.index[failed]:
            reasons[idx].append(reason)

    is_invalid = pd.Series({idx: bool(r) for idx, r in reasons.items()}, dtype=bool)
    valid = df[~is_invalid].copy()
    errors = df.loc[is_invalid, ["source_row", "claim_id", "member_id"]].copy()
    errors["reasons"] = ["; ".join(reasons[idx]) for idx in errors.index]
    return valid, errors
