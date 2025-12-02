# flask_app/models.py

from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash, check_password_hash

from .db import get_connection


# ---------- User helpers ----------


def create_user(email: str, password: str):
    email = email.lower().strip()
    password_hash = generate_password_hash(password)

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, password_hash),
            )
            conn.commit()
            return cur.lastrowid
        except Exception:
            # Likely UNIQUE constraint violation
            return None


def verify_user(email: str, password: str):
    email = email.lower().strip()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cur.fetchone()
        if not row:
            return None
        if not check_password_hash(row["password_hash"], password):
            return None
        return row


def get_user_by_id(user_id: int):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cur.fetchone()


# ---------- Event creation & access ----------


def create_event(
    name: str,
    start_date: str,
    end_date: str,
    start_time: str,
    end_time: str,
    creator_id: int,
    invite_emails,
) -> int:
    """
    Create an event and its invitee records. Returns event_id.
    """
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO events (name, start_date, end_date, start_time, end_time, creator_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, start_date, end_date, start_time, end_time, creator_id),
        )
        event_id = cur.lastrowid

        # Insert invitee emails
        clean_emails = [
            e.lower().strip() for e in (invite_emails or []) if e.strip()
        ]
        for email in clean_emails:
            cur.execute(
                "INSERT INTO event_invites (event_id, email) VALUES (?, ?)",
                (event_id, email),
            )

        conn.commit()
        return event_id


def get_event(event_id: int):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM events WHERE id = ?", (event_id,))
        return cur.fetchone()


def get_events_for_email(user_email: str):
    """
    Return all events where the user is either:
    - the creator, or
    - listed as an invitee.
    """
    email = user_email.lower().strip()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                e.*,
                u.email AS creator_email
            FROM events e
            JOIN users u ON e.creator_id = u.id
            LEFT JOIN event_invites i ON e.id = i.event_id
            WHERE i.email = ? OR u.email = ?
            GROUP BY e.id
            ORDER BY e.start_date, e.start_time
            """,
            (email, email),
        )
        return cur.fetchall()


def user_can_access_event(user_email: str, event_id: int) -> bool:
    """
    Return True if user is either:
    - the creator of the event, or
    - an invitee of the event.
    """
    email = user_email.lower().strip()

    with get_connection() as conn:
        cur = conn.cursor()

        # Look up user id
        cur.execute("SELECT id FROM users WHERE email = ?", (email,))
        row = cur.fetchone()
        if not row:
            return False
        user_id = row["id"]

        cur.execute(
            """
            SELECT COUNT(*) AS c
            FROM events e
            LEFT JOIN event_invites i ON e.id = i.event_id
            WHERE e.id = ?
              AND (i.email = ? OR e.creator_id = ?)
            """,
            (event_id, email, user_id),
        )
        res = cur.fetchone()
        return res["c"] > 0


# ---------- Time helpers (days & slots) ----------


def _parse_date(date_str: str) -> datetime:
    # Expecting YYYY-MM-DD from <input type="date">
    return datetime.strptime(date_str, "%Y-%m-%d")


def _parse_time(time_str: str) -> datetime:
    # Expecting HH:MM (24h) from <input type="time">
    # Use arbitrary date
    return datetime.strptime(time_str, "%H:%M")


def get_event_days(event_row):
    """
    Build a list of day objects:
    [
      {"index": 0, "label": "Tue 12/02"},
      {"index": 1, "label": "Wed 12/03"},
      ...
    ]
    """
    start = _parse_date(event_row["start_date"])
    end = _parse_date(event_row["end_date"])

    days = []
    index = 0
    current = start
    while current <= end:
        label = current.strftime("%a %m/%d")
        days.append({"index": index, "label": label, "date": current.date()})
        index += 1
        current += timedelta(days=1)
    return days


def get_event_slots(event_row):
    """
    Build a list of slot objects with 30-min increments between
    start_time and end_time. End time is exclusive.
    [
      {"index": 0, "label": "12:30 PM – 1:00 PM"},
      ...
    ]
    """
    start = _parse_time(event_row["start_time"])
    end = _parse_time(event_row["end_time"])

    slots = []
    index = 0
    current = start
    while current < end:
        next_time = current + timedelta(minutes=30)
        label = f"{current.strftime('%-I:%M %p')} – {next_time.strftime('%-I:%M %p')}"
        slots.append(
            {"index": index, "label": label, "start": current.time(), "end": next_time.time()}
        )
        index += 1
        current = next_time
    return slots


# ---------- Availability & heatmap ----------


def get_user_availability_map(event_id: int, user_id: int):
    """
    Return mapping "day-slot" -> status for a given user.
    """
    result = {}
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT day_index, slot_index, status
            FROM availability
            WHERE event_id = ? AND user_id = ?
            """,
            (event_id, user_id),
        )
        for row in cur.fetchall():
            key = f"{row['day_index']}-{row['slot_index']}"
            result[key] = row["status"]
    return result


