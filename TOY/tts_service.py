import requests

if __package__:
    from .config import (
        MINIMAX_TTS_MODEL,
        MINIMAX_VOICE_ID,
        REPLY_AUDIO_FILE,
        required_env,
    )
else:
    from config import (
        MINIMAX_TTS_MODEL,
        MINIMAX_VOICE_ID,
        REPLY_AUDIO_FILE,
        required_env,
    )


def text_to_speech(text, output_file=REPLY_AUDIO_FILE):
    url = f"https://api.minimax.chat/v1/t2a_v2?GroupId={required_env('MINIMAX_GROUP_ID')}"
    headers = {
        "Authorization": f"Bearer {required_env('MINIMAX_API_KEY')}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MINIMAX_TTS_MODEL,
        "text": text,
        "stream": False,
        "voice_setting": {
            "voice_id": MINIMAX_VOICE_ID,
            "speed": 1.0,
            "vol": 1.0,
            "pitch": 0,
        },
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 1,
        },
    }

    response = requests.post(url, json=payload, headers=headers)
    if response.status_code != 200:
        return False

    data = response.json()
    if data.get("base_resp", {}).get("status_code") != 0:
        return False

    with open(output_file, "wb") as f:
        f.write(bytes.fromhex(data["data"]["audio"]))
    return True
