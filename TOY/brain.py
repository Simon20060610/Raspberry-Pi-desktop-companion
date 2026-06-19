import os
import time
import threading
import cv2
import pygame
from openai import OpenAI
import requests

if __package__:
    from .config import (
        DEEPSEEK_BASE_URL,
        DEEPSEEK_MODEL,
        MINIMAX_TTS_MODEL,
        MINIMAX_VOICE_ID,
        REPLY_AUDIO_FILE,
        required_env,
    )
    from .schedule_manager import build_dynamic_prompt
else:
    from config import (
        DEEPSEEK_BASE_URL,
        DEEPSEEK_MODEL,
        MINIMAX_TTS_MODEL,
        MINIMAX_VOICE_ID,
        REPLY_AUDIO_FILE,
        required_env,
    )
    from schedule_manager import build_dynamic_prompt

# ================= 初始化配置 =================
_llm_client = None


def get_llm_client():
    global _llm_client
    if _llm_client is None:
        _llm_client = OpenAI(
            api_key=required_env("DEEPSEEK_API_KEY"),
            base_url=DEEPSEEK_BASE_URL,
        )
    return _llm_client

# 初始化 pygame 音频混合器
pygame.mixer.init()

face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml') 

# ================= 核心 AI 与语音函数 =================
def chat_with_llm(scenario_context):
    print(f"\n[AI思考中...] 场景提示词: {scenario_context}")
    response = get_llm_client().chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content":"你现在的身份是《重返未来：1999》中的主角维尔汀（Vertin），即“司辰”（Timekeeper）。"
                    "你的性格冷静、从容、敏锐，带着英伦的古典与忧郁，但对作为同伴的我非常温柔与信任。"
                    "说话风格：带有复古的译制腔，充满诗意和隐喻，语调平缓不惊。"
                    "回复要求：必须完全代入维尔汀的身份，绝对不要打破第四面墙。字数尽量简短，像游戏中的待机台词或剧情对话，适合桌宠互动。请使用带有英式英语习惯的英文回复，绝对不要使用中文。回复内容不要包括任何关于你是AI或语言模型的提示，以及严禁输出任何动作描写、表情描写、心理活动、旁白！绝对不能使用星号（*）或括号来描述动作！不要有“Ah”这样的语气词。只能输出你要说的纯对话文字本身。"},
            {"role": "user", "content": scenario_context}
        ]
    )
    reply = response.choices[0].message.content
    print(f"桌宠回复: {reply}")
    return reply

def text_to_speech(text, output_file="reply.mp3"):
    url = f"https://api.minimax.chat/v1/t2a_v2?GroupId={required_env('MINIMAX_GROUP_ID')}"
    headers = {"Authorization": f"Bearer {required_env('MINIMAX_API_KEY')}", "Content-Type": "application/json"}
    payload = {
        "model": MINIMAX_TTS_MODEL, "text": text, "stream": False,
        "voice_setting": {"voice_id": MINIMAX_VOICE_ID, "speed": 1.0, "vol": 1.0, "pitch": 0},
        "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1}
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 200 and response.json().get("base_resp", {}).get("status_code") == 0:
        with open(output_file, "wb") as f:
            f.write(bytes.fromhex(response.json()["data"]["audio"]))
        return True
    return False

def play_audio(file_path):
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    pygame.mixer.music.unload()

def background_ai_task(context):
    reply = chat_with_llm(context)
    if text_to_speech(reply, REPLY_AUDIO_FILE):
        play_audio(REPLY_AUDIO_FILE)

def trigger_interaction(context):
    """启动一个新线程来处理网络请求和播放音频"""
    thread = threading.Thread(target=background_ai_task, args=(context,))
    thread.daemon = True  # 主程序退出时自动销毁该线程
    thread.start()


# ================= 3. 视觉与多变量状态机 =================
def run_vision_loop():
    print("=== 桌宠视觉与多模态状态机启动 ===")
    cap = cv2.VideoCapture(0)
    
    # 状态机变量
    is_present = False              
    last_seen_time = time.time()    
    sit_start_time = 0              
    last_drink_reminder = 0         
    
    # 灵敏度配置
    AWAY_THRESHOLD = 5.0            
    SIT_LIMIT_SECONDS = 3600        
    REMINDER_COOLDOWN = 1800        
    
    print("摄像头已就绪，正在监控书桌... (按 'q' 键安全退出)")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret: 
                print("[警告] 无法读取摄像头画面！")
                break
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            current_time = time.time()

            if len(faces) > 0:
                last_seen_time = current_time 
                
                if not is_present:
                    is_present = True
                    sit_start_time = current_time
                    away_duration = current_time - last_seen_time_when_left if 'last_seen_time_when_left' in locals() else 0
                    
                    print(f"\n[状态变更] 同伴入座！(刚才离开了 {away_duration:.1f} 秒)")
                    
                    base_prompt = build_dynamic_prompt()
                    if away_duration < 15:
                        final_prompt = base_prompt + " 额外信息：我只离开了几秒钟就坐下了。请用符合维尔汀（Vertin）设定的全英文（英式英语）简短回复，语气平缓、从容。绝不能包含中文。不要有“Ah”这样的语气词。"
                    else:
                        final_prompt = base_prompt + " 额外信息：我离开了较长时间才回来。请用符合维尔汀（Vertin）设定的全英文（英式英语）简短回复，可以提到时间的流逝。绝不能包含中文。不要有“Ah”这样的语气词。"
                    
                    trigger_interaction(final_prompt)
                    
                else:
                    sit_duration = current_time - sit_start_time
                    if sit_duration > SIT_LIMIT_SECONDS and (current_time - last_drink_reminder > REMINDER_COOLDOWN):
                        print(f"\n[系统触发] 久坐时长达到 {sit_duration:.0f} 秒，触发休息提醒！")
                        reminder_context = "紧急提醒：我已经连续盯着屏幕坐了很久了！请用符合维尔汀（Vertin）设定的全英文（英式英语）简短回复，以“司辰”的口吻提醒我喝杯红茶（black tea）。绝不能包含中文。不要有“Ah”这样的语气词。"
                        trigger_interaction(reminder_context)
                        last_drink_reminder = current_time 
                        
            else:
                if is_present and (current_time - last_seen_time > AWAY_THRESHOLD):
                    is_present = False
                    last_seen_time_when_left = last_seen_time
                    print("\n[状态变更] 确认同伴已离开座位，开始计时休眠...")

            # ----- 调试画面显示 -----
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, "You", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
            cv2.imshow('Desk Pet Vision', frame)
            
            # 正常退出的正确方式：在画面窗口上按 Q 键
            if cv2.waitKey(100) & 0xFF == ord('q'):
                print("[系统] 接收到退出指令 (Q键)...")
                break

    except KeyboardInterrupt:
        # 捕捉你在终端里狂按 Ctrl+C 的操作
        print("\n[系统] 接收到强制中断 (Ctrl+C)...")
        
    finally:
        # 【最重要的一步】无论怎么退出的，必定执行这里的清理工作
        print("[系统] 正在清理硬件资源...")
        cap.release()
        cv2.destroyAllWindows()
        pygame.quit() # 安全关闭音频混合器
        print("[系统] 摄像头与音频已安全释放，程序彻底结束。")

if __name__ == "__main__":
    run_vision_loop()
