"""Calendar entries for the wedding: a Google Calendar link and an iCalendar file (RFC 5545)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import quote, urlencode

CEREMONY_MINUTES = 90
KOREA_TIME = timezone(timedelta(hours=9), "KST")
GOOGLE_CALENDAR_URL = "https://calendar.google.com/calendar/render"
LINE_OCTETS = 75


def event_window_utc(event_date: date, event_time: time) -> tuple[datetime, datetime]:
    """Return the ceremony's start and end as UTC datetimes; the input is Korea time (UTC+9, no daylight saving)."""
    start = datetime.combine(event_date, event_time, KOREA_TIME).astimezone(timezone.utc)
    return start, start + timedelta(minutes=CEREMONY_MINUTES)


def utc_stamp(moment: datetime) -> str:
    return f"{moment.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"


def google_calendar_url(summary: str, location: str, details: str, start: datetime, end: datetime) -> str:
    query = urlencode(
        {
            "action": "TEMPLATE",
            "text": summary,
            "dates": f"{utc_stamp(start)}/{utc_stamp(end)}",
            "details": details,
            "location": location,
        },
        safe=":/",
        quote_via=quote,
    )
    return f"{GOOGLE_CALENDAR_URL}?{query}"


def escape_text(value: str) -> str:
    """Escape an iCalendar TEXT value."""
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return value.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


def fold(line: str) -> str:
    """Fold a content line at character boundaries so no physical line exceeds 75 octets."""
    parts, current, size = [], "", 0
    for character in line:
        width = len(character.encode("utf-8"))
        if size + width > LINE_OCTETS:
            parts.append(current)
            current, size = " ", 1
        current += character
        size += width
    parts.append(current)
    return "\r\n".join(parts)


def calendar_file(summary: str, location: str, details: str, url: str,
                  start: datetime, end: datetime, uid: str) -> str:
    """Return the iCalendar text for one event, with CRLF line ends and times in UTC."""
    lines = (
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//wedding-invitation//calendar_event//KO",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{escape_text(uid)}",
        f"DTSTAMP:{utc_stamp(start)}",
        f"DTSTART:{utc_stamp(start)}",
        f"DTEND:{utc_stamp(end)}",
        f"SUMMARY:{escape_text(summary)}",
        f"LOCATION:{escape_text(location)}",
        f"DESCRIPTION:{escape_text(details)}",
        f"URL:{url}",
        "END:VEVENT",
        "END:VCALENDAR",
    )
    return "".join(fold(line) + "\r\n" for line in lines)
