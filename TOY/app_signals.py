from PyQt5.QtCore import QObject, pyqtSignal


class AppSignals(QObject):
    update_text_signal = pyqtSignal(str)
    toggle_drawer_signal = pyqtSignal(bool)
    update_drawer_content_signal = pyqtSignal(str)
    update_sys_panel_signal = pyqtSignal(str)
    show_course_popup_signal = pyqtSignal(str, str, str, int)


signals = AppSignals()
