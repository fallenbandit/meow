"""Compute summary from session events."""

from backend.models.event import Event
from backend.models.session import Session


def generate_summary(session: Session, events: list[Event]) -> dict:
    """Analyze session events and produce summary metrics plus a narrative.

    Returns a dict with aligned_minutes, drift_count, shortcut_count,
    approval_count, and narrative.
    """
    drift_count = 0
    shortcut_count = 0
    approval_count = 0
    aligned_events = 0
    total_scored = 0

    for event in events:
        if event.event_type == "drift_detected":
            drift_count += 1
        elif event.event_type == "shortcut_detected":
            shortcut_count += 1
        elif event.event_type in ("approval_requested",):
            approval_count += 1

        if event.event_type == "alignment_scored":
            total_scored += 1
            if event.state in ("on_task", "plausibly_related"):
                aligned_events += 1

    # Estimate aligned minutes from session duration and on-task ratio.
    total_minutes = 0.0
    if session.started_at:
        end = session.ended_at or session.started_at
        total_minutes = max((end - session.started_at).total_seconds() / 60.0, 0.0)

    if total_scored > 0:
        aligned_minutes = round(total_minutes * (aligned_events / total_scored), 1)
    else:
        aligned_minutes = round(total_minutes, 1)

    # Build narrative.
    parts: list[str] = []
    parts.append(f"{int(total_minutes)}-minute study session.")

    child_name = getattr(session, "child", None)
    if child_name and hasattr(child_name, "name"):
        parts[0] = f"{int(total_minutes)}-minute study session for {child_name.name}."

    if drift_count == 0 and shortcut_count == 0:
        parts.append("Stayed aligned throughout.")
    else:
        if drift_count > 0:
            parts.append(f"Drifted {drift_count} time{'s' if drift_count != 1 else ''}.")
        if shortcut_count > 0:
            parts.append(
                f"Redirected from direct-answer seeking {shortcut_count} time{'s' if shortcut_count != 1 else ''}."
            )

    if approval_count > 0:
        parts.append(
            f"Requested {approval_count} exception{'s' if approval_count != 1 else ''}."
        )

    narrative = " ".join(parts)

    return {
        "aligned_minutes": aligned_minutes,
        "drift_count": drift_count,
        "shortcut_count": shortcut_count,
        "approval_count": approval_count,
        "narrative": narrative,
    }
