"""Rule definitions and matching helpers for AV diagnostics."""

from __future__ import annotations

from typing import Any, Dict, List

ISSUE_RULES: List[Dict[str, Any]] = [
    {
        "id": "microphone_not_detected",
        "keywords": [
            "microphone not detected",
            "mic not detected",
            "no microphone",
            "audio input missing",
            "mic unavailable",
        ],
        "causes": [
            {"name": "Loose or damaged USB/audio cabling", "weight": 0.86, "category": "Physical Connectivity"},
            {"name": "Zoom Room peripheral mapping mismatch", "weight": 0.81, "category": "Configuration"},
            {"name": "Microphone driver or firmware fault", "weight": 0.76, "category": "Firmware/Driver"},
            {"name": "Hardware mute or DSP gate enabled", "weight": 0.69, "category": "Audio Processing"},
            {"name": "Peripheral endpoint failure", "weight": 0.64, "category": "Hardware Failure"},
        ],
        "steps": [
            "Verify microphone cabling and USB endpoint status on the room compute device.",
            "Validate that the intended microphone is selected in the collaboration platform audio settings.",
            "Re-seat the USB/audio interface and restart the room application.",
            "Check microphone firmware and driver state against baseline.",
            "Run a local audio capture test outside the meeting client.",
        ],
        "owner": "AV Technician",
        "escalation": "Escalate to Collaboration Engineer if remapping and firmware checks fail.",
        "impact": "Room participants cannot be heard, causing meeting disruption and delayed decisions.",
        "severity_boost": 16,
    },
    {
        "id": "camera_offline",
        "keywords": [
            "camera offline",
            "camera disconnected",
            "no camera",
            "camera unavailable",
            "video device not found",
        ],
        "causes": [
            {"name": "Camera power or PoE interruption", "weight": 0.84, "category": "Power"},
            {"name": "USB extender or cable disconnect", "weight": 0.8, "category": "Physical Connectivity"},
            {"name": "Camera firmware crash", "weight": 0.75, "category": "Firmware/Driver"},
            {"name": "Controller profile conflict", "weight": 0.68, "category": "Configuration"},
            {"name": "Defective camera module", "weight": 0.62, "category": "Hardware Failure"},
        ],
        "steps": [
            "Check camera power/PoE and link LEDs.",
            "Verify camera USB/network link at compute appliance and switch port.",
            "Restart camera and room compute node.",
            "Confirm camera assignment in room profile and platform settings.",
            "Apply approved firmware baseline if mismatch is detected.",
        ],
        "owner": "AV Technician",
        "escalation": "Escalate to Collaboration Engineer, then Network Team if connectivity remains unstable.",
        "impact": "Video loss reduces meeting effectiveness and can block executive communications.",
        "severity_boost": 15,
    },
    {
        "id": "display_no_signal",
        "keywords": [
            "display not receiving hdmi signal",
            "display no signal",
            "screen black",
            "no hdmi",
            "input source mismatch",
        ],
        "causes": [
            {"name": "HDMI cable or adapter failure", "weight": 0.87, "category": "Physical Connectivity"},
            {"name": "Incorrect display input source", "weight": 0.79, "category": "Configuration"},
            {"name": "Docking station or laptop output issue", "weight": 0.74, "category": "Endpoint"},
            {"name": "Display controller handshake failure", "weight": 0.7, "category": "Controller"},
            {"name": "EDID negotiation mismatch", "weight": 0.66, "category": "Signal Routing"},
        ],
        "steps": [
            "Validate HDMI/USB-C cable integrity and reseat all endpoints.",
            "Confirm the display is set to the active input source.",
            "Test alternate source endpoint to isolate room vs. laptop issue.",
            "Restart display controller and meeting compute appliance.",
            "Capture EDID/handshake diagnostics if issue is intermittent.",
        ],
        "owner": "AV Technician",
        "escalation": "Escalate to AV Engineer for controller or matrix troubleshooting.",
        "impact": "Participants lose shared content visibility, delaying agenda progression.",
        "severity_boost": 14,
    },
    {
        "id": "audio_echo",
        "keywords": [
            "audio echo",
            "echo during meeting",
            "feedback",
            "double audio",
            "audio loop",
        ],
        "causes": [
            {"name": "Microphone placement causing acoustic feedback", "weight": 0.82, "category": "Room Acoustics"},
            {"name": "Duplicate audio routing in DSP profile", "weight": 0.8, "category": "Audio Processing"},
            {"name": "Far-end and local audio both unmuted on duplicate endpoints", "weight": 0.74, "category": "User/Endpoint"},
            {"name": "AEC disabled or misconfigured", "weight": 0.72, "category": "Configuration"},
            {"name": "Room preset mismatch after update", "weight": 0.67, "category": "Configuration"},
        ],
        "steps": [
            "Verify only one active room audio endpoint is joined to the meeting.",
            "Review DSP routing and ensure AEC profile is enabled.",
            "Check microphone and speaker placement against room standard.",
            "Run controlled clap/voice test to identify reflection zones.",
            "Apply validated room audio preset and retest.",
        ],
        "owner": "Collaboration Engineer",
        "escalation": "Escalate to AV Engineer for DSP tuning if echo persists.",
        "impact": "Conversation quality degrades, increasing meeting fatigue and miscommunication risk.",
        "severity_boost": 12,
    },
    {
        "id": "controller_disconnected",
        "keywords": [
            "controller disconnected",
            "zoom room controller disconnected",
            "room controller offline",
            "controller not pairing",
            "touch panel offline",
        ],
        "causes": [
            {"name": "Local network or VLAN interruption", "weight": 0.83, "category": "Network"},
            {"name": "Controller pairing token expired", "weight": 0.77, "category": "Configuration"},
            {"name": "Controller OS process hung; reboot required", "weight": 0.72, "category": "Software"},
            {"name": "Battery or power delivery issue", "weight": 0.69, "category": "Power"},
            {"name": "Room compute service degraded", "weight": 0.65, "category": "System"},
        ],
        "steps": [
            "Check controller network path, SSID/VLAN, and DHCP lease state.",
            "Restart controller app and verify pairing target.",
            "Re-pair controller to room system using approved procedure.",
            "Review room compute service health and restart if required.",
            "Validate power delivery and docking integrity for the panel.",
        ],
        "owner": "Network Team",
        "escalation": "Escalate to Collaboration Engineer if networking is healthy but pairing fails.",
        "impact": "In-room controls are unavailable, increasing setup time and support load.",
        "severity_boost": 13,
    },
]

