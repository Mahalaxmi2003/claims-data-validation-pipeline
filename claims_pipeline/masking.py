"""Mask personal health information before it is written to logs or reports."""
import pandas as pd


def mask_id(value) -> str:
    """Show only the last 3 characters: 'MBR20451' -> '*****451'."""
    if value is None or pd.isna(value):
        return ""
    text = str(value)
    if len(text) <= 3:
        return "*" * len(text)
    return "*" * (len(text) - 3) + text[-3:]


def mask_name(value) -> str:
    """Keep initials only: 'Anita Sharma' -> 'A. S.'"""
    if value is None or pd.isna(value) or not str(value).strip():
        return ""
    return " ".join(part[0].upper() + "." for part in str(value).split())


def mask_report(df: pd.DataFrame) -> pd.DataFrame:
    masked = df.copy()
    if "member_id" in masked:
        masked["member_id"] = masked["member_id"].map(mask_id)
    if "patient_name" in masked:
        masked["patient_name"] = masked["patient_name"].map(mask_name)
    return masked
