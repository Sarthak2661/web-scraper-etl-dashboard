from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from src.domain.locations import salary_range_is_valid


def blocking_quality_checks(
    quality_df: pd.DataFrame,
    statuses: Iterable[str],
    severities: Iterable[str],
) -> pd.DataFrame:
    if quality_df.empty or not {"status", "severity"}.issubset(quality_df.columns):
        return quality_df.iloc[0:0].copy()

    blocked_statuses = {value.lower() for value in statuses}
    blocked_severities = {value.lower() for value in severities}
    status = quality_df["status"].fillna("").astype(str).str.lower()
    severity = quality_df["severity"].fillna("").astype(str).str.lower()
    return quality_df[status.isin(blocked_statuses) & severity.isin(blocked_severities)].copy()


def split_invalid_rows(
    jobs_df: pd.DataFrame,
    courses_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    valid_jobs, quarantined_jobs = _split_dataset(
        jobs_df,
        required_columns=["external_id", "title", "company", "url"],
        identity_columns=["source_name", "external_id"],
        check_salary=True,
    )
    valid_courses, quarantined_courses = _split_dataset(
        courses_df,
        required_columns=["external_id", "title", "platform", "url"],
        identity_columns=["source_name", "external_id"],
        check_duplicate_urls=True,
    )
    return valid_jobs, quarantined_jobs, valid_courses, quarantined_courses


def _split_dataset(
    df: pd.DataFrame,
    required_columns: list[str],
    identity_columns: list[str],
    check_salary: bool = False,
    check_duplicate_urls: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if df.empty:
        quarantine = df.copy()
        quarantine["quarantine_reasons"] = pd.Series(dtype="object")
        return df.copy(), quarantine

    working = df.reset_index(drop=True).copy()
    reasons: dict[object, list[str]] = {index: [] for index in working.index}
    available_required = [column for column in required_columns if column in working]
    if len(available_required) != len(required_columns):
        missing_columns = sorted(set(required_columns) - set(available_required))
        reason = f"missing_columns:{'|'.join(missing_columns)}"
        for row_reasons in reasons.values():
            row_reasons.append(reason)
    else:
        missing_mask = working[required_columns].isna() | working[required_columns].astype(str).apply(
            lambda column: column.str.strip().eq("")
        )
        _add_reason(reasons, missing_mask.any(axis=1), "missing_required_fields")

    if set(identity_columns).issubset(working.columns):
        _add_reason(
            reasons,
            working.duplicated(subset=identity_columns, keep="first"),
            "duplicate_source_identity",
        )

    if check_duplicate_urls and "url" in working:
        normalized_urls = working["url"].fillna("").astype(str).str.strip().str.lower().str.rstrip("/")
        duplicate_urls = normalized_urls.ne("") & normalized_urls.duplicated(keep="first")
        _add_reason(reasons, duplicate_urls, "duplicate_url")

    if check_salary and {"salary_min", "salary_max"}.issubset(working.columns):
        salaries = working[["salary_min", "salary_max"]].apply(pd.to_numeric, errors="coerce")
        currencies = working.get("salary_currency", pd.Series("USD", index=working.index)).fillna("USD")
        invalid_salary = pd.Series(
            [not salary_range_is_valid(row.salary_min, row.salary_max, currencies.loc[index]) for index, row in salaries.iterrows()],
            index=working.index,
        )
        _add_reason(reasons, invalid_salary, "invalid_salary_range")

    invalid_mask = pd.Series({index: bool(value) for index, value in reasons.items()})
    valid = working.loc[~invalid_mask].copy()
    quarantine = working.loc[invalid_mask].copy()
    quarantine["quarantine_reasons"] = ["|".join(reasons[index]) for index in quarantine.index]
    return valid.reset_index(drop=True), quarantine.reset_index(drop=True)


def _add_reason(reasons: dict[object, list[str]], mask: pd.Series, reason: str) -> None:
    for index in mask[mask].index:
        reasons[index].append(reason)
