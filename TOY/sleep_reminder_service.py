from datetime import time as day_time

if __package__:
    from .config import (
        COMPANION_NAME,
        SLEEP_REMINDER_FIRST_HOUR,
        SLEEP_REMINDER_FIRST_MINUTE,
        SLEEP_REMINDER_SECOND_HOUR,
        SLEEP_REMINDER_SECOND_MINUTE,
    )
    from .interaction_service import trigger_interaction
    from .memory_service import (
        add_memory,
        has_sleep_reminder_run,
        mark_sleep_reminder_done,
        _now_local,
    )
else:
    from config import (
        COMPANION_NAME,
        SLEEP_REMINDER_FIRST_HOUR,
        SLEEP_REMINDER_FIRST_MINUTE,
        SLEEP_REMINDER_SECOND_HOUR,
        SLEEP_REMINDER_SECOND_MINUTE,
    )
    from interaction_service import trigger_interaction
    from memory_service import (
        add_memory,
        has_sleep_reminder_run,
        mark_sleep_reminder_done,
        _now_local,
    )


SLEEP_REMINDER_SLOTS = (
    (
        "after_2200",
        day_time(SLEEP_REMINDER_FIRST_HOUR, SLEEP_REMINDER_FIRST_MINUTE),
        f"It is after 22:00 and {COMPANION_NAME} is still present. "
        "Speak as Vertin in a soft, caring British tone. Remind him it is time to rest. "
        "Keep it under two short sentences.",
        "A sleep reminder was issued after 22:00.",
    ),
    (
        "after_2230",
        day_time(SLEEP_REMINDER_SECOND_HOUR, SLEEP_REMINDER_SECOND_MINUTE),
        f"It is after 22:30 and {COMPANION_NAME} has appeared again, or is still present. "
        "Speak as Vertin with firmer but gentle concern. Remind him again to rest now. "
        "Keep it under two short sentences.",
        "A second sleep reminder was issued after 22:30.",
    ),
)

_cached_date = None
_completed_slots = set()


def _remember_completed_slot(today, slot):
    global _cached_date, _completed_slots
    if _cached_date != today:
        _cached_date = today
        _completed_slots = set()
    _completed_slots.add(slot)


def trigger_due_sleep_reminder(show_drawer=True):
    """Trigger the next due sleep reminder once per slot per local day."""
    now = _now_local()
    today = now.strftime("%Y-%m-%d")
    current_time = now.time()
    for slot, start_time, context, memory_text in SLEEP_REMINDER_SLOTS:
        if _cached_date == today and slot in _completed_slots:
            continue
        if current_time >= start_time and not has_sleep_reminder_run(slot):
            mark_sleep_reminder_done(slot)
            _remember_completed_slot(today, slot)
            add_memory("sleep_reminder", memory_text, mood="restful", importance=2)
            trigger_interaction(context, show_drawer=show_drawer)
            print(f"[SleepReminder] Triggered {slot} at {now.strftime('%H:%M')}")
            return True
        if current_time >= start_time:
            _remember_completed_slot(today, slot)
    return False
