import os
import signal
import sys
import threading


def _prefer_pyqt_platform_plugins():
    candidate_plugin_dirs = [
        os.path.join(sys.prefix, "plugins"),
        os.path.join(sys.prefix, "lib", "qt5", "plugins"),
    ]

    conda_prefix = os.environ.get("CONDA_PREFIX")
    if conda_prefix:
        candidate_plugin_dirs.extend(
            [
                os.path.join(conda_prefix, "plugins"),
                os.path.join(conda_prefix, "lib", "qt5", "plugins"),
            ]
        )

    for base_path in sys.path:
        candidate_plugin_dirs.extend(
            [
                os.path.join(base_path, "PyQt5", "Qt5", "plugins"),
                os.path.join(base_path, "PyQt5", "Qt", "plugins"),
            ]
        )

    try:
        from PyQt5.QtCore import QLibraryInfo

        candidate_plugin_dirs.append(QLibraryInfo.location(QLibraryInfo.PluginsPath))
    except Exception:
        pass

    for plugin_dir in candidate_plugin_dirs:
        platform_dir = os.path.join(plugin_dir, "platforms")
        if os.path.exists(os.path.join(platform_dir, "libqxcb.so")):
            os.environ["QT_PLUGIN_PATH"] = plugin_dir
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platform_dir
            return


def _warn_if_no_display():
    if os.environ.get("QT_QPA_PLATFORM"):
        return
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return
    print(
        "[Display] No DISPLAY/WAYLAND_DISPLAY is set. "
        "PyQt needs a local desktop session, X11 forwarding, or a direct Qt "
        "platform such as eglfs."
    )


_prefer_pyqt_platform_plugins()
_warn_if_no_display()

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

if __package__:
    from .config import START_FULLSCREEN
    from .daily_service import DailyRitualThread
    from .desk_pet_ui import DeskPetFace
    from .reminder_service import CourseReminderThread
    from .vision_thread import VisionThread
    from .web_server import start_lan_server
else:
    from config import START_FULLSCREEN
    from daily_service import DailyRitualThread
    from desk_pet_ui import DeskPetFace
    from reminder_service import CourseReminderThread
    from vision_thread import VisionThread
    from web_server import start_lan_server


def start_web_server_in_background():
    try:
        threading.Thread(target=start_lan_server, daemon=True).start()
    except Exception as e:
        print(f"Web server failed to start: {e}")


def main():
    start_web_server_in_background()

    app = QApplication(sys.argv)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    sigint_timer = QTimer()
    sigint_timer.start(200)
    sigint_timer.timeout.connect(lambda: None)

    face_window = DeskPetFace()
    if START_FULLSCREEN:
        face_window.showFullScreen()
    else:
        face_window.show()

    vision_thread = VisionThread()
    vision_thread.update_frame_signal.connect(face_window.update_camera_feed)
    vision_thread.start()

    course_reminder_thread = CourseReminderThread()
    course_reminder_thread.start()

    daily_ritual_thread = DailyRitualThread()
    daily_ritual_thread.start()

    exit_code = app.exec_()
    for thread in (vision_thread, course_reminder_thread, daily_ritual_thread):
        try:
            if hasattr(thread, "stop"):
                thread.stop()
            else:
                thread.requestInterruption()
            thread.wait(800)
        except Exception:
            pass
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
