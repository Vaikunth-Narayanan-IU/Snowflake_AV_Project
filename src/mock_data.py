"""Deterministic mock data generation for the CollabTech AI prototype."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from random import Random
from typing import Any, Dict, List, Tuple

try:
    from src.utils import save_json
except ModuleNotFoundError:
    from utils import save_json

SEED = 20260311

OFFICES = [
    "San Francisco, CA",
    "Seattle, WA",
    "New York, NY",
    "Chicago, IL",
    "Austin, TX",
    "Denver, CO",
    "Boston, MA",
    "Atlanta, GA",
    "Washington, DC",
    "San Jose, CA",
    "Los Angeles, CA",
    "Phoenix, AZ",
    "Dallas, TX",
    "Miami, FL",
    "Raleigh, NC",
    "Portland, OR",
    "Salt Lake City, UT",
    "Nashville, TN",
    "Minneapolis, MN",
    "Philadelphia, PA",
    "Toronto, ON",
    "Vancouver, BC",
    "London, UK",
    "Dublin, IE",
    "Bangalore, IN",
    "Hyderabad, IN",
    "Singapore, SG",
    "Sydney, AU",
    "Tokyo, JP",
]

ROOM_TYPES = ["Conference Room", "Boardroom", "Event Space", "Huddle Room"]
DEVICE_TYPES = ["Camera", "Microphone", "Speaker", "Controller", "Display", "Zoom Room System"]
PLATFORMS = ["Zoom", "Google Meet", "Teams", "Other"]
VENDORS = ["Logitech", "Crestron", "Poly", "Neat", "Cisco", "Shure", "Biamp", "Lenovo"]

ISSUE_LIBRARY: List[Tuple[str, str, str]] = [
    ("Microphone not detected in Zoom Room", "Room audio endpoint missing during join sequence.", "Audio"),
    ("Camera offline in boardroom", "Primary front-of-room camera not available to meeting client.", "Video"),
    ("Display not receiving HDMI signal", "Main display panel reports no signal from source switch.", "Display"),
    ("Zoom Room controller disconnected", "Touch controller lost pairing with room compute device.", "Controller"),
    ("Audio echo during executive meeting", "Participants report echo and talk-over artifacts.", "Audio"),
    ("Speaker output intermittent", "Far-end audio drops every few minutes.", "Audio"),
    ("Room system reboot loop", "Compute appliance restarts repeatedly post update.", "System"),
    ("Wireless sharing unavailable", "Users cannot cast content to room display.", "Sharing"),
]


def _room_status_from_score(score: int) -> str:
    if score >= 85:
        return "Healthy"
    if score >= 70:
        return "Warning"
    return "Critical"


def generate_rooms(rng: Random) -> List[Dict[str, Any]]:
    rooms: List[Dict[str, Any]] = []
    room_index = 1

    for office in OFFICES:
        room_count = rng.randint(3, 5)
        for local_idx in range(1, room_count + 1):
            room_type = rng.choices(ROOM_TYPES, weights=[0.5, 0.15, 0.1, 0.25], k=1)[0]
            readiness = rng.randint(64, 98)
            capacity_map = {
                "Boardroom": rng.randint(16, 28),
                "Event Space": rng.randint(30, 80),
                "Conference Room": rng.randint(8, 20),
                "Huddle Room": rng.randint(3, 8),
            }
            platforms = rng.sample(PLATFORMS, k=rng.randint(2, 3))
            if "Zoom" not in platforms:
                platforms[0] = "Zoom"

            days_since_maintenance = rng.randint(5, 140)
            last_maintenance = (datetime.utcnow() - timedelta(days=days_since_maintenance)).date().isoformat()
            last_health = (datetime.utcnow() - timedelta(hours=rng.randint(1, 36))).isoformat(timespec="minutes")

            office_code = "".join(token[0] for token in office.replace(",", "").split()[:2]).upper()
            room_name = f"{office_code}-{room_type.split()[0]}-{local_idx:02d}"

            room = {
                "room_id": f"RM-{room_index:04d}",
                "room_name": room_name,
                "office_location": office,
                "room_type": room_type,
                "capacity": capacity_map[room_type],
                "installed_platforms": sorted(platforms),
                "primary_device_vendor": rng.choice(VENDORS),
                "firmware_status": rng.choices(["Current", "Outdated", "Attention"], weights=[0.72, 0.18, 0.1], k=1)[0],
                "network_status": rng.choices(["Healthy", "Degraded", "Offline"], weights=[0.83, 0.14, 0.03], k=1)[0],
                "last_maintenance_date": last_maintenance,
                "last_health_check": last_health,
                "room_status": _room_status_from_score(readiness),
                "meeting_readiness_score": readiness,
                "devices_installed": 0,
            }
            rooms.append(room)
            room_index += 1

    return rooms


def generate_devices(rng: Random, rooms: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    devices: List[Dict[str, Any]] = []
    device_id = 1

    for room in rooms:
        base_count = {
            "Boardroom": rng.randint(5, 8),
            "Event Space": rng.randint(7, 10),
            "Conference Room": rng.randint(4, 6),
            "Huddle Room": rng.randint(3, 5),
        }[room["room_type"]]

        chosen_types = ["Zoom Room System", "Display"]
        chosen_types += rng.choices(DEVICE_TYPES, k=max(1, base_count - 2))
        chosen_types = chosen_types[:base_count]

        for dtype in chosen_types:
            status = rng.choices(["Healthy", "Warning", "Offline"], weights=[0.8, 0.16, 0.04], k=1)[0]
            firmware_status = rng.choices(["Current", "Outdated", "Attention"], weights=[0.74, 0.16, 0.1], k=1)[0]
            health_check = (datetime.utcnow() - timedelta(hours=rng.randint(1, 48))).isoformat(timespec="minutes")
            model_suffix = rng.randint(100, 980)

            device = {
                "device_id": f"DV-{device_id:05d}",
                "room_id": room["room_id"],
                "room_name": room["room_name"],
                "office_location": room["office_location"],
                "device_type": dtype,
                "vendor": rng.choice(VENDORS),
                "model": f"{dtype.replace(' ', '')}-{model_suffix}",
                "firmware_version": f"{rng.randint(1, 5)}.{rng.randint(0, 9)}.{rng.randint(0, 9)}",
                "firmware_status": firmware_status,
                "network_status": rng.choices(["Healthy", "Degraded", "Offline"], weights=[0.85, 0.12, 0.03], k=1)[0],
                "last_health_check": health_check,
                "status": status,
                "connectivity": rng.choice(["USB", "HDMI", "PoE", "Wi-Fi", "Ethernet"]),
                "serial_number": f"SN{rng.randint(100000, 999999)}",
            }
            devices.append(device)
            device_id += 1

        room["devices_installed"] = base_count

    return devices


def _severity_from_criticality(criticality: str, rng: Random) -> str:
    options = {
        "low": ["Low", "Medium"],
        "medium": ["Medium", "High"],
        "high": ["High", "Critical"],
        "executive / boardroom": ["High", "Critical"],
    }
    return rng.choice(options.get(criticality.lower(), ["Medium"]))


def generate_incidents(rng: Random, rooms: List[Dict[str, Any]], count: int = 56) -> List[Dict[str, Any]]:
    incidents: List[Dict[str, Any]] = []
    statuses = ["Open", "In Progress", "Escalated", "Resolved"]

    for index in range(1, count + 1):
        room = rng.choice(rooms)
        issue_title, issue_desc, issue_category = rng.choice(ISSUE_LIBRARY)
        device_type = rng.choice(DEVICE_TYPES)
        platform = rng.choice(room["installed_platforms"])
        criticality = rng.choices(
            ["low", "medium", "high", "executive / boardroom"],
            weights=[0.2, 0.46, 0.24, 0.1],
            k=1,
        )[0]

        incident_time = datetime.utcnow() - timedelta(days=rng.randint(0, 90), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        status = rng.choices(statuses, weights=[0.32, 0.29, 0.1, 0.29], k=1)[0]
        severity = _severity_from_criticality(criticality, rng)

        incidents.append(
            {
                "incident_id": f"INC-{index:05d}",
                "issue_title": issue_title,
                "issue_description": issue_desc,
                "office_location": room["office_location"],
                "room_id": room["room_id"],
                "room_name": room["room_name"],
                "room_type": room["room_type"],
                "device_type": device_type,
                "platform": platform,
                "event_criticality": criticality,
                "time_of_incident": incident_time.isoformat(timespec="minutes"),
                "severity": severity,
                "status": status,
                "probable_cause_category": issue_category,
                "owner_group": rng.choice(["AV Technician", "Collaboration Engineer", "Network Team", "SaaS Admin"]),
                "business_impact": rng.choice(
                    [
                        "Single meeting disruption",
                        "Recurring room instability",
                        "Executive meeting risk",
                        "Cross-functional collaboration delay",
                    ]
                ),
                "resolution_notes": "Mock incident for prototype demonstration.",
            }
        )

    incidents.sort(key=lambda incident: incident["time_of_incident"], reverse=True)
    return incidents


def ensure_mock_data(data_dir: Path, force_refresh: bool = False) -> Dict[str, List[Dict[str, Any]]]:
    """Create data files when missing (or on force refresh) and return datasets."""
    rooms_path = data_dir / "rooms.json"
    devices_path = data_dir / "devices.json"
    incidents_path = data_dir / "incidents.json"

    should_generate = force_refresh or not (rooms_path.exists() and devices_path.exists() and incidents_path.exists())

    if should_generate:
        rng = Random(SEED)
        rooms = generate_rooms(rng)
        devices = generate_devices(rng, rooms)
        incidents = generate_incidents(rng, rooms)

        save_json(rooms_path, rooms)
        save_json(devices_path, devices)
        save_json(incidents_path, incidents)

        return {"rooms": rooms, "devices": devices, "incidents": incidents}

    import json

    with rooms_path.open("r", encoding="utf-8") as file:
        rooms = json.load(file)
    with devices_path.open("r", encoding="utf-8") as file:
        devices = json.load(file)
    with incidents_path.open("r", encoding="utf-8") as file:
        incidents = json.load(file)

    return {"rooms": rooms, "devices": devices, "incidents": incidents}
