import os
import subprocess
import sys
import time

import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

if __package__:
    from .config import (
        AWAY_THRESHOLD_SECONDS,
        CAMERA_AWB_MODE,
        CAMERA_COLOR_ORDER,
        CAMERA_COLOUR_GAINS,
        CAMERA_FORMAT,
        CAMERA_GRAY_WORLD_STRENGTH,
        CAMERA_SIZE,
        FACE_CASCADE_FILE,
        FACE_DETECT_BACKEND,
        FACE_DETECT_CONFIDENCE,
        FACE_DETECT_MAX_ASPECT,
        FACE_DETECT_MAX_SIZE_RATIO,
        FACE_DETECT_MIN_NEIGHBORS,
        FACE_DETECT_NMS_THRESHOLD,
        FACE_DETECT_PROFILE_ENABLED,
        FACE_DETECT_MIN_SIZE,
        FACE_DETECT_MIN_ASPECT,
        FACE_DETECT_SCALE_FACTOR,
        FACE_DETECT_TOP_K,
        FACE_IGNORE_ZONES,
        FACE_MIN_EYES,
        FACE_REQUIRE_EYES,
        PRESENCE_LEAVE_SCORE,
        PRESENCE_MISSED_DECAY,
        PRESENCE_SCORE_MAX,
        PRESENCE_SEEN_GAIN,
        PROFILE_FACE_CASCADE_FILE,
        REMINDER_COOLDOWN_SECONDS,
        RETURN_TRIGGER_MIN_AWAY_SECONDS,
        SIT_LIMIT_SECONDS,
        YUNET_MODEL_FILE,
    )
    from .interaction_service import trigger_interaction
    from .schedule_manager import build_dynamic_prompt
    from .sleep_reminder_service import trigger_due_sleep_reminder
else:
    from config import (
        AWAY_THRESHOLD_SECONDS,
        CAMERA_AWB_MODE,
        CAMERA_COLOR_ORDER,
        CAMERA_COLOUR_GAINS,
        CAMERA_FORMAT,
        CAMERA_GRAY_WORLD_STRENGTH,
        CAMERA_SIZE,
        FACE_CASCADE_FILE,
        FACE_DETECT_BACKEND,
        FACE_DETECT_CONFIDENCE,
        FACE_DETECT_MAX_ASPECT,
        FACE_DETECT_MAX_SIZE_RATIO,
        FACE_DETECT_MIN_NEIGHBORS,
        FACE_DETECT_NMS_THRESHOLD,
        FACE_DETECT_PROFILE_ENABLED,
        FACE_DETECT_MIN_SIZE,
        FACE_DETECT_MIN_ASPECT,
        FACE_DETECT_SCALE_FACTOR,
        FACE_DETECT_TOP_K,
        FACE_IGNORE_ZONES,
        FACE_MIN_EYES,
        FACE_REQUIRE_EYES,
        PRESENCE_LEAVE_SCORE,
        PRESENCE_MISSED_DECAY,
        PRESENCE_SCORE_MAX,
        PRESENCE_SEEN_GAIN,
        PROFILE_FACE_CASCADE_FILE,
        REMINDER_COOLDOWN_SECONDS,
        RETURN_TRIGGER_MIN_AWAY_SECONDS,
        SIT_LIMIT_SECONDS,
        YUNET_MODEL_FILE,
    )
    from interaction_service import trigger_interaction
    from schedule_manager import build_dynamic_prompt
    from sleep_reminder_service import trigger_due_sleep_reminder

try:
    from picamera2 import Picamera2
except ImportError:
    PICAMERA_IMPORT_ERROR = None
    for system_site_path in (
        "/usr/lib/python3/dist-packages",
        "/usr/lib/python3.11/dist-packages",
    ):
        if os.path.isdir(system_site_path) and system_site_path not in sys.path:
            sys.path.append(system_site_path)
    try:
        from picamera2 import Picamera2
        PICAMERA_IMPORT_ERROR = None
    except ImportError as e:
        PICAMERA_IMPORT_ERROR = e
        Picamera2 = None
