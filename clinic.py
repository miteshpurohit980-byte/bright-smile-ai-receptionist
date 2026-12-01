"""Clinic rules: hours, services, slot availability, appointments. No I/O, no network.

Everything here is fictional. Slot availability is deterministic (same day, same
open slots) so a demo never behaves differently twice.
"""
from __future__ import annotations

import zlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

CLINIC_NAME = "Bright Smile Dental Clinic"
CLINIC_TZ = ZoneInfo("Asia/Kolkata")
SLOT_MIN = 30
BOOKING_WINDOW_DAYS = 14
MIN_LEAD_MIN = 60  # no bookings starting within the next hour

# service -> (units of 30 min, blurb)
SERVICES: dict[str, tuple[int, str]] = {
    "Check-up & cleaning": (2, "45-60 min"),
    "Tooth pain / emergency": (1, "30 min"),
    "Filling": (2, "45-60 min"),
    "Teeth whitening": (2, "60 min"),
    "Braces / aligner consult": (1, "30 min"),
    "Root canal consult": (1, "30 min"),
}

# weekday (Mon=0) -> list of (open, close) in minutes after midnight
HOURS: dict[int, list[tuple[int, int]]] = {
    **{d: [(9 * 60, 13 * 60), (14 * 60, 18 * 60)] for d in range(5)},
    5: [(9 * 60, 14 * 60)],
}

HOURS_TEXT = [
    ("Mon - Fri", "9:00 AM - 6:00 PM (closed 1-2 PM for lunch)"),
    ("Saturday", "9:00 AM - 2:00 PM"),
    ("Sunday", "Closed"),
]


def now() -> datetime:
    return datetime.now(CLINIC_TZ)


def fmt_time(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {suffix}"


def fmt_date(d: date, long: bool = False) -> str:
    if long:
        return d.strftime("%A, %-d %B")
    return d.strftime("%a %-d %b")


def is_open_day(d: date) -> bool:
    return d.weekday() in HOURS


def _is_open_at(d: date, start: int) -> bool:
    return any(o <= start and start + SLOT_MIN <= c for o, c in HOURS.get(d.weekday(), []))


def _seed_taken(d: date, start: int) -> bool:
    """About a third of slots are already taken by other (imaginary) patients."""
    return zlib.crc32(f"{d.isoformat()}-{start}".encode()) % 100 < 33


@dataclass
class Appointment:
    ref: str
    name: str
    phone: str
    service: str
    day: date
    start: int  # minutes after midnight

    @property
    def units(self) -> int:
        return SERVICES[self.service][0]

    @property
    def end(self) -> int:
        return self.start + self.units * SLOT_MIN

    def blocks(self) -> set[tuple[date, int]]:
        return {(self.day, self.start + i * SLOT_MIN) for i in range(self.units)}


def bookable_days(today: datetime | None = None) -> list[date]:
    t = today or now()
    out = []
    for i in range(BOOKING_WINDOW_DAYS + 1):
        d = t.date() + timedelta(days=i)
        if is_open_day(d) and free_starts(d, 1, [], t):
            out.append(d)
    return out


def free_starts(d: date, units: int, appts: list[Appointment], today: datetime | None = None,
                ignore_ref: str | None = None) -> list[int]:
    """Start times (minutes) on day d where `units` consecutive free slots exist."""
    t = today or now()
    held: set[tuple[date, int]] = set()
    for a in appts:
        if a.ref != ignore_ref:
            held |= a.blocks()
    earliest = None
    if d == t.date():
        earliest = t.hour * 60 + t.minute + MIN_LEAD_MIN
    starts = []
    for o, c in HOURS.get(d.weekday(), []):
        s = o
        while s + units * SLOT_MIN <= c:
            ok = all(
                _is_open_at(d, s + i * SLOT_MIN)
                and not _seed_taken(d, s + i * SLOT_MIN)
                and (d, s + i * SLOT_MIN) not in held
                for i in range(units)
            )
            if ok and (earliest is None or s >= earliest):
                starts.append(s)
            s += SLOT_MIN
    return starts


def normalize_phone(text: str) -> str | None:
    digits = "".join(ch for ch in text if ch.isdigit())
    if len(digits) >= 10:
        return digits[-10:]
    return None


def valid_name(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 2 and len(text.strip()) <= 60


def demo_appointment(appts: list[Appointment], today: datetime | None = None) -> Appointment:
    """A pre-booked fictional patient so reschedule/cancel can be shown immediately."""
    t = today or now()
    for d in bookable_days(t)[2:]:
        starts = free_starts(d, SERVICES["Check-up & cleaning"][0], appts, t)
        if starts:
            s = starts[len(starts) // 2]
            return Appointment("BSD-1001", "Aarav Mehta", "9000012345", "Check-up & cleaning", d, s)
    raise RuntimeError("no free day for demo appointment")


def next_ref(appts: list[Appointment]) -> str:
    return f"BSD-{1001 + len(appts) + 1}"
