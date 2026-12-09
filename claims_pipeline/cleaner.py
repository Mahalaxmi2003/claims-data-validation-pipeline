"""Step 1: clean raw claims data so the validation rules work on consistent values."""
import pandas as pd

TEXT_COLUMNS = ["claim_id", "member_id", "patient_name", "provider_id", "diagnosis_code"]
ID_COLUMNS = ["claim_id", "member_id", "provider_id"]


def clean_claims(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()

    # Trim spaces and turn empty strings into missing values
    for col in TEXT_COLUMNS:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

    # IDs are stored in upper case (e.g. " mbr20457 " -> "MBR20457")
    for col in ID_COLUMNS:
        df[col] = df[col].str.upper()

    # Dates must be in ISO format YYYY-MM-DD; anything else becomes NaT
    df["service_date"] = pd.to_datetime(df["service_date"], format="%Y-%m-%d", errors="coerce")

    # Amounts: non-numeric text such as "abc" becomes NaN
    for col in ["billed_amount", "paid_amount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Keep the original CSV line number so errors are easy to trace back
    df.insert(0, "source_row", range(2, len(df) + 2))  # row 1 is the header
    return df