else:
    PICAMERA_IMPORT_ERROR = None

try:
    import mediapipe as mp
except ImportError:
    mp = None


def _parse_ignore_zones(zones_text, frame_width, frame_height):
    zones = []
    for raw_zone in zones_text.split(";"):
        raw_zone = raw_zone.strip()
        if not raw_zone:
            continue

        try:
            x, y, w, h = (float(value.strip()) for value in raw_zone.split(","))
        except ValueError:
            print(f"[Warning] Invalid FACE_IGNORE_ZONES entry: {raw_zone}")
            continue

        if max(x, y, w, h) <= 1.0:
            x *= frame_width
            w *= frame_width
            y *= frame_height
            h *= frame_height

        zones.append((int(x), int(y), int(w), int(h)))
    return zones


def _overlap_ratio(box_a, box_b):
    ax, ay, aw, ah = box_a
    bx, by, bw, bh = box_b
    x1 = max(ax, bx)
    y1 = max(ay, by)
    x2 = min(ax + aw, bx + bw)
    y2 = min(ay + ah, by + bh)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    return ((x2 - x1) * (y2 - y1)) / float(aw * ah)


def _is_valid_face(gray, face, eye_cascade, ignore_zones, require_eyes=True):
    x, y, w, h = face
    frame_height, frame_width = gray.shape[:2]

    aspect = w / float(h)
    if aspect < FACE_DETECT_MIN_ASPECT or aspect > FACE_DETECT_MAX_ASPECT:
        return False

    if (
        max(w / float(frame_width), h / float(frame_height))
        > FACE_DETECT_MAX_SIZE_RATIO
    ):
        return False

    if any(_overlap_ratio(face, zone) > 0.35 for zone in ignore_zones):
        return False

    if (
        require_eyes
        and FACE_REQUIRE_EYES
        and eye_cascade is not None
        and not eye_cascade.empty()
    ):
        upper_face = gray[y : y + int(h * 0.65), x : x + w]
        eyes = eye_cascade.detectMultiScale(
            upper_face,
            1.08,
            5,
            minSize=(max(8, w // 8), max(8, h // 12)),
        )
        if len(eyes) < FACE_MIN_EYES:
            return False

    return True


def _load_cascade(configured_file, fallback_name=None):
    cascade = cv2.CascadeClassifier(configured_file)
    if cascade.empty() and fallback_name:
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + fallback_name)
    return cascade


def _parse_colour_gains(gains_text):
    if not gains_text.strip():
        return None
    try:
        red_gain, blue_gain = (float(value.strip()) for value in gains_text.split(","))
    except ValueError:
        print(f"[Warning] Invalid CAMERA_COLOUR_GAINS: {gains_text}")
        return None
    return red_gain, blue_gain


def _normalize_camera_frame(frame):
    if frame is None:
        return frame

    if frame.ndim == 2:
        return cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)

    if frame.shape[2] == 4:
        if CAMERA_COLOR_ORDER in ("BGR", "BGRA", "XRGB"):
            return cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
        return cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)

    if CAMERA_COLOR_ORDER == "BGR":
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return frame


def _apply_gray_world(rgb_frame):
    strength = max(0.0, min(1.0, CAMERA_GRAY_WORLD_STRENGTH))
    if strength <= 0:
        return rgb_frame

    channel_means = cv2.mean(rgb_frame)[:3]
    gray_mean = sum(channel_means) / 3.0
    gains = [
        1.0 if mean <= 1.0 else 1.0 + ((gray_mean / mean) - 1.0) * strength
        for mean in channel_means
    ]
    gains = [max(0.55, min(1.75, gain)) for gain in gains]
    balanced = rgb_frame.astype(np.float32)
    balanced[:, :, 0] *= gains[0]
    balanced[:, :, 1] *= gains[1]
    balanced[:, :, 2] *= gains[2]
    return np.clip(balanced, 0, 255).astype(np.uint8)


