import json
import os
from datetime import datetime

if __package__:
    from .config import EXAM_FILE
    from .schedule_manager import LOCAL_TIMEZONE_OFFSET
else:
    from config import EXAM_FILE
    from schedule_manager import LOCAL_TIMEZONE_OFFSET


def _now_local():
    from datetime import datetime
    return datetime.utcnow() + LOCAL_TIMEZONE_OFFSET


def _read_exams():
    if not os.path.exists(EXAM_FILE):
        return []
    try:
        with open(EXAM_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_exams(exams):
    os.makedirs(os.path.dirname(EXAM_FILE), exist_ok=True)
    tmp_path = EXAM_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(exams, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, EXAM_FILE)


def add_exam(name, date, time="09:00", location="", note=""):
    # date: YYYY-MM-DD, time: HH:MM
    datetime.strptime(date, "%Y-%m-%d")
    if time:
        datetime.strptime(time, "%H:%M")
    else:
        time = "09:00"
    exams = _read_exams()
    exams.append(
        {
            "name": name.strip(),
            "date": date,
            "time": time,
            "location": location.strip(),
            "note": note.strip(),
            "created_at": _now_local().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    exams.sort(key=lambda x: (x.get("date", "9999-12-31"), x.get("time", "23:59")))
    _write_exams(exams)


def delete_exam(index):
    exams = _read_exams()
    if 0 <= index < len(exams):
        exams.pop(index)
        _write_exams(exams)
        return True
    return False


def get_exam_countdown_items(include_past=False):
    today = _now_local().date()
    result = []
    for idx, exam in enumerate(_read_exams()):
        try:
            exam_date = datetime.strptime(exam.get("date", ""), "%Y-%m-%d").date()
        except Exception:
            continue
        days_left = (exam_date - today).days
        if days_left < 0 and not include_past:
            continue
        result.append({**exam, "index": idx, "days_left": days_left})
    result.sort(key=lambda x: (x["days_left"], x.get("time", "23:59")))
    return result


def get_exam_countdown_text():
    exams = get_exam_countdown_items()
    if not exams:
        return "No exams archived. Add one from the local web console."
    lines = []
    for exam in exams[:8]:
        d = exam["days_left"]
        if d == 0:
            label = "D-Day"
        elif d > 0:
            label = f"D-{d}"
        else:
            label = f"D+{abs(d)}"
        loc = f" @ {exam.get('location')}" if exam.get("location") else ""
        lines.append(f"- {label}  {exam.get('name')}  {exam.get('date')} {exam.get('time', '')}{loc}")
    return "\n".join(lines)
