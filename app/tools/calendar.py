"""Google Calendar-backed calendar tool.

The meeting workflow uses this tool to check availability.
It reads configuration from environment variables:

- GOOGLE_SERVICE_ACCOUNT_FILE: path to service account JSON
- GOOGLE_CALENDAR_ID: calendar id to query (default: 'primary')
"""

import os
from datetime import datetime, date as _date, timedelta

from google.oauth2 import service_account
from googleapiclient.discovery import build

from agents import function_tool


# Use read/write scope so we can also create events.
SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _get_calendar_service():
    """Create a Google Calendar API service using a service account."""
    creds_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    if not creds_file:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_FILE is not set")

    creds = service_account.Credentials.from_service_account_file(
        creds_file, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=creds)


@function_tool
def list_events(for_date: str | None = None) -> str:
    """List real Google Calendar events for a date (YYYY-MM-DD)."""
    target = for_date or _date.today().isoformat()
    calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")

    # Time range: whole day in UTC
    start_dt = datetime.fromisoformat(target)
    end_dt = start_dt + timedelta(days=1)
    time_min = start_dt.isoformat() + "Z"
    time_max = end_dt.isoformat() + "Z"

    service = _get_calendar_service()
    events_result = (
        service.events()
        .list(
            calendarId=calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    events = events_result.get("items", [])

    if not events:
        return f"No events found for {target}."

    lines = []
    for e in events:
        start = e["start"].get("dateTime", e["start"].get("date", ""))
        summary = e.get("summary", "(no title)")
        location = e.get("location", "")
        line = f"{start} - {summary}"
        if location:
            line += f" @ {location}"
        lines.append(line)

    return "Events for " + target + ":\n" + "\n".join(lines)


@function_tool
def create_event(
    summary: str,
    date: str,
    start_time: str,
    end_time: str,
    description: str | None = None,
    location: str | None = None,
    time_zone: str | None = None,
) -> str:
    """
    Create a calendar event on the configured Google Calendar.

    Args:
        summary: Short title of the event.
        date: Date in YYYY-MM-DD (calendar local date).
        start_time: Start time, e.g. "14:00".
        end_time: End time, e.g. "14:30".
        description: Optional longer description.
        location: Optional location/meeting link.
        time_zone: IANA time zone name (e.g. "Asia/Manila"); defaults to calendar or env.
    """
    calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
    tz = time_zone or os.getenv("GOOGLE_CALENDAR_TZ", "Asia/Manila")

    start_dt = f"{date}T{start_time}:00"
    end_dt = f"{date}T{end_time}:00"

    service = _get_calendar_service()
    event_body = {
        "summary": summary,
        "description": description or "",
        "location": location or "",
        "start": {"dateTime": start_dt, "timeZone": tz},
        "end": {"dateTime": end_dt, "timeZone": tz},
    }

    created = (
        service.events()
        .insert(calendarId=calendar_id, body=event_body)
        .execute()
    )

    html_link = created.get("htmlLink", "")
    event_id = created.get("id", "")
    return f"Created event '{summary}' on {date} from {start_time} to {end_time} (id={event_id}). Link: {html_link}"