def _detect_faces(gray, frontal_cascade, profile_cascade):
    frontal_faces = []
    profile_faces = []

    if not frontal_cascade.empty():
        frontal_faces = [
            tuple(face)
            for face in frontal_cascade.detectMultiScale(
                gray,
                FACE_DETECT_SCALE_FACTOR,
                FACE_DETECT_MIN_NEIGHBORS,
                minSize=(FACE_DETECT_MIN_SIZE, FACE_DETECT_MIN_SIZE),
            )
        ]

    if (
        FACE_DETECT_PROFILE_ENABLED
        and profile_cascade is not None
        and not profile_cascade.empty()
    ):
        profile_faces.extend(
            tuple(face)
            for face in profile_cascade.detectMultiScale(
                gray,
                FACE_DETECT_SCALE_FACTOR,
                max(3, FACE_DETECT_MIN_NEIGHBORS - 2),
                minSize=(FACE_DETECT_MIN_SIZE, FACE_DETECT_MIN_SIZE),
            )
        )
        flipped = cv2.flip(gray, 1)
        frame_width = gray.shape[1]
        for fx, fy, fw, fh in profile_cascade.detectMultiScale(
            flipped,
            FACE_DETECT_SCALE_FACTOR,
            max(3, FACE_DETECT_MIN_NEIGHBORS - 2),
            minSize=(FACE_DETECT_MIN_SIZE, FACE_DETECT_MIN_SIZE),
        ):
            profile_faces.append((frame_width - fx - fw, fy, fw, fh))

    return frontal_faces, profile_faces


def _create_mediapipe_face_detector():
    if mp is None:
        print("[Warning] mediapipe is not installed; falling back to Haar cascade.")
        return None

    try:
        return mp.solutions.face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=FACE_DETECT_CONFIDENCE,
        )
    except Exception as e:
        print(f"[Warning] Failed to initialize MediaPipe Face Detection: {e}")
        return None


def _detect_mediapipe_faces(rgb_frame, detector):
    if detector is None:
        return []

    frame_height, frame_width = rgb_frame.shape[:2]
    try:
        result = detector.process(np.ascontiguousarray(rgb_frame))
    except Exception as e:
        print(f"[Warning] MediaPipe face detection failed: {e}")
        return []

    faces = []
    for detection in result.detections or []:
        bbox = detection.location_data.relative_bounding_box
        x1 = max(0, min(frame_width - 1, int(bbox.xmin * frame_width)))
        y1 = max(0, min(frame_height - 1, int(bbox.ymin * frame_height)))
        x2 = max(0, min(frame_width, int((bbox.xmin + bbox.width) * frame_width)))
        y2 = max(0, min(frame_height, int((bbox.ymin + bbox.height) * frame_height)))
        x, y = x1, y1
        w, h = x2 - x1, y2 - y1
        if w > 0 and h > 0:
            faces.append((x, y, w, h))

    return faces


def _create_yunet_face_detector():
    if not os.path.exists(YUNET_MODEL_FILE):
        print(
            "[Warning] YuNet model file not found: "
            f"{YUNET_MODEL_FILE}. Falling back to Haar cascade."
        )
        return None

    if not hasattr(cv2, "FaceDetectorYN"):
        print("[Warning] OpenCV FaceDetectorYN is unavailable; falling back to Haar.")
        return None

    try:
        return cv2.FaceDetectorYN.create(
            YUNET_MODEL_FILE,
            "",
            (CAMERA_SIZE[0], CAMERA_SIZE[1]),
            FACE_DETECT_CONFIDENCE,
            FACE_DETECT_NMS_THRESHOLD,
            FACE_DETECT_TOP_K,
        )
    except Exception as e:
        print(f"[Warning] Failed to initialize YuNet face detector: {e}")
        return None


