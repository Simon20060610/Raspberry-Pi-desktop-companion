import random
import threading

from PyQt5.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QSize, QTimer, Qt
from PyQt5.QtGui import QFont, QMovie, QPixmap, QTextCursor
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

if __package__:
    from .app_signals import signals
    from .config import (
        BACKGROUND_MEDIA_FILE,
        COMPANION_NAME,
        DRAWER_REFRESH_SECONDS,
        START_FULLSCREEN,
        WINDOW_HEIGHT,
        WINDOW_WIDTH,
    )
    from .exam_manager import get_exam_countdown_text
    from .memory_service import add_memory, build_archive_panel_text
    from .schedule_manager import get_todays_remaining_schedule
    from .system_info import get_system_status_text
else:
    from app_signals import signals
    from config import (
        BACKGROUND_MEDIA_FILE,
        COMPANION_NAME,
        DRAWER_REFRESH_SECONDS,
        START_FULLSCREEN,
        WINDOW_HEIGHT,
        WINDOW_WIDTH,
    )
    from exam_manager import get_exam_countdown_text
    from memory_service import add_memory, build_archive_panel_text
    from schedule_manager import get_todays_remaining_schedule
    from system_info import get_system_status_text


class DeskPetFace(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        signals.update_text_signal.connect(self.start_typewriter)
        signals.toggle_drawer_signal.connect(self.toggle_drawer)
        signals.update_drawer_content_signal.connect(self.update_agenda_display)
        signals.update_sys_panel_signal.connect(self.update_sys_display)
        signals.show_course_popup_signal.connect(self.show_course_popup)

    def initUI(self):
        if START_FULLSCREEN:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            self.setCursor(Qt.BlankCursor)
        else:
            self.setWindowTitle("TOY Vision Debug")
            self.setWindowFlags(Qt.Window)
            self.unsetCursor()
        self.setGeometry(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(240, 320)

        self.bg_label = QLabel(self)
        self.bg_label.setScaledContents(True)
        self.movie = None
        if BACKGROUND_MEDIA_FILE.endswith(".gif"):
            self.movie = QMovie(BACKGROUND_MEDIA_FILE)
            self.bg_label.setMovie(self.movie)
            self.movie.start()
        else:
            self.bg_label.setPixmap(QPixmap(BACKGROUND_MEDIA_FILE))

        self.cam_label = QLabel(self)
        self.cam_label.setScaledContents(True)
        self.cam_label.setStyleSheet(
            "border: 1px solid rgba(199, 178, 138, 150); border-radius: 4px;"
        )
        self.cam_label.setText("Camera")
        self.cam_label.setAlignment(Qt.AlignCenter)

        self.course_popup = QFrame(self)
        self.course_popup.setStyleSheet(
            """
            QFrame {
                background-color: rgba(26, 26, 26, 235);
                border: 2px solid #C7B28A;
                border-radius: 10px;
            }
            QLabel { color: #E0D8C3; border: none; }
            """
        )
        self.course_popup_layout = QVBoxLayout(self.course_popup)
        self.course_popup_layout.setContentsMargins(12, 10, 12, 10)
        self.course_popup_layout.setSpacing(4)
        self.course_popup_title = QLabel("[ NEXT CLASS ]")
        self.course_popup_title.setStyleSheet("color: #C7B28A; border: none; font-weight: bold;")
        self.course_popup_name = QLabel("")
        self.course_popup_name.setWordWrap(True)
        self.course_popup_name.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.course_popup_meta = QLabel("")
        self.course_popup_meta.setWordWrap(True)
        self.course_popup_meta.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.course_popup_layout.addWidget(self.course_popup_title)
        self.course_popup_layout.addWidget(self.course_popup_name)
        self.course_popup_layout.addWidget(self.course_popup_meta)
        self.course_popup.hide()

        self.dialog_panel = QTextEdit(self)
        self.dialog_panel.setStyleSheet(
            """
            QTextEdit {
                background-color: rgba(20, 20, 20, 210);
                color: #E0D8C3;
                border: 2px solid #C7B28A;
                border-radius: 8px;
                padding: 10px;
            }
            """
        )
        self.dialog_panel.setFont(QFont("Georgia", 15))
        self.dialog_panel.setReadOnly(True)
        self.dialog_panel.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.dialog_panel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.dialog_panel.hide()

        self.typewriter_timer = QTimer(self)
        self.typewriter_timer.timeout.connect(self._type_next_char)
        self.full_text = ""
        self.current_char_index = 0

        self.exit_timer = QTimer(self)
        self.exit_timer.setSingleShot(True)
        self.exit_timer.timeout.connect(self._exit_app)

        self.drawer = QFrame(self)
        self.drawer.setStyleSheet(
            "background-color: rgba(26, 26, 26, 230);"
            "border-left: 2px solid #C7B28A;"
        )
        self.drawer_is_open = False

        self.drawer_anim = QPropertyAnimation(self.drawer, b"pos")
        self.drawer_anim.setDuration(500)
        self.drawer_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.drawer_layout = QVBoxLayout(self.drawer)
        self.drawer_layout.setContentsMargins(0, 0, 0, 0)

        self.drawer_scroll = QScrollArea(self.drawer)
        self.drawer_scroll.setWidgetResizable(True)
        self.drawer_scroll.setFrameShape(QFrame.NoFrame)
        self.drawer_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.drawer_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.drawer_scroll.setStyleSheet(
            """
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(0, 0, 0, 40);
                width: 6px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(199, 178, 138, 150);
                border-radius: 3px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }
            """
        )
        self.drawer_content = QWidget()
        self.drawer_content.setStyleSheet("background: transparent;")
        self.drawer_content_layout = QVBoxLayout(self.drawer_content)
        self.drawer_content_layout.setAlignment(Qt.AlignTop)
        self.drawer_scroll.setWidget(self.drawer_content)
        self.drawer_layout.addWidget(self.drawer_scroll)

        self.sys_info_label = QLabel("Loading System...")
        self.sys_info_label.setStyleSheet("color: #C7B28A; border: none;")
        self.sys_info_label.setWordWrap(True)
        self.drawer_content_layout.addWidget(self.sys_info_label)

        self.agenda_title = QLabel("\n[ AGENDA ]")
        self.agenda_title.setStyleSheet("color: #A39678; border: none; font-weight: bold;")
        self.drawer_content_layout.addWidget(self.agenda_title)

        self.agenda_content = QLabel("No tasks scheduled.")
        self.agenda_content.setStyleSheet("color: #E0D8C3; border: none;")
        self.agenda_content.setWordWrap(True)
        self.drawer_content_layout.addWidget(self.agenda_content)

        self.exam_title = QLabel("\n[ EXAM COUNTDOWN ]")
        self.exam_title.setStyleSheet("color: #A39678; border: none; font-weight: bold;")
        self.drawer_content_layout.addWidget(self.exam_title)

        self.exam_content = QLabel("No exams archived.")
        self.exam_content.setStyleSheet("color: #E0D8C3; border: none;")
        self.exam_content.setWordWrap(True)
        self.drawer_content_layout.addWidget(self.exam_content)

        self.archive_title = QLabel("\n[ MEMORY FRAGMENTS ]")
        self.archive_title.setStyleSheet("color: #A39678; border: none; font-weight: bold;")
        self.drawer_content_layout.addWidget(self.archive_title)

        self.archive_content = QTextEdit("No memory fragments yet.")
        self.archive_content.setReadOnly(True)
        self.archive_content.setFrameShape(QFrame.NoFrame)
        self.archive_content.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.archive_content.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.archive_content.setStyleSheet(
            """
            QTextEdit {
                background: transparent;
                color: #E0D8C3;
                border: none;
                padding: 0;
            }
            QScrollBar:vertical {
                background: rgba(0, 0, 0, 35);
                width: 5px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(199, 178, 138, 130);
                border-radius: 2px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }
            """
        )
        self.drawer_content_layout.addWidget(self.archive_content)

        for label in (
            self.sys_info_label,
            self.agenda_title,
            self.agenda_content,
            self.exam_title,
            self.exam_content,
            self.archive_title,
        ):
            label.setMinimumWidth(0)
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            label.setTextFormat(Qt.PlainText)

        self.archive_content.setMinimumWidth(0)
        self.archive_content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self._apply_layout()

        self.drawer_refresh_timer = QTimer(self)
        self.drawer_refresh_timer.timeout.connect(self._refresh_drawer_content)
        self.update_sys_info()

    def _layout_values(self):
        width = max(self.width(), 240)
        height = max(self.height(), 320)
        compact = width <= 360
        margin = 8 if compact else 15
        dialog_height = 118 if compact else 120
        drawer_width = min(280, max(220, width - 40))
        camera_width = min(120, max(86, int(width * 0.30)))
        camera_height = int(camera_width * 0.75)
        popup_width = min(width - margin * 2, 360)
        popup_height = 104 if compact else 112

        return {
            "width": width,
            "height": height,
            "compact": compact,
            "margin": margin,
            "dialog_height": dialog_height,
            "drawer_width": drawer_width,
            "camera_width": camera_width,
            "camera_height": camera_height,
            "popup_width": popup_width,
            "popup_height": popup_height,
        }

    def _apply_layout(self):
        values = self._layout_values()
        width = values["width"]
        height = values["height"]
        margin = values["margin"]
        drawer_width = values["drawer_width"]

        self.bg_label.setGeometry(0, 0, width, height)
        if self.movie is not None:
            self.movie.setScaledSize(QSize(width, height))

        self.cam_label.setGeometry(margin, margin, values["camera_width"], values["camera_height"])
        self.cam_label.raise_()

        self._place_course_popup(values)

        self.dialog_panel.setGeometry(
            margin,
            height - values["dialog_height"] - margin,
            width - margin * 2,
            values["dialog_height"],
        )

        self.drawer.setGeometry(width - drawer_width if self.drawer_is_open else width, 0, drawer_width, height)
        drawer_margin = 12 if values["compact"] else 20
        self.drawer_content_layout.setContentsMargins(drawer_margin, 16, drawer_margin, 16)
        self.drawer_content_layout.setSpacing(8 if values["compact"] else 10)

        content_width = max(120, drawer_width - drawer_margin * 2 - 8)
        self.drawer_content.setFixedWidth(drawer_width - 6)
        for label in (
            self.sys_info_label,
            self.agenda_title,
            self.agenda_content,
            self.exam_title,
            self.exam_content,
            self.archive_title,
        ):
            label.setFixedWidth(content_width)

        used_height = 16 * 2 + (8 if values["compact"] else 10) * 6
        memory_height = max(92, height - used_height - 305)
        self.archive_content.setFixedWidth(content_width)
        self.archive_content.setFixedHeight(memory_height)

        dialog_font_size = 11 if values["compact"] else 15
        side_font_size = 9 if values["compact"] else 11
        popup_font_size = 10 if values["compact"] else 12
        self.dialog_panel.setFont(QFont("Georgia", dialog_font_size))
        for label in (
            self.sys_info_label,
            self.agenda_content,
            self.exam_content,
        ):
            label.setFont(QFont("Georgia", side_font_size))
        self.archive_content.setFont(QFont("Georgia", side_font_size))
        for label in (self.agenda_title, self.exam_title, self.archive_title):
            label.setFont(QFont("Georgia", side_font_size + 1))
        self.course_popup_title.setFont(QFont("Georgia", popup_font_size + 1))
        self.course_popup_name.setFont(QFont("Georgia", popup_font_size + 2))
        self.course_popup_meta.setFont(QFont("Georgia", popup_font_size))
        self._place_course_popup(values)

    def _place_course_popup(self, values=None):
        if values is None:
            values = self._layout_values()

        width = values["width"]
        height = values["height"]
        margin = values["margin"]
        popup_width = values["popup_width"]

        self.course_popup.setFixedWidth(popup_width)
        self.course_popup_layout.activate()
        content_height = self.course_popup.sizeHint().height()
        available_height = max(values["popup_height"], height - margin * 2 - 8)
        popup_height = min(max(values["popup_height"], content_height), available_height)
        self.course_popup.setGeometry(
            int((width - popup_width) / 2),
            margin + 8,
            popup_width,
            popup_height,
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "drawer"):
            self._apply_layout()

    def _exit_app(self):
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _refresh_drawer_content(self):
        self.update_sys_info()

        try:
            agenda_list = get_todays_remaining_schedule()
            agenda_text = "\n".join(
                [f"- {item['time_str']}  {item['name']}" for item in agenda_list]
            )
            self.update_agenda_display(agenda_text or "No remaining tasks.")
        except Exception as e:
            print(f"[UI warning] Failed to read schedule: {e}")

        try:
            self.exam_content.setText(get_exam_countdown_text())
        except Exception as e:
            print(f"[UI warning] Failed to read exams: {e}")
            self.exam_content.setText("Exam archive unavailable.")

        try:
            self.archive_content.setPlainText(build_archive_panel_text())
        except Exception as e:
            print(f"[UI warning] Failed to read memory fragments: {e}")
            self.archive_content.setPlainText("Memory archive unavailable.")

    def toggle_drawer(self, force_state=None):
        target_state = not self.drawer_is_open if force_state is None else force_state
        if target_state == self.drawer_is_open:
            return

        self.drawer_is_open = target_state
        self.drawer_anim.setStartValue(self.drawer.pos())
        if self.drawer_is_open:
            self._refresh_drawer_content()
            self.drawer_refresh_timer.start(
                max(1000, int(DRAWER_REFRESH_SECONDS * 1000))
            )
            values = self._layout_values()
            self.drawer_anim.setEndValue(QPoint(values["width"] - values["drawer_width"], 0))
        else:
            self.drawer_refresh_timer.stop()
            self.drawer_anim.setEndValue(QPoint(self._layout_values()["width"], 0))
        self.drawer_anim.start()

    def update_agenda_display(self, text):
        self.agenda_content.setText(text)
        self.agenda_content.updateGeometry()

    def update_sys_display(self, text):
        self.sys_info_label.setText(text)
        self.sys_info_label.updateGeometry()

    def update_sys_info(self):
        def fetch_status():
            signals.update_sys_panel_signal.emit(get_system_status_text())

        threading.Thread(target=fetch_status, daemon=True).start()

    def show_course_popup(self, name, time_str, location, minutes_left):
        self.course_popup_name.setText(name)
        location_part = f"\nRoom: {location}" if location else ""
        self.course_popup_meta.setText(
            f"Starts at {time_str} · in {minutes_left} min{location_part}"
        )
        self.course_popup.show()
        self.course_popup.raise_()
        QTimer.singleShot(12000, self.course_popup.hide)

    def mousePressEvent(self, event):
        if event.pos().x() < 56 and event.pos().y() < 56:
            self.exit_timer.start(2000)
            return

        touch_edge_width = 64 if self.width() <= 360 else 200
        if event.pos().x() > self.width() - touch_edge_width:
            self.toggle_drawer()
        else:
            quotes = [
                "The rain... it's flowing backwards.",
                f"Time waits for no one, {COMPANION_NAME}.",
                "A cup of tea would be nice right now.",
                "The Storm is coming.",
            ]
            quote = random.choice(quotes)
            add_memory(
                "touch",
                f"{COMPANION_NAME} tapped the screen and received a local idle line.",
                mood="curious",
            )
            self.start_typewriter(quote)

    def mouseReleaseEvent(self, event):
        if self.exit_timer.isActive():
            self.exit_timer.stop()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Escape, Qt.Key_Q):
            self._exit_app()
            return
        super().keyPressEvent(event)

    def start_typewriter(self, text):
        self.full_text = f"Vertin:\n{text}"
        self.current_char_index = 0
        self.dialog_panel.clear()
        self.dialog_panel.show()
        self.typewriter_timer.start(40)

    def _type_next_char(self):
        if self.current_char_index < len(self.full_text):
            char = self.full_text[self.current_char_index]
            self.dialog_panel.insertPlainText(char)
            cursor = self.dialog_panel.textCursor()
            cursor.movePosition(QTextCursor.End)
            self.dialog_panel.setTextCursor(cursor)
            self.current_char_index += 1
        else:
            self.typewriter_timer.stop()
            QTimer.singleShot(8000, self.dialog_panel.hide)

    def update_camera_feed(self, q_img):
        self.cam_label.setPixmap(QPixmap.fromImage(q_img))
