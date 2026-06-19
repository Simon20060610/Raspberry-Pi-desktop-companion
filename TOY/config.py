import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)


def _load_env_file(path=os.path.join(PROJECT_ROOT, ".env")):
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def required_env(name):
    value = os.getenv(name)
    if value:
        return value
    raise RuntimeError(
        f"Missing required environment variable {name}. "
        "Copy .env.example to .env and fill in your own local value."
    )


_load_env_file()


def project_path(filename):
    if os.path.isabs(filename):
        return filename
    return os.path.join(BASE_DIR, filename)


DATA_DIR = project_path(os.getenv("DATA_DIR", "data"))


DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

MINIMAX_GROUP_ID = os.getenv("MINIMAX_GROUP_ID")
MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY")
MINIMAX_TTS_MODEL = os.getenv("MINIMAX_TTS_MODEL", "speech-01-turbo")
MINIMAX_VOICE_ID = os.getenv("MINIMAX_VOICE_ID", "Vertin_clone")

WEB_PORT = int(os.getenv("WEB_PORT", "5000"))
WEATHER_LOCATION = os.getenv("WEATHER_LOCATION", "Chengdu")
COMPANION_NAME = os.getenv("COMPANION_NAME", "companion")

SCHEDULE_FILE = project_path(os.getenv("SCHEDULE_FILE", "schedule.ics"))
REPLY_AUDIO_FILE = project_path(os.getenv("REPLY_AUDIO_FILE", "reply.mp3"))
BACKGROUND_MEDIA_FILE = project_path(os.getenv("BACKGROUND_MEDIA_FILE", "main_ui.gif"))
FACE_CASCADE_FILE = project_path(
    os.getenv("FACE_CASCADE_FILE", "haarcascade_frontalface_default.xml")
)
PROFILE_FACE_CASCADE_FILE = project_path(
    os.getenv("PROFILE_FACE_CASCADE_FILE", "haarcascade_profileface.xml")
)
YUNET_MODEL_FILE = project_path(
    os.getenv("YUNET_MODEL_FILE", "face_detection_yunet_2023mar.onnx")
)
MEMORY_FILE = project_path(
    os.getenv("MEMORY_FILE", os.path.join("data", "memory_fragments.json"))
)
DAILY_STATE_FILE = project_path(
    os.getenv("DAILY_STATE_FILE", os.path.join("data", "daily_state.json"))
)
EXAM_FILE = project_path(os.getenv("EXAM_FILE", os.path.join("data", "exams.json")))

WINDOW_WIDTH = int(os.getenv("WINDOW_WIDTH", "320"))
WINDOW_HEIGHT = int(os.getenv("WINDOW_HEIGHT", "480"))
START_FULLSCREEN = os.getenv("START_FULLSCREEN", "1") != "0"
DRAWER_REFRESH_SECONDS = float(os.getenv("DRAWER_REFRESH_SECONDS", "10.0"))

CAMERA_SIZE = (640, 480)
CAMERA_FORMAT = os.getenv("CAMERA_FORMAT", "RGB888")
CAMERA_COLOR_ORDER = os.getenv("CAMERA_COLOR_ORDER", "BGR").upper()
CAMERA_AWB_MODE = os.getenv("CAMERA_AWB_MODE", "auto")
CAMERA_COLOUR_GAINS = os.getenv("CAMERA_COLOUR_GAINS", "")
CAMERA_GRAY_WORLD_STRENGTH = float(
    os.getenv("CAMERA_GRAY_WORLD_STRENGTH", "0.65")
)
AWAY_THRESHOLD_SECONDS = float(os.getenv("AWAY_THRESHOLD_SECONDS", "12.0"))
RETURN_TRIGGER_MIN_AWAY_SECONDS = float(os.getenv("RETURN_TRIGGER_MIN_AWAY_SECONDS", "20.0"))
FACE_DETECT_SCALE_FACTOR = float(os.getenv("FACE_DETECT_SCALE_FACTOR", "1.08"))
FACE_DETECT_MIN_NEIGHBORS = int(os.getenv("FACE_DETECT_MIN_NEIGHBORS", "7"))
FACE_DETECT_MIN_SIZE = int(os.getenv("FACE_DETECT_MIN_SIZE", "48"))
FACE_DETECT_MAX_SIZE_RATIO = float(os.getenv("FACE_DETECT_MAX_SIZE_RATIO", "0.75"))
FACE_DETECT_MIN_ASPECT = float(os.getenv("FACE_DETECT_MIN_ASPECT", "0.75"))
FACE_DETECT_MAX_ASPECT = float(os.getenv("FACE_DETECT_MAX_ASPECT", "1.35"))
FACE_DETECT_BACKEND = os.getenv("FACE_DETECT_BACKEND", "mediapipe").lower()
FACE_DETECT_CONFIDENCE = float(os.getenv("FACE_DETECT_CONFIDENCE", "0.65"))
FACE_DETECT_NMS_THRESHOLD = float(os.getenv("FACE_DETECT_NMS_THRESHOLD", "0.3"))
FACE_DETECT_TOP_K = int(os.getenv("FACE_DETECT_TOP_K", "5000"))
FACE_REQUIRE_EYES = os.getenv("FACE_REQUIRE_EYES", "1") != "0"
FACE_MIN_EYES = int(os.getenv("FACE_MIN_EYES", "1"))
FACE_IGNORE_ZONES = os.getenv("FACE_IGNORE_ZONES", "")
FACE_DETECT_PROFILE_ENABLED = os.getenv("FACE_DETECT_PROFILE_ENABLED", "1") != "0"
PRESENCE_SCORE_MAX = float(os.getenv("PRESENCE_SCORE_MAX", "10.0"))
PRESENCE_SEEN_GAIN = float(os.getenv("PRESENCE_SEEN_GAIN", "2.5"))
PRESENCE_MISSED_DECAY = float(os.getenv("PRESENCE_MISSED_DECAY", "0.45"))
PRESENCE_LEAVE_SCORE = float(os.getenv("PRESENCE_LEAVE_SCORE", "0.5"))
SIT_LIMIT_SECONDS = float(os.getenv("SIT_LIMIT_SECONDS", "3600"))
REMINDER_COOLDOWN_SECONDS = float(os.getenv("REMINDER_COOLDOWN_SECONDS", "1800"))
SLEEP_REMINDER_FIRST_HOUR = int(os.getenv("SLEEP_REMINDER_FIRST_HOUR", "22"))
SLEEP_REMINDER_FIRST_MINUTE = int(os.getenv("SLEEP_REMINDER_FIRST_MINUTE", "0"))
SLEEP_REMINDER_SECOND_HOUR = int(os.getenv("SLEEP_REMINDER_SECOND_HOUR", "22"))
SLEEP_REMINDER_SECOND_MINUTE = int(os.getenv("SLEEP_REMINDER_SECOND_MINUTE", "30"))

DAILY_CHECK_SECONDS = float(os.getenv("DAILY_CHECK_SECONDS", "60"))
DAILY_CLOSING_HOUR = int(os.getenv("DAILY_CLOSING_HOUR", "23"))

CLASS_REMINDER_ADVANCE_MINUTES = int(os.getenv("CLASS_REMINDER_ADVANCE_MINUTES", "30"))
CLASS_REMINDER_CHECK_SECONDS = float(os.getenv("CLASS_REMINDER_CHECK_SECONDS", "60"))