def get_event_heatmap_counts(event_id: int):
    """
    Return mapping "day-slot" -> {available, maybe, unavailable}
    aggregated across all users.
    """
    result = {}
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT day_index, slot_index, status, COUNT(*) AS c
            FROM availability
            WHERE event_id = ?
            GROUP BY day_index, slot_index, status
            """,
            (event_id,),
        )
        for row in cur.fetchall():
            key = f"{row['day_index']}-{row['slot_index']}"
            if key not in result:
                result[key] = {"available": 0, "maybe": 0, "unavailable": 0}
            result[key][row["status"]] = row["c"]
    return result


def set_availability(
    event_id: int,
    user_id: int,
    day_index: int,
    slot_index: int,
    status: str,
):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO availability (event_id, user_id, day_index, slot_index, status)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(event_id, user_id, day_index, slot_index)
            DO UPDATE SET status = excluded.status
            """,
            (event_id, user_id, day_index, slot_index, status),
        )
        conn.commit()


# ---------- Best time calculation ----------


def compute_best_time(event_row, event_id: int):
    """
    Return dict for template/JSON:

    {
        "has_data": bool,
        "date": "Tuesday, April 16",
        "time_range": "2:00 PM – 2:30 PM",
        "message": "...",
        "available_count": int,
        "unavailable_count": int
    }
    """
    days = get_event_days(event_row)
    slots = get_event_slots(event_row)
    heatmap = get_event_heatmap_counts(event_id)

    # Build convenient lookups
    day_lookup = {d["index"]: d for d in days}
    slot_lookup = {s["index"]: s for s in slots}

    best = None  # (avail_count, -unavail_count, day_index, slot_index)

    any_data = False

    for d in days:
        for s in slots:
            key = f"{d['index']}-{s['index']}"
            counts = heatmap.get(
                key, {"available": 0, "maybe": 0, "unavailable": 0}
            )
            a = counts["available"]
            u = counts["unavailable"]

            if a > 0 or u > 0 or counts["maybe"] > 0:
                any_data = True

            score = (a, -u, d["index"], s["index"])
            if best is None or score > best:
                best = score

    if not days or not slots:
        return {
            "has_data": False,
            "date": None,
            "time_range": None,
            "message": "No time range defined for this event.",
        }

    if not any_data:
        # No availability submitted at all: earliest slot
        first_day = days[0]
        first_slot = slots[0]
        label_date = first_day["date"].strftime("%A, %B %-d")
        time_range = first_slot["label"]
        return {
            "has_data": False,
            "date": label_date,
            "time_range": time_range,
            "message": "No availability submitted yet.",
        }

    # best is not None here
    best_avail, best_neg_unavail, best_day_idx, best_slot_idx = best
    best_unavail = -best_neg_unavail

    day = day_lookup[best_day_idx]
    slot = slot_lookup[best_slot_idx]
    label_date = day["date"].strftime("%A, %B %-d")
    time_range = slot["label"]

    return {
        "has_data": True,
        "date": label_date,
        "time_range": time_range,
        "message": None,
        "available_count": best_avail,
        "unavailable_count": best_unavail,
    }