DEFAULT_RULE = {
    "id": "generic",
    "causes": [
        {"name": "Transient service degradation", "weight": 0.58, "category": "Software"},
        {"name": "Recent configuration drift", "weight": 0.56, "category": "Configuration"},
        {"name": "Physical endpoint instability", "weight": 0.54, "category": "Physical Connectivity"},
    ],
    "steps": [
        "Validate room endpoint power, network, and physical connections.",
        "Restart room compute and affected peripheral endpoints.",
        "Compare current settings with last known good room baseline.",
        "Review recent changes and roll back if unapproved drift is found.",
    ],
    "owner": "AV Technician",
    "escalation": "Escalate to Collaboration Engineer if issue persists after baseline checks.",
    "impact": "Meeting reliability is at risk until root cause is isolated and remediated.",
    "severity_boost": 8,
}

CRITICALITY_WEIGHT = {
    "low": 8,
    "medium": 16,
    "high": 24,
    "executive / boardroom": 30,
}

SEVERITY_LABELS = [
    (80, "Critical"),
    (62, "High"),
    (40, "Medium"),
    (0, "Low"),
]

OWNER_PRIORITY = [
    "AV Technician",
    "Collaboration Engineer",
    "SaaS Admin",
    "Network Team",
    "AV Engineer",
]


def find_matching_rules(issue_text: str) -> List[Dict[str, Any]]:
    """Return all rules whose keyword matches the issue text."""
    text = (issue_text or "").lower()
    matches: List[Dict[str, Any]] = []
    for rule in ISSUE_RULES:
        if any(keyword in text for keyword in rule["keywords"]):
            matches.append(rule)
    return matches


def severity_label(score: int) -> str:
    """Translate numeric severity to a human-friendly label."""
    for threshold, label in SEVERITY_LABELS:
        if score >= threshold:
            return label
    return "Low"
