import socket

import requests

if __package__:
    from .config import WEATHER_LOCATION, WEB_PORT
else:
    from config import WEATHER_LOCATION, WEB_PORT


def get_ip_address():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Disconnected"


def get_cpu_temperature():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            return f"{int(f.read()) / 1000:.1f}C"
    except Exception:
        return "N/A"


def get_weather():
    try:
        url = f"https://wttr.in/{WEATHER_LOCATION}?format=%C+%t"
        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            return response.text.strip()
        return "Unknown"
    except Exception:
        return "Offline"


def get_system_status_text():
    ip = get_ip_address()
    temp = get_cpu_temperature()
    weather = get_weather()

    return (
        "[ SYSTEM STATUS ]\n\n"
        f"IP Address:\n{ip}:{WEB_PORT}\n\n"
        f"Core Temp:\n{temp}\n\n"
        f"Weather:\n{weather}"
    )
