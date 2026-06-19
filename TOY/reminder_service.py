import time

from PyQt5.QtCore import QThread

if __package__:
    from .app_signals import signals
    from .config import (
        CLASS_REMINDER_ADVANCE_MINUTES,
        CLASS_REMINDER_CHECK_SECONDS,
        COMPANION_NAME,
    )
    from .interaction_service import trigger_interaction
    from .memory_service import add_memory
    from .schedule_manager import get_upcoming_course
else:
    from app_signals import signals
    from config import (
        CLASS_REMINDER_ADVANCE_MINUTES,
        CLASS_REMINDER_CHECK_SECONDS,
        COMPANION_NAME,
    )
    from interaction_service import trigger_interaction
    from memory_service import add_memory
    from schedule_manager import get_upcoming_course


class CourseReminderThread(QThread):
    """Poll local .ics schedule and trigger one reminder per course start time."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._reminded_keys = set()
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        while self._running:
            try:
                course = get_upcoming_course(advance_minutes=CLASS_REMINDER_ADVANCE_MINUTES)
                if course:
                    key = f"{course.get('name')}|{course.get('time_str')}|{course.get('date_str')}"
                    if key not in self._reminded_keys:
                        self._reminded_keys.add(key)
                        name = course.get("name", "Unknown class")
                        minutes = int(course.get("minutes_left", 0))
                        time_str = course.get("time_str", "")
                        location = course.get("location", "")
                        signals.show_course_popup_signal.emit(name, time_str, location, minutes)
                        add_memory(
                            "class_reminder",
                            f"A class reminder was issued for {name}, starting in {minutes} minutes.",
                            mood="attentive",
                            importance=2,
                        )
                        context = (
                            f"Class reminder: {name} begins in {minutes} minutes"
                            f" at {time_str}. Location: {location or 'not recorded'}. "
                            f"Speak as Vertin. Calmly but firmly ask {COMPANION_NAME} to prepare and leave on time. "
                            "Keep it under two short sentences."
                        )
                        trigger_interaction(context, show_drawer=True)
            except Exception as e:
                print(f"[CourseReminder] {e}")
            time.sleep(CLASS_REMINDER_CHECK_SECONDS)
