"""Streamlit frontend for CollabTech AI - AV Diagnostics Agent."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from src.diagnostics import diagnose_incident
    from src.mock_data import OFFICES, ensure_mock_data
    from src.prompts import build_incident_summary, build_llm_prompt_payload
    from src.utils import calculate_dashboard_metrics, score_to_health_label
except ModuleNotFoundError:
    from diagnostics import diagnose_incident
    from mock_data import OFFICES, ensure_mock_data
    from prompts import build_incident_summary, build_llm_prompt_payload
    from utils import calculate_dashboard_metrics, score_to_health_label

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


st.set_page_config(
    page_title="CollabTech AI - AV Diagnostics Agent",
    page_icon="🎛️",
    layout="wide",
)

st.markdown(
    """
    <style>
      .main {
        background: linear-gradient(180deg, #f7fafc 0%, #ffffff 100%);
      }
      .title-text {
        font-size: 2.0rem;
        font-weight: 700;
        color: #112d4e;
      }
      .subtitle-text {
        color: #4f647f;
        margin-top: -6px;
      }
      .summary-box {
        background: #f8fbff;
        border: 1px solid #d7e7ff;
        border-radius: 10px;
        padding: 1rem;
      }
      .badge {
        padding: 0.25rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        color: #0b3a66;
        background: #e8f2ff;
        border: 1px solid #bfd9ff;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _load_data() -> Dict[str, List[Dict[str, Any]]]:
    return ensure_mock_data(DATA_DIR)


def _init_state(seed_data: Dict[str, List[Dict[str, Any]]]) -> None:
    if "incident_records" not in st.session_state:
        st.session_state.incident_records = [dict(incident) for incident in seed_data["incidents"]]
    if "latest_triage" not in st.session_state:
        st.session_state.latest_triage = None


seed_data = _load_data()
_init_state(seed_data)

rooms_df = pd.DataFrame(seed_data["rooms"])
devices_df = pd.DataFrame(seed_data["devices"])
incidents_df = pd.DataFrame(st.session_state.incident_records)


def render_header() -> None:
    st.markdown('<div class="title-text">CollabTech AI - AV Diagnostics Agent</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="subtitle-text">AI-assisted incident triage and operational health insights for enterprise collaboration spaces.</div>',
        unsafe_allow_html=True,
    )


def _format_criticality_badge(value: str) -> str:
    return f"<span class='badge'>{value.title()}</span>"


def render_dashboard() -> None:
    st.subheader("Operations Dashboard")
    metrics = calculate_dashboard_metrics(rooms_df, devices_df, incidents_df)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total Rooms", metrics["total_rooms"])
    m2.metric("Healthy Rooms", metrics["healthy_rooms"])
    m3.metric("Warning Rooms", metrics["warning_rooms"])
    m4.metric("Critical Incidents", metrics["critical_incidents"])
    m5.metric("Total Devices", metrics["total_devices"])

    col_left, col_right = st.columns([1.3, 1])

    with col_left:
        st.markdown("#### Open Incidents by Category")
        open_incidents = metrics["open_incidents"]
        if not open_incidents.empty:
            category_counts = (
                open_incidents.groupby("probable_cause_category").size().reset_index(name="count").sort_values("count", ascending=False)
            )
            fig = px.bar(
                category_counts,
                x="probable_cause_category",
                y="count",
                color="count",
                color_continuous_scale="Blues",
                labels={"probable_cause_category": "Root Cause Category", "count": "Open Incidents"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No open incidents found.")

    with col_right:
        st.markdown("#### Most Common Issue Types")
        if not incidents_df.empty:
            top_issues = incidents_df["issue_title"].value_counts().head(7).reset_index()
            top_issues.columns = ["Issue Type", "Count"]
            st.dataframe(top_issues, use_container_width=True, hide_index=True)
        else:
            st.info("No incidents available.")

    trend_col, pie_col = st.columns(2)

    with trend_col:
        st.markdown("#### Incident Trend (Last 90 Days)")
        if not incidents_df.empty:
            trend_df = incidents_df.copy()
            trend_df["incident_date"] = pd.to_datetime(trend_df["time_of_incident"], errors="coerce").dt.date
            trend_df = trend_df.dropna(subset=["incident_date"])
            trend = trend_df.groupby("incident_date").size().reset_index(name="incidents")
            fig = px.line(trend, x="incident_date", y="incidents", markers=True)
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Incidents", xaxis_title="Date")
            st.plotly_chart(fig, use_container_width=True)

    with pie_col:
        st.markdown("#### Root Cause Category Mix")
        if not incidents_df.empty:
            cause_mix = incidents_df["probable_cause_category"].fillna("General").value_counts().reset_index()
            cause_mix.columns = ["Category", "Count"]
            fig = px.pie(cause_mix, values="Count", names="Category", hole=0.45)
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), legend_title_text="Category")
            st.plotly_chart(fig, use_container_width=True)


def _get_room_metadata(room_name: str, office_location: str) -> Dict[str, Any] | None:
    match = rooms_df[(rooms_df["room_name"] == room_name) & (rooms_df["office_location"] == office_location)]
    if match.empty:
        return None
    return match.iloc[0].to_dict()


def _get_room_devices(room_name: str) -> pd.DataFrame:
    return devices_df[devices_df["room_name"] == room_name].copy()


def render_incident_form() -> None:
    st.subheader("Incident Triage Assistant")

    with st.form("incident_form"):
        c1, c2 = st.columns(2)
        with c1:
            office_location = st.selectbox("Office Location", options=sorted(OFFICES))
            room_options = sorted(rooms_df[rooms_df["office_location"] == office_location]["room_name"].tolist())
            room_name = st.selectbox("Room Name", options=room_options if room_options else ["N/A"])
            room_type = st.selectbox("Room Type", options=["Conference Room", "Boardroom", "Event Space", "Huddle Room"])
            device_type = st.selectbox("Device Type", options=["Camera", "Microphone", "Speaker", "Controller", "Display", "Zoom Room System"])

        with c2:
            platform = st.selectbox("Collaboration Platform", options=["Zoom", "Google Meet", "Teams", "Other"])
            issue_title = st.text_input("Issue Title", placeholder="Microphone not detected in Zoom Room")
            issue_description = st.text_area(
                "Issue Description",
                placeholder="Describe observed behavior, error messages, and when it started.",
            )
            event_criticality = st.selectbox(
                "Event Criticality",
                options=["low", "medium", "high", "executive / boardroom"],
            )
            incident_time = st.datetime_input("Time of Incident", value=datetime.now())

        submitted = st.form_submit_button("Run Diagnostics", type="primary")

    if submitted:
        if not issue_title.strip() or not issue_description.strip():
            st.error("Issue title and description are required for diagnostics.")
            return

        room_metadata = _get_room_metadata(room_name, office_location)
        incident_payload = {
            "office_location": office_location,
            "room_name": room_name,
            "room_type": room_type,
            "device_type": device_type,
            "platform": platform,
            "issue_title": issue_title.strip(),
            "issue_description": issue_description.strip(),
            "event_criticality": event_criticality,
            "time_of_incident": incident_time.isoformat(timespec="minutes"),
        }

        diagnosis = diagnose_incident(incident_payload, room_metadata)
        summary = build_incident_summary(incident_payload, diagnosis)

        st.session_state.latest_triage = {
            "incident_payload": incident_payload,
            "diagnosis": diagnosis,
            "summary": summary,
            "room_metadata": room_metadata,
        }

        new_incident = {
            "incident_id": f"INC-NEW-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            **incident_payload,
            "severity": diagnosis["severity"],
            "status": "Open",
            "probable_cause_category": diagnosis["root_cause_category"],
            "owner_group": diagnosis["recommended_owner"],
            "business_impact": diagnosis["business_impact"],
            "resolution_notes": "Generated by CollabTech AI prototype.",
        }
        st.session_state.incident_records.insert(0, new_incident)
        st.info("Incident has been added to mock history as an open item.")

    if not st.session_state.latest_triage:
        return

    incident_payload = st.session_state.latest_triage["incident_payload"]
    diagnosis = st.session_state.latest_triage["diagnosis"]
    summary = st.session_state.latest_triage["summary"]
    room_metadata = st.session_state.latest_triage["room_metadata"]
    issue_title = incident_payload["issue_title"]
    room_name = incident_payload["room_name"]
    event_criticality = incident_payload["event_criticality"]

    st.markdown("### Diagnostic Results")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Severity", diagnosis["severity"])
    d2.metric("Severity Score", f"{diagnosis['severity_score']}/100")
    d3.metric("Confidence", f"{diagnosis['confidence']}%")
    d4.markdown(f"Criticality: {_format_criticality_badge(event_criticality)}", unsafe_allow_html=True)

    result_left, result_right = st.columns([1.2, 1])

    with result_left:
        st.markdown("#### Top Probable Causes")
        causes_df = pd.DataFrame(diagnosis["top_causes"])
        causes_df["score"] = (causes_df["score"] * 100).round(1).astype(str) + "%"
        causes_df = causes_df.rename(columns={"cause": "Likely Cause", "score": "Model Confidence", "category": "Category"})
        st.dataframe(causes_df, use_container_width=True, hide_index=True)

        st.markdown("#### Ordered Troubleshooting Steps")
        for idx, step in enumerate(diagnosis["troubleshooting_steps"], start=1):
            st.write(f"{idx}. {step}")

        st.markdown("#### Escalation & Impact")
        st.write(f"**Recommended owner:** {diagnosis['recommended_owner']}")
        st.write(f"**Escalation guidance:** {diagnosis['escalation_guidance']}")
        st.write(f"**Business impact:** {diagnosis['business_impact']}")

    with result_right:
        st.markdown("#### AI Summary Panel")
        st.markdown(f"<div class='summary-box'><pre>{summary}</pre></div>", unsafe_allow_html=True)

        st.download_button(
            "Export Incident Summary (.txt)",
            data=summary,
            file_name=f"incident_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

        if st.button("Create Ticket (Mock)", type="secondary", use_container_width=True):
            ticket_note = (
                f"[JIRA NOTE] {issue_title} | Room: {room_name} | Owner: {diagnosis['recommended_owner']} | "
                f"Severity: {diagnosis['severity']} ({diagnosis['severity_score']}/100) | "
                f"Top Cause: {diagnosis['top_causes'][0]['cause']}"
            )
            st.success("Mock ticket payload generated for Jira/ServiceNow handoff.")
            st.code(ticket_note)

    if room_metadata:
        with st.expander("Room & Device Metadata Context", expanded=False):
            st.json(room_metadata)
            room_devices = _get_room_devices(room_name)
            st.dataframe(room_devices[["device_id", "device_type", "vendor", "model", "status", "firmware_status"]], use_container_width=True)

    with st.expander("LLM-ready Prompt Preview", expanded=False):
        history_context = {
            "related_incidents": incidents_df[incidents_df["room_name"] == room_name].head(3).to_dict(orient="records")
        }
        prompt_preview = build_llm_prompt_payload(incident_payload, room_metadata or {}, history_context)
        st.code(prompt_preview, language="markdown")


def render_incident_history() -> None:
    st.subheader("Incident History")
    history_df = pd.DataFrame(st.session_state.incident_records)

    if history_df.empty:
        st.info("No incident records available.")
        return

    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        selected_location = st.multiselect("Location", options=sorted(history_df["office_location"].dropna().unique()))
    with f2:
        selected_severity = st.multiselect("Severity", options=sorted(history_df["severity"].dropna().unique()))
    with f3:
        selected_device = st.multiselect("Device Type", options=sorted(history_df["device_type"].dropna().unique()))
    with f4:
        selected_platform = st.multiselect("Platform", options=sorted(history_df["platform"].dropna().unique()))
    with f5:
        selected_status = st.multiselect("Status", options=sorted(history_df["status"].dropna().unique()))

    filtered = history_df.copy()
    if selected_location:
        filtered = filtered[filtered["office_location"].isin(selected_location)]
    if selected_severity:
        filtered = filtered[filtered["severity"].isin(selected_severity)]
    if selected_device:
        filtered = filtered[filtered["device_type"].isin(selected_device)]
    if selected_platform:
        filtered = filtered[filtered["platform"].isin(selected_platform)]
    if selected_status:
        filtered = filtered[filtered["status"].isin(selected_status)]

    filtered = filtered.sort_values("time_of_incident", ascending=False)

    st.dataframe(
        filtered[
            [
                "incident_id",
                "time_of_incident",
                "office_location",
                "room_name",
                "device_type",
                "platform",
                "issue_title",
                "severity",
                "status",
                "owner_group",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )


def render_room_health() -> None:
    st.subheader("Room & Device Health")

    health_df = rooms_df[[
        "room_name",
        "office_location",
        "room_type",
        "devices_installed",
        "last_health_check",
        "room_status",
        "meeting_readiness_score",
    ]].copy()

    c1, c2, c3 = st.columns(3)
    with c1:
        office_filter = st.multiselect("Filter by Office", options=sorted(health_df["office_location"].unique()))
    with c2:
        status_filter = st.multiselect("Filter by Room Status", options=sorted(health_df["room_status"].unique()))
    with c3:
        type_filter = st.multiselect("Filter by Room Type", options=sorted(health_df["room_type"].unique()))

    if office_filter:
        health_df = health_df[health_df["office_location"].isin(office_filter)]
    if status_filter:
        health_df = health_df[health_df["room_status"].isin(status_filter)]
    if type_filter:
        health_df = health_df[health_df["room_type"].isin(type_filter)]

    health_df = health_df.sort_values(["office_location", "room_name"])
    st.dataframe(health_df, use_container_width=True, hide_index=True)

    st.markdown("#### Room Device Inventory")
    selected_room = st.selectbox("Select a room", options=sorted(rooms_df["room_name"].tolist()))
    room_devices = devices_df[devices_df["room_name"] == selected_room][
        ["device_id", "device_type", "vendor", "model", "firmware_status", "network_status", "status", "last_health_check"]
    ]
    st.dataframe(room_devices, use_container_width=True, hide_index=True)


def _simulate_event_readiness(room: Dict[str, Any], room_devices: pd.DataFrame, event_criticality: str) -> Dict[str, Any]:
    base_score = int(room.get("meeting_readiness_score", 80))
    criticality_penalty = {"low": 0, "medium": 4, "high": 8, "executive / boardroom": 12}[event_criticality]
    warning_devices = room_devices[room_devices["status"] == "Warning"].shape[0]
    offline_devices = room_devices[room_devices["status"] == "Offline"].shape[0]

    score = base_score - criticality_penalty - warning_devices * 2 - offline_devices * 8
    score = max(35, min(score, 99))

    checks = {
        "Room network healthy": room.get("network_status") == "Healthy",
        "Room firmware baseline current": room.get("firmware_status") == "Current",
        "Camera endpoint available": not room_devices[(room_devices["device_type"] == "Camera") & (room_devices["status"] == "Offline")].any().any(),
        "Controller connected": not room_devices[(room_devices["device_type"] == "Controller") & (room_devices["status"] != "Healthy")].any().any(),
        "Display signal path healthy": not room_devices[(room_devices["device_type"] == "Display") & (room_devices["status"] == "Offline")].any().any(),
    }

    failed_checks = [name for name, result in checks.items() if not result]
    risks = []
    if failed_checks:
        for check in failed_checks:
            risks.append(f"{check} may fail before event start.")
    if score < 75:
        risks.append("Room readiness score below enterprise meeting threshold.")

    actions = [
        "Run a 10-minute pre-flight test with camera, microphone, and content share.",
        "Validate room controller pairing and reboot stale endpoints.",
        "Confirm latest approved firmware profile is applied to critical devices.",
    ]
    if failed_checks:
        actions.insert(0, "Dispatch AV technician for in-room validation 30 minutes before event.")

    return {
        "score": score,
        "health_label": score_to_health_label(score),
        "passed": [name for name, result in checks.items() if result],
        "failed": failed_checks,
        "risks": risks,
        "actions": actions,
    }


def render_event_readiness() -> None:
    st.subheader("Event Readiness Checker")
    st.caption("Simulate pre-event risk posture for high-visibility meetings.")

    c1, c2 = st.columns(2)
    with c1:
        office = st.selectbox("Office", options=sorted(rooms_df["office_location"].unique()))
    with c2:
        event_criticality = st.selectbox(
            "Event Criticality",
            options=["low", "medium", "high", "executive / boardroom"],
            index=2,
        )

    room_options = sorted(rooms_df[rooms_df["office_location"] == office]["room_name"].tolist())
    selected_room = st.selectbox("Room", options=room_options)

    if st.button("Run Readiness Simulation", type="primary"):
        room = rooms_df[rooms_df["room_name"] == selected_room].iloc[0].to_dict()
        room_devices = devices_df[devices_df["room_name"] == selected_room].copy()
        result = _simulate_event_readiness(room, room_devices, event_criticality)

        r1, r2, r3 = st.columns(3)
        r1.metric("Readiness Score", f"{result['score']}/100")
        r2.metric("Readiness Status", result["health_label"])
        r3.metric("Failed Checks", len(result["failed"]))

        left, right = st.columns(2)
        with left:
            st.markdown("#### Device Checks Passed")
            for item in result["passed"]:
                st.write(f"- {item}")

            st.markdown("#### Device Checks Failed")
            if result["failed"]:
                for item in result["failed"]:
                    st.write(f"- {item}")
            else:
                st.write("- None")

        with right:
            st.markdown("#### Risks Before Event Start")
            if result["risks"]:
                for risk in result["risks"]:
                    st.write(f"- {risk}")
            else:
                st.write("- No high-priority risks detected.")

            st.markdown("#### Recommended Pre-Event Actions")
            for action in result["actions"]:
                st.write(f"- {action}")


render_header()

nav = st.sidebar.radio(
    "Navigation",
    options=[
        "Main Dashboard",
        "Incident Submission",
        "Incident History",
        "Room & Device Health",
        "Event Readiness Checker",
    ],
)

with st.sidebar:
    st.markdown("---")
    st.caption("Prototype mode: using deterministic mock data only.")

if nav == "Main Dashboard":
    render_dashboard()
elif nav == "Incident Submission":
    render_incident_form()
elif nav == "Incident History":
    render_incident_history()
elif nav == "Room & Device Health":
    render_room_health()
elif nav == "Event Readiness Checker":
    render_event_readiness()