def _detect_yunet_faces(rgb_frame, detector):
    if detector is None:
        return []

    frame_height, frame_width = rgb_frame.shape[:2]
    try:
        detector.setInputSize((frame_width, frame_height))
        _, detections = detector.detect(cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR))
    except Exception as e:
        print(f"[Warning] YuNet face detection failed: {e}")
        return []

    if detections is None:
        return []

    faces = []
    for detection in detections:
        x, y, w, h = detection[:4].astype(int)
        x1 = max(0, min(frame_width - 1, x))
        y1 = max(0, min(frame_height - 1, y))
        x2 = max(0, min(frame_width, x + w))
        y2 = max(0, min(frame_height, y + h))
        w, h = x2 - x1, y2 - y1
        if w > 0 and h > 0:
            faces.append((x1, y1, w, h))

    return faces


def _dedupe_faces(faces):
    deduped = []
    for face in sorted(faces, key=lambda item: item[2] * item[3], reverse=True):
        if all(_overlap_ratio(face, existing) < 0.45 for existing in deduped):
            deduped.append(face)
    return deduped


class ExternalPicameraCapture:
    def __init__(self):
        self.process = None
        self.frame_width, self.frame_height = CAMERA_SIZE
        self.frame_size = self.frame_width * self.frame_height * 3

    def start(self):
        script_path = os.path.join(os.path.dirname(__file__), "picamera_capture.py")
        command = [
            "/usr/bin/python3",
            script_path,
            "--width",
            str(self.frame_width),
            "--height",
            str(self.frame_height),
            "--format",
            CAMERA_FORMAT,
        ]
        self.process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def capture_array(self):
        if self.process is None or self.process.stdout is None:
            raise RuntimeError("External Picamera2 capture process is not running.")
        data = self.process.stdout.read(self.frame_size)
        if len(data) != self.frame_size:
            error = ""
            if self.process.stderr is not None:
                error = self.process.stderr.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"External Picamera2 capture stopped. {error}".strip())
        return np.frombuffer(data, dtype=np.uint8).reshape(
            (self.frame_height, self.frame_width, 3)
        )

    def stop(self):
        if self.process is None:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=1.0)


