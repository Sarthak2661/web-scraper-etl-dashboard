from __future__ import annotations

import json
import os
import re
import time
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable
from uuid import uuid4

import pandas as pd

from src.config.settings import settings
from src.ingestion.base import RawRecord


def run_timestamp() -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    return f"{timestamp}_{uuid4().hex[:8]}"


def parse_run_timestamp(run_id: str) -> datetime | None:
    match = re.match(r"^(\d{8}_\d{6})(?:_(\d{6}))?", str(run_id))
    if not match:
        return None
    value = "_".join(part for part in match.groups() if part)
    date_format = "%Y%m%d_%H%M%S_%f" if match.group(2) else "%Y%m%d_%H%M%S"
    return datetime.strptime(value, date_format).replace(tzinfo=timezone.utc)


def save_raw_records(records: Iterable[RawRecord], dataset_name: str, run_id: str) -> Path:
    settings.raw_dir.mkdir(parents=True, exist_ok=True)
    path = settings.raw_dir / f"{dataset_name}_{run_id}.jsonl"

    with _temporary_path(path) as temporary_path:
        with temporary_path.open("w", encoding="utf-8") as handle:
            for record in records:
                row = asdict(record)
                row["collected_at"] = record.collected_at.isoformat()
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        os.replace(temporary_path, path)

    return path


def save_dataframe(df: pd.DataFrame, dataset_name: str, run_id: str) -> Path:
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    path = settings.processed_dir / f"{dataset_name}_{run_id}.csv"
    save_dataframe_to_path(df, path)
    return path


def save_dataframe_to_path(df: pd.DataFrame, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with _temporary_path(destination) as temporary_path:
        df.to_csv(temporary_path, index=False)
        os.replace(temporary_path, destination)
    return destination


def append_dataframe(df: pd.DataFrame, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(destination):
        existing = pd.read_csv(destination) if destination.exists() else pd.DataFrame()
        combined = pd.concat([existing, df], ignore_index=True, sort=False)
        save_dataframe_to_path(combined, destination)
    return destination


def latest_processed_file(dataset_name: str, run_id: str | None = None) -> Path | None:
    if not settings.processed_dir.exists():
        return None

    if run_id:
        path = settings.processed_dir / f"{dataset_name}_{run_id}.csv"
        return path if path.exists() else None

    files = sorted(settings.processed_dir.glob(f"{dataset_name}_*.csv"), key=lambda p: p.stat().st_mtime)
    return files[-1] if files else None


def read_latest_dataframe(dataset_name: str, run_id: str | None = None) -> pd.DataFrame:
    path = latest_processed_file(dataset_name, run_id=run_id)
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path)


def read_all_dataframes(dataset_name: str) -> pd.DataFrame:
    if not settings.processed_dir.exists():
        return pd.DataFrame()

    files = sorted(settings.processed_dir.glob(f"{dataset_name}_*.csv"), key=lambda p: p.stat().st_mtime)
    frames = [pd.read_csv(path) for path in files]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def latest_completed_run_id(log_path: str | Path = "logs/pipeline_runs.csv") -> str | None:
    runs = _read_completed_runs(log_path)
    if runs.empty or "run_id" not in runs:
        return None
    if "run_timestamp" in runs:
        timestamps = pd.to_datetime(runs["run_timestamp"], errors="coerce", utc=True)
        if timestamps.notna().any():
            return str(runs.loc[timestamps.idxmax(), "run_id"])
    return str(runs.iloc[-1]["run_id"])


def completed_run_ids(log_path: str | Path = "logs/pipeline_runs.csv") -> set[str]:
    runs = _read_completed_runs(log_path)
    if runs.empty or "run_id" not in runs:
        return set()
    return set(runs["run_id"].dropna().astype(str))


def _read_completed_runs(log_path: str | Path) -> pd.DataFrame:
    path = Path(log_path)
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@contextmanager
def file_lock(
    path: str | Path,
    timeout_seconds: float = 30.0,
    stale_after_seconds: float = 120.0,
):
    lock_path = Path(f"{Path(path)}.lock")
    deadline = time.monotonic() + timeout_seconds
    descriptor: int | None = None
    while descriptor is None:
        try:
            descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(descriptor, f"{os.getpid()}\n".encode("ascii"))
        except (FileExistsError, PermissionError) as error:
            # Windows can report an existing lock held by another thread as
            # access denied instead of FileExistsError.
            if isinstance(error, PermissionError) and not lock_path.exists():
                raise
            try:
                lock_age = time.time() - lock_path.stat().st_mtime
                if lock_age > stale_after_seconds:
                    lock_path.unlink()
                    continue
            except FileNotFoundError:
                continue
            except PermissionError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for file lock: {lock_path}")
            time.sleep(0.05)

    os.close(descriptor)
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


@contextmanager
def _temporary_path(destination: Path):
    temporary_path: Path | None = None
    try:
        with NamedTemporaryFile(
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
        yield temporary_path
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
