import json
import os
from datetime import datetime, timedelta

if __package__:
    from .config import MEMORY_FILE, DAILY_STATE_FILE
    from .schedule_manager import LOCAL_TIMEZONE_OFFSET, get_todays_remaining_schedule
    from .exam_manager import get_exam_countdown_items
else:
    from config import MEMORY_FILE, DAILY_STATE_FILE
    from schedule_manager import LOCAL_TIMEZONE_OFFSET, get_todays_remaining_schedule
    from exam_manager import get_exam_countdown_items

MAX_FRAGMENTS = 80


def _now_local():
    return datetime.utcnow() + LOCAL_TIMEZONE_OFFSET


def _read_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def add_memory(kind, content, mood="calm", importance=1):
    """Append a lightweight local memory fragment. No cloud storage involved."""
    fragments = _read_json(MEMORY_FILE, [])
    fragments.append(
        {
            "time": _now_local().strftime("%Y-%m-%d %H:%M:%S"),
            "type": kind,
            "content": content,
            "mood": mood,
            "importance": importance,
        }
    )
    fragments = fragments[-MAX_FRAGMENTS:]
    _write_json(MEMORY_FILE, fragments)


def get_recent_memories(limit=8):
    fragments = _read_json(MEMORY_FILE, [])
    return fragments[-limit:]


def format_recent_memories(limit=6):
    memories = get_recent_memories(limit)
    if not memories:
        return "No memory fragments have been archived yet."
    lines = []
    for item in memories:
        lines.append(
            f"- [{item.get('time', 'unknown')}] {item.get('type', 'event')}: "
            f"{item.get('content', '')}"
        )
    return "\n".join(lines)


def get_daily_state():
    return _read_json(DAILY_STATE_FILE, {})


def save_daily_state(state):
    _write_json(DAILY_STATE_FILE, state)


def should_run_opening():
    today = _now_local().strftime("%Y-%m-%d")
    return get_daily_state().get("last_opening_date") != today


def mark_opening_done():
    state = get_daily_state()
    state["last_opening_date"] = _now_local().strftime("%Y-%m-%d")
    save_daily_state(state)


def should_run_closing(start_hour=22):
    now = _now_local()
    if now.hour < start_hour:
        return False
    return get_daily_state().get("last_closing_date") != now.strftime("%Y-%m-%d")


def mark_closing_done():
    state = get_daily_state()
    state["last_closing_date"] = _now_local().strftime("%Y-%m-%d")
    save_daily_state(state)


def has_sleep_reminder_run(slot):
    today = _now_local().strftime("%Y-%m-%d")
    reminders = get_daily_state().get("sleep_reminder_dates", {})
    return reminders.get(slot) == today


def mark_sleep_reminder_done(slot):
    state = get_daily_state()
    reminders = state.setdefault("sleep_reminder_dates", {})
    reminders[slot] = _now_local().strftime("%Y-%m-%d")
    save_daily_state(state)


def build_opening_context():
    now = _now_local()
    agenda = get_todays_remaining_schedule()
    exams = get_exam_countdown_items()
    agenda_text = ", ".join([f"{x['name']} at {x['time_str']}" for x in agenda[:5]]) or "no remaining classes recorded"
    exam_text = ", ".join([f"{x['name']} in D-{x['days_left']}" for x in exams[:3]]) or "no exams archived"
    memories = format_recent_memories(3)
    return (
        "Daily opening ritual. Speak as Vertin in one or two short lines. "
        f"Local date and time: {now.strftime('%Y-%m-%d %H:%M')}. "
        f"Today's agenda: {agenda_text}. Exam countdowns: {exam_text}. "
        f"Recent memory fragments:\n{memories}\n"
        "Do not list everything mechanically; turn it into a calm morning archive greeting."
    )


def build_closing_context():
    now = _now_local()
    today = now.strftime("%Y-%m-%d")
    fragments = [x for x in get_recent_memories(30) if x.get("time", "").startswith(today)]
    if fragments:
        fragment_text = "\n".join([f"- {x.get('type')}: {x.get('content')}" for x in fragments[-10:]])
    else:
        fragment_text = "No notable fragments were archived today."
    return (
        "Daily closing archive. Speak as Vertin in two or three short lines. "
        f"Local date: {today}. Today's memory fragments:\n{fragment_text}\n"
        "Summarise the day gently and encourage rest. Avoid bullet points in the reply."
    )


def build_archive_panel_text():
    memories = get_recent_memories(6)
    if not memories:
        return "No memory fragments yet."
    return "\n".join(
        [f"- {m.get('time', '')[-8:-3]} {m.get('content', '')}" for m in memories]
    )