class VisionThread(QThread):
    change_face_signal = pyqtSignal(str)
    update_frame_signal = pyqtSignal(QImage)

    def run(self):
        use_external_capture = Picamera2 is None
        if use_external_capture:
            print(
                "[Camera] Picamera2 is not importable in this Python: "
                f"{sys.executable}. Starting /usr/bin/python3 camera helper instead."
            )
            if PICAMERA_IMPORT_ERROR is not None:
                print(f"[Camera] Import detail: {PICAMERA_IMPORT_ERROR}")

        print("Picamera2 Started")
        mediapipe_detector = None
        yunet_detector = None
        use_mediapipe = FACE_DETECT_BACKEND == "mediapipe"
        use_yunet = FACE_DETECT_BACKEND == "yunet"
        if use_yunet:
            yunet_detector = _create_yunet_face_detector()
            use_yunet = yunet_detector is not None
            if use_yunet:
                print(
                    "[Vision] Using OpenCV YuNet Face Detection "
                    f"(confidence={FACE_DETECT_CONFIDENCE:.2f})."
                )

        if use_mediapipe:
            mediapipe_detector = _create_mediapipe_face_detector()
            use_mediapipe = mediapipe_detector is not None
            if use_mediapipe:
                print(
                    "[Vision] Using MediaPipe Face Detection "
                    f"(confidence={FACE_DETECT_CONFIDENCE:.2f})."
                )

        face_cascade = _load_cascade(
            FACE_CASCADE_FILE,
            "haarcascade_frontalface_default.xml",
        )
        if not use_yunet and not use_mediapipe and face_cascade.empty():
            print(f"[Warning] Failed to load cascade file: {FACE_CASCADE_FILE}")
        profile_cascade = _load_cascade(
            PROFILE_FACE_CASCADE_FILE,
            "haarcascade_profileface.xml",
        )
        if (
            not use_yunet
            and not use_mediapipe
            and FACE_DETECT_PROFILE_ENABLED
            and profile_cascade.empty()
        ):
            print(
                "[Warning] Failed to load profile face cascade; "
                "side-face detection disabled."
            )
        eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml"
        )
        if FACE_REQUIRE_EYES and eye_cascade.empty():
            print("[Warning] Failed to load eye cascade; face eye check disabled.")

        try:
            if use_external_capture:
                self.picam2 = ExternalPicameraCapture()
                self.picam2.start()
                print("[Camera] External Picamera2 helper started.")
            else:
                self.picam2 = Picamera2()
                config = self.picam2.create_preview_configuration(
                    main={"size": CAMERA_SIZE, "format": CAMERA_FORMAT}
                )
                self.picam2.configure(config)
                controls = {"AwbEnable": True}
                colour_gains = _parse_colour_gains(CAMERA_COLOUR_GAINS)
                if colour_gains is not None:
                    controls["ColourGains"] = colour_gains
                try:
                    self.picam2.set_controls(controls)
                    print(f"[Camera] Controls applied: {controls}")
                    if CAMERA_AWB_MODE != "auto":
                        print(
                            "[Camera] CAMERA_AWB_MODE is set, but this build only "
                            "applies AwbEnable/ColourGains safely."
                        )
                except Exception as e:
                    print(f"[Warning] Camera colour controls were not accepted: {e}")
                self.picam2.start()
        except Exception as e:
            print(f"[Error] Picamera2 open failed: {e}")
            if mediapipe_detector is not None:
                mediapipe_detector.close()
            return

        print(
            "[Camera] Preview format="
            f"{CAMERA_FORMAT}, color_order={CAMERA_COLOR_ORDER}, "
            f"gray_world_strength={CAMERA_GRAY_WORLD_STRENGTH}"
        )
        print("Initializing camera in 2 seconds...")
        time.sleep(2.0)
        print("Camera initialized, starting capture...")

        is_present = False
        last_seen_time = time.time()
        last_seen_time_when_left = time.time()
        sit_start_time = 0
        last_drink_reminder = 0
        presence_score = 0.0
        has_been_present = False

        try:
            while not self.isInterruptionRequested():
                try:
                    frame = self.picam2.capture_array()
                except Exception as e:
                    print(f"[Warning] Failed to capture frame: {e}")
                    time.sleep(0.1)
                    continue

                rgb_frame = _normalize_camera_frame(frame)
                rgb_frame = _apply_gray_world(rgb_frame)
                gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
                gray = cv2.equalizeHist(gray)
                ignore_zones = _parse_ignore_zones(
                    FACE_IGNORE_ZONES,
                    rgb_frame.shape[1],
                    rgb_frame.shape[0],
                )
                if use_yunet:
                    raw_faces = _dedupe_faces(
                        _detect_yunet_faces(rgb_frame, yunet_detector)
                    )
                    faces = [
                        face
                        for face in raw_faces
                        if _is_valid_face(
                            gray,
                            face,
                            eye_cascade,
                            ignore_zones,
                            require_eyes=False,
                        )
                    ]
                elif use_mediapipe:
                    raw_faces = _dedupe_faces(
                        _detect_mediapipe_faces(rgb_frame, mediapipe_detector)
                    )
                    faces = [
                        face
                        for face in raw_faces
                        if _is_valid_face(
                            gray,
                            face,
                            eye_cascade,
                            ignore_zones,
                            require_eyes=False,
                        )
                    ]
                else:
                    raw_frontal_faces, raw_profile_faces = _detect_faces(
                        gray,
                        face_cascade,
                        profile_cascade,
                    )
                    frontal_faces = [
                        face
                        for face in raw_frontal_faces
                        if _is_valid_face(gray, face, eye_cascade, ignore_zones)
                    ]
                    profile_faces = [
                        face
                        for face in raw_profile_faces
                        if _is_valid_face(
                            gray,
                            face,
                            eye_cascade,
                            ignore_zones,
                            require_eyes=False,
                        )
                    ]
                    faces = _dedupe_faces(frontal_faces + profile_faces)
                    raw_faces = _dedupe_faces(raw_frontal_faces + raw_profile_faces)

                for x, y, w, h in raw_faces:
                    color = (
                        (0, 255, 0)
                        if (x, y, w, h) in faces
                        else (255, 0, 0)
                    )
                    cv2.rectangle(rgb_frame, (x, y), (x + w, y + h), color, 2)
                for x, y, w, h in ignore_zones:
                    cv2.rectangle(rgb_frame, (x, y), (x + w, y + h), (0, 80, 255), 2)

                rgb_image = rgb_frame
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                q_img = QImage(
                    rgb_image.data,
                    w,
                    h,
                    bytes_per_line,
                    QImage.Format_RGB888,
                ).copy()
                self.update_frame_signal.emit(q_img)

                current_time = time.time()
                face_seen = len(faces) > 0
                if face_seen:
                    presence_score = min(
                        PRESENCE_SCORE_MAX,
                        presence_score + PRESENCE_SEEN_GAIN,
                    )
                    last_seen_time = current_time
                else:
                    presence_score = max(
                        0.0,
                        presence_score - PRESENCE_MISSED_DECAY,
                    )

                if face_seen or presence_score > PRESENCE_LEAVE_SCORE:
                    if not is_present:
                        is_present = True
                        sit_start_time = current_time
                        away_duration = current_time - last_seen_time_when_left
                        print(f"\n[Presence] Companion returned after {away_duration:.1f}s")

                        self.change_face_signal.emit("idle")

                        if (
                            has_been_present
                            and away_duration < RETURN_TRIGGER_MIN_AWAY_SECONDS
                        ):
                            print("[Presence] Short tracking dropout ignored.")
                            time.sleep(0.1)
                            continue
                        has_been_present = True

                        if trigger_due_sleep_reminder(show_drawer=True):
                            time.sleep(0.1)
                            continue

                        try:
                            base_prompt = build_dynamic_prompt()
                        except Exception:
                            base_prompt = "You are Vertin."

                        if away_duration < 15:
                            final_prompt = (
                                base_prompt
                                + f" Note: I was only away for {away_duration:.0f} "
                                "seconds. Keep it very short. Do not begin with "
                                "filler words or interjections such as Ah, Oh, "
                                "Well, Hmm, Hm, or Alas."
                            )
                        else:
                            final_prompt = (
                                base_prompt
                                + " Note: I have returned after being away for a while. "
                                "Acknowledge time. Do not begin with filler words or "
                                "interjections such as Ah, Oh, Well, Hmm, Hm, or Alas."
                            )
                        trigger_interaction(final_prompt, show_drawer=True)
                    else:
                        trigger_due_sleep_reminder(show_drawer=True)
                        sit_duration = current_time - sit_start_time
                        reminder_due = (
                            sit_duration > SIT_LIMIT_SECONDS
                            and current_time - last_drink_reminder
                            > REMINDER_COOLDOWN_SECONDS
                        )
                        if reminder_due:
                            print(
                                "\n[Reminder] Long sitting duration reached: "
                                f"{sit_duration:.0f}s"
                            )
                            reminder_context = (
                                "Urgent: I've been sitting here staring at the screen "
                                "for a very long time. Remind me to drink black tea."
                            )
                            trigger_interaction(reminder_context, show_drawer=True)
                            last_drink_reminder = current_time
                else:
                    missed_for = current_time - last_seen_time
                    if is_present and missed_for > AWAY_THRESHOLD_SECONDS:
                        is_present = False
                        last_seen_time_when_left = current_time
                        print(
                            "\n[Presence] Companion left after "
                            f"{missed_for:.1f}s without a stable face."
                        )
                        self.change_face_signal.emit("sleeping")

                time.sleep(0.1)

        finally:
            if mediapipe_detector is not None:
                mediapipe_detector.close()
            try:
                self.picam2.stop()
                print("Camera released.")
            except Exception:
                pass
