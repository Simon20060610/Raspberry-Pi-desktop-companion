import threading

if __package__:
    from .ai_service import chat_with_llm
    from .app_signals import signals
    from .audio_player import play_audio
    from .config import REPLY_AUDIO_FILE
    from .tts_service import text_to_speech
else:
    from ai_service import chat_with_llm
    from app_signals import signals
    from audio_player import play_audio
    from config import REPLY_AUDIO_FILE
    from tts_service import text_to_speech


def background_ai_task(context, show_drawer=False):
    try:
        reply = chat_with_llm(context)
    except Exception as e:
        print(f"[AI Error] Failed to get reply: {e}")
        return

    print(f"Vertin reply: {reply}")

    signals.update_text_signal.emit(reply)
    if show_drawer:
        signals.toggle_drawer_signal.emit(True)

    try:
        if text_to_speech(reply, REPLY_AUDIO_FILE):
            play_audio(REPLY_AUDIO_FILE)
    except Exception as e:
        print(f"[TTS Error] Failed to synthesize or play audio: {e}")


def trigger_interaction(context, show_drawer=False):
    thread = threading.Thread(
        target=background_ai_task,
        args=(context, show_drawer),
        daemon=True,
    )
    thread.start()
