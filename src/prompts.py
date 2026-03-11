"""Prompt templates and summary builders for future LLM integration."""

from __future__ import annotations

from textwrap import dedent
from typing import Any, Dict

INCIDENT_SUMMARY_TEMPLATE = dedent(
    """
    Incident overview:
    {overview}

    Probable root cause:
    {root_cause}

    Recommended next actions:
    {next_actions}

    Escalation owner:
    {owner}

    Business impact:
    {business_impact}

    Suggested ticket note:
    {ticket_note}
    """
).strip()

LLM_DIAGNOSTIC_PROMPT_TEMPLATE = dedent(
    """
    You are an enterprise AV diagnostics assistant.

    Analyze the incident below and return:
    - top probable causes with confidence
    - prioritized troubleshooting plan
    - recommended owner and escalation path
    - business impact statement

    Incident:
    {incident_json}

    Room metadata:
    {room_json}

    Historical context:
    {history_json}
    """
).strip()


def build_incident_summary(incident: Dict[str, Any], diagnosis: Dict[str, Any]) -> str:
    """Render a structured incident summary suitable for Jira/ServiceNow."""
    top_cause = diagnosis["top_causes"][0]["cause"] if diagnosis.get("top_causes") else "Under investigation"
    actions = "\n".join([f"- {step}" for step in diagnosis.get("troubleshooting_steps", [])[:5]])

    overview = (
        f"{incident['issue_title']} reported in {incident['room_name']} ({incident['office_location']}) "
        f"on {incident['time_of_incident']}. Platform: {incident['platform']}. "
        f"Device: {incident['device_type']}. Event criticality: {incident['event_criticality']}."
    )

    ticket_note = (
        f"Severity {diagnosis['severity']} ({diagnosis['severity_score']}/100), "
        f"confidence {diagnosis['confidence']}%. Top cause: {top_cause}. "
        f"Owner: {diagnosis['recommended_owner']}."
    )

    return INCIDENT_SUMMARY_TEMPLATE.format(
        overview=overview,
        root_cause=top_cause,
        next_actions=actions,
        owner=diagnosis["recommended_owner"],
        business_impact=diagnosis["business_impact"],
        ticket_note=ticket_note,
    )


def build_llm_prompt_payload(
    incident: Dict[str, Any],
    room_metadata: Dict[str, Any],
    history_context: Dict[str, Any],
) -> str:
    """Return an LLM-ready prompt string for future model integrations."""
    return LLM_DIAGNOSTIC_PROMPT_TEMPLATE.format(
        incident_json=incident,
        room_json=room_metadata,
        history_json=history_context,
    )
