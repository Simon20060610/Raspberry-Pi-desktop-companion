import time

from PyQt5.QtCore import QThread

if __package__:
    from .config import DAILY_CHECK_SECONDS, DAILY_CLOSING_HOUR
    from .interaction_service import trigger_interaction
    from .memory_service import (
        add_memory,
        build_closing_context,
        build_opening_context,
        mark_closing_done,
        mark_opening_done,
        should_run_closing,
        should_run_opening,
    )
else:
    from config import DAILY_CHECK_SECONDS, DAILY_CLOSING_HOUR
    from interaction_service import trigger_interaction
    from memory_service import (
        add_memory,
        build_closing_context,
        build_opening_context,
        mark_closing_done,
        mark_opening_done,
        should_run_closing,
        should_run_opening,
    )


class DailyRitualThread(QThread):
    """Daily opening line after boot, and a nightly closing archive."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        # Give PyQt and audio stack a moment to settle.
        time.sleep(3)
        while self._running:
            try:
                if should_run_opening():
                    mark_opening_done()
                    add_memory("daily_opening", "The daily opening greeting was delivered.", mood="ritual")
                    trigger_interaction(build_opening_context(), show_drawer=True)

                if should_run_closing(start_hour=DAILY_CLOSING_HOUR):
                    mark_closing_done()
                    add_memory("daily_closing", "The daily closing archive was delivered.", mood="restful")
                    trigger_interaction(build_closing_context(), show_drawer=True)
            except Exception as e:
                print(f"[DailyRitual] {e}")
            time.sleep(DAILY_CHECK_SECONDS)
