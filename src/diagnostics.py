"""Diagnostic engine for triaging AV and collaboration incidents."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

try:
    from src.rules import CRITICALITY_WEIGHT, DEFAULT_RULE, OWNER_PRIORITY, find_matching_rules, severity_label
except ModuleNotFoundError:
    from rules import CRITICALITY_WEIGHT, DEFAULT_RULE, OWNER_PRIORITY, find_matching_rules, severity_label


def _boost_cause_score(
    cause: Dict[str, Any],
    incident: Dict[str, Any],
    room_metadata: Optional[Dict[str, Any]],
) -> float:
    score = float(cause["weight"])
    category = cause.get("category", "")
    device_type = (incident.get("device_type") or "").lower()
    platform = (incident.get("platform") or "").lower()

    if device_type and device_type in cause["name"].lower():
        score += 0.04

    if platform == "zoom" and "zoom" in cause["name"].lower():
        score += 0.04

    if room_metadata:
        network_status = (room_metadata.get("network_status") or "").lower()
        firmware_status = (room_metadata.get("firmware_status") or "").lower()

        if "network" in category.lower() and network_status in {"degraded", "offline"}:
            score += 0.09
        if "firmware" in category.lower() and firmware_status in {"outdated", "attention"}:
            score += 0.08
        if "power" in category.lower() and (room_metadata.get("room_status") or "").lower() == "warning":
            score += 0.04

    return round(min(score, 0.99), 3)


def _rank_owner(matches: List[Dict[str, Any]], room_metadata: Optional[Dict[str, Any]]) -> str:
    owner_scores = defaultdict(float)
    for rule in matches:
        owner_scores[rule["owner"]] += 1.0

    if room_metadata and (room_metadata.get("network_status") or "").lower() in {"degraded", "offline"}:
        owner_scores["Network Team"] += 0.9

    if not owner_scores:
        return DEFAULT_RULE["owner"]

    sorted_owners = sorted(
        owner_scores.items(),
        key=lambda x: (x[1], -OWNER_PRIORITY.index(x[0]) if x[0] in OWNER_PRIORITY else -99),
        reverse=True,
    )
    return sorted_owners[0][0]


def _derive_business_impact(incident: Dict[str, Any], room_metadata: Optional[Dict[str, Any]]) -> str:
    criticality = (incident.get("event_criticality") or "medium").lower()
    capacity = int(room_metadata.get("capacity", 10)) if room_metadata else 10

    if criticality == "executive / boardroom":
        return "Executive meeting quality is at risk; stakeholder confidence and decision velocity may be impacted."
    if criticality == "high" and capacity >= 16:
        return "Large-room collaboration disruption may delay program milestones and increase support escalations."
    if criticality == "low":
        return "Localized collaboration impact with moderate productivity disruption."
    return "Meeting continuity is degraded, reducing collaboration efficiency and user trust in room reliability."


def _collect_steps(matches: List[Dict[str, Any]]) -> List[str]:
    ordered_steps: List[str] = []
    seen = set()

    for rule in matches or [DEFAULT_RULE]:
        for step in rule["steps"]:
            if step not in seen:
                ordered_steps.append(step)
                seen.add(step)
            if len(ordered_steps) >= 7:
                return ordered_steps

    return ordered_steps[:7]


def _compute_severity_score(
    incident: Dict[str, Any],
    matches: List[Dict[str, Any]],
    room_metadata: Optional[Dict[str, Any]],
) -> int:
    criticality = (incident.get("event_criticality") or "medium").lower()
    base = 24 + CRITICALITY_WEIGHT.get(criticality, CRITICALITY_WEIGHT["medium"])

    rule_boost = max((rule.get("severity_boost", 0) for rule in matches), default=DEFAULT_RULE["severity_boost"])
    score = base + rule_boost

    if room_metadata:
        status = (room_metadata.get("room_status") or "").lower()
        readiness = int(room_metadata.get("meeting_readiness_score", 80))

        if status == "critical":
            score += 14
        elif status == "warning":
            score += 7

        if readiness < 70:
            score += 8

    return max(10, min(score, 98))


def diagnose_incident(
    incident: Dict[str, Any],
    room_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Diagnose an incoming incident using rules + metadata context."""
    issue_text = " ".join(
        [
            str(incident.get("issue_title", "")),
            str(incident.get("issue_description", "")),
            str(incident.get("device_type", "")),
        ]
    ).strip()

    matches = find_matching_rules(issue_text)
    if not matches:
        matches = [DEFAULT_RULE]

    cause_scores: Dict[str, Dict[str, Any]] = {}
    for rule in matches:
        for cause in rule["causes"]:
            adjusted_score = _boost_cause_score(cause, incident, room_metadata)
            existing = cause_scores.get(cause["name"])
            if not existing or adjusted_score > existing["score"]:
                cause_scores[cause["name"]] = {
                    "cause": cause["name"],
                    "score": adjusted_score,
                    "category": cause.get("category", "General"),
                }

    ranked_causes = sorted(cause_scores.values(), key=lambda item: item["score"], reverse=True)
    top_causes = ranked_causes[:3]

    severity_score = _compute_severity_score(incident, matches, room_metadata)
    severity = severity_label(severity_score)

    owner = _rank_owner(matches, room_metadata)
    primary_rule = matches[0] if matches else DEFAULT_RULE

    metadata_alignment = 0
    if room_metadata:
        if (room_metadata.get("network_status") or "").lower() in {"degraded", "offline"}:
            metadata_alignment += 4
        if (room_metadata.get("firmware_status") or "").lower() in {"outdated", "attention"}:
            metadata_alignment += 3

    confidence = min(96, max(52, int((top_causes[0]["score"] * 100) + (len(matches) - 1) * 4 + metadata_alignment)))

    escalation = primary_rule.get("escalation", DEFAULT_RULE["escalation"])
    if severity == "Critical":
        escalation = (
            f"{escalation} Trigger P1 workflow and on-call AV incident bridge if not mitigated within 15 minutes."
        )

    return {
        "incident_timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "severity_score": severity_score,
        "severity": severity,
        "top_causes": top_causes,
        "troubleshooting_steps": _collect_steps(matches),
        "recommended_owner": owner,
        "escalation_guidance": escalation,
        "business_impact": _derive_business_impact(incident, room_metadata),
        "confidence": confidence,
        "root_cause_category": top_causes[0]["category"] if top_causes else "General",
        "matched_rule_ids": [rule.get("id", "generic") for rule in matches],
    }
