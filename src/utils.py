"""Utility helpers for data access and dashboard calculations."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


DATA_FILENAMES = {
    "rooms": "rooms.json",
    "devices": "devices.json",
    "incidents": "incidents.json",
}


def load_json(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, payload: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)


def parse_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return datetime.utcnow()


def load_datasets(data_dir: Path) -> Dict[str, List[Dict[str, Any]]]:
    return {
        dataset: load_json(data_dir / filename)
        for dataset, filename in DATA_FILENAMES.items()
    }


def calculate_dashboard_metrics(
    rooms_df: pd.DataFrame,
    devices_df: pd.DataFrame,
    incidents_df: pd.DataFrame,
) -> Dict[str, Any]:
    status_counts = rooms_df["room_status"].value_counts().to_dict() if not rooms_df.empty else {}

    open_incidents = incidents_df[
        incidents_df["status"].isin(["Open", "In Progress", "Escalated"])
    ] if not incidents_df.empty else incidents_df

    critical_incidents = (
        open_incidents[open_incidents["severity"].isin(["Critical", "High"])].shape[0]
        if not open_incidents.empty
        else 0
    )

    return {
        "total_rooms": int(rooms_df.shape[0]),
        "healthy_rooms": int(status_counts.get("Healthy", 0)),
        "warning_rooms": int(status_counts.get("Warning", 0)),
        "critical_incidents": int(critical_incidents),
        "total_devices": int(devices_df.shape[0]),
        "open_incidents": open_incidents,
    }


def score_to_health_label(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 80:
        return "Good"
    if score >= 70:
        return "Watch"
    return "At Risk"
