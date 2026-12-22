"""A calendar entry that brings somebody back to say whether they got on.

A check-in lives on the phone and the server never hears of it, so there is nobody for the
server to remind. A calendar is the one thing already on every phone that can knock later
without an account, a stored push subscription, or an app installed to the home screen.

It names the sailing and nothing about the person: when they joined the line stays where the
check-in put it. The entry is built from the same three fields every page view already sends.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

#: How long after the scheduled departure to ask. The crossing is about fifty minutes, so
#: this lands as people are driving off or already have: late enough that a boat running a
#: little behind has gone, early enough that the queue is still a memory and not a guess.
REMIND_AFTER = timedelta(minutes=60)

#: RFC 5545 caps a content line at 75 octets, continued with CRLF and one space.
_LINE_OCTETS = 75


def _escape(text: str) -> str:
    for raw, escaped in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\n", "\\n")):
        text = text.replace(raw, escaped)
    return text


def _fold(line: str) -> str:
    """Fold by octet but break between characters, so an accented name is never cut in half."""
    chunks, current, room = [], "", _LINE_OCTETS
    for char in line:
        size = len(char.encode("utf-8"))
        if size > room:
            chunks.append(current)
            # The leading space of a continuation counts towards its own 75.
            current, room = "", _LINE_OCTETS - 1
        current += char
        room -= size
    return "\r\n ".join([*chunks, current])


def build(
    *, uid: str, departure: datetime, terminal: str, url: str, now: datetime
) -> str:
    """One event with an alarm at its start. `departure` is the scheduled time, in local time."""

    def stamp(moment: datetime) -> str:
        return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")

    hhmm = departure.strftime("%H:%M")
    # Added as UTC so an hour is an hour across a clock change.
    start = departure.astimezone(UTC) + REMIND_AFTER
    question = _escape(f"Did you get on the {hhmm} from {terminal}?")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FerryCast//Check-in reminder//EN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{stamp(now)}",
        f"DTSTART:{stamp(start)}",
        f"DTEND:{stamp(start + timedelta(minutes=5))}",
        f"SUMMARY:{question}",
        f"DESCRIPTION:{_escape(f'Two taps, and the next person knows: {url}')}",
        f"URL:{url}",
        # A nudge, not an appointment: it must not show somebody as busy.
        "TRANSP:TRANSPARENT",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{question}",
        "TRIGGER:PT0S",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
