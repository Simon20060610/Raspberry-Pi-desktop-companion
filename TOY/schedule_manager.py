import os
from datetime import datetime, timedelta
from ics import Calendar

if __package__:
    from .config import SCHEDULE_FILE
else:
    from config import SCHEDULE_FILE

# 我们只需要定义当前的真实偏移量，不用再给课表加偏移了
LOCAL_TIMEZONE_OFFSET = timedelta(hours=8)

def get_time_greeting():
    """维尔汀的英伦复古风时间基调"""
    hour = (datetime.utcnow() + LOCAL_TIMEZONE_OFFSET).hour # 确保问候也是基于本地时间
    if 5 <= hour < 11:
        return "It is currently morning. Act as Vertin. Calmly and elegantly greet your companion, perhaps mentioning the morning mist or a new era dawning."
    elif 11 <= hour < 14:
        return "It is currently noon. Act as Vertin. Remind your companion in a gentle, poised British tone to take a brief intermission from their task."
    elif 14 <= hour < 18:
        return "It is currently afternoon. Act as Vertin. Offer a word of quiet encouragement as the wheel of time grinds through the day."
    elif 18 <= hour < 23:
        return "It is currently evening. Act as Vertin. Acknowledge your companion's dedication through the day with your signature calm, melancholic yet comforting tone."
    else:
        return "It is deep into the night. Act as Vertin. Persuade your companion to rest, speaking in a soft, low, and caring voice. Time waits for no one, but tonight can pause."

def get_upcoming_course(file_path=SCHEDULE_FILE, advance_minutes=30):
    """提取紧急课程（30分钟内）"""
    if not os.path.exists(file_path): return None
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            cal = Calendar(f.read())
    except Exception: return None

    # 获取当前真实的成都本地时间
    now_local = datetime.utcnow() + LOCAL_TIMEZONE_OFFSET
    upcoming_courses = []

    for event in cal.events:
        # 因为 ics 老库的特性，这里的 naive 时间就是文件里的字面时间（如 14:30）
        event_local = event.begin.naive 
        time_diff = event_local - now_local
        
        if timedelta(minutes=0) < time_diff <= timedelta(minutes=advance_minutes):
            upcoming_courses.append({
                "name": event.name,
                "minutes_left": int(time_diff.total_seconds() / 60),
                "time": event_local,
                "time_str": event_local.strftime("%H:%M"),
                "date_str": event_local.strftime("%Y-%m-%d"),
                "location": getattr(event, "location", "") or "",
            })
            
    upcoming_courses.sort(key=lambda x: x.get("time"))
    return upcoming_courses[0] if upcoming_courses else None

def get_todays_remaining_schedule(file_path=SCHEDULE_FILE):
    """提取今天尚未发生的剩余所有日程，用于简报"""
    if not os.path.exists(file_path): return []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            cal = Calendar(f.read())
    except Exception: return []

    now_local = datetime.utcnow() + LOCAL_TIMEZONE_OFFSET
    
    agenda = []
    for event in cal.events:
        event_local = event.begin.naive 
        
        # 条件：课表时间大于现在的本地时间，且属于今天
        if event_local > now_local and event_local.date() == now_local.date():
            agenda.append({
                "name": event.name,
                "time": event_local,
                "time_str": event_local.strftime("%H:%M"),
                "location": getattr(event, "location", "") or "",
            })
            
    agenda.sort(key=lambda x: x['time'])
    return agenda

def build_dynamic_prompt():
    """组装维尔汀场景上下文"""
    context = "[Scenario Context] "
    context += get_time_greeting()
    
    urgent_course = get_upcoming_course()
    if urgent_course:
        context += f" [URGENT REGULATOR] Your companion has an important class: '{urgent_course['name']}' in {urgent_course['minutes_left']} minutes. As the Timekeeper, calmly yet firmly urge them to head to the classroom. Do not let them be late."
        return context 
    
    remaining_agenda = get_todays_remaining_schedule()
    if remaining_agenda:
        agenda_str = ", ".join([f"'{item['name']}' at {item['time_str']}" for item in remaining_agenda])
        context += f" [AGENDA] Remaining tasks for today: {agenda_str}. Briefly and elegantly remind your companion of these upcoming duties in a poised manner."
    else:
        context += " [STATUS] There are no more scheduled tasks for today. Suggest they enjoy the tranquility or rest."
        
    return context

if __name__ == "__main__":
    print(build_dynamic_prompt())
