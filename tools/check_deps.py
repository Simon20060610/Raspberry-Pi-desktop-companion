import argparse
import importlib.util
import subprocess
import sys


REQUIRED_PACKAGES = [
    ("PyQt5", "PyQt5", "PyQt5"),
    ("cv2", "opencv-contrib-python-headless==4.11.0.86", "OpenCV"),
    ("flask", "flask", "Flask"),
    ("ics", "ics", "ics"),
    ("mediapipe", "mediapipe", "MediaPipe"),
    ("numpy", "numpy", "NumPy"),
    ("openai", "openai", "OpenAI Python SDK"),
    ("pygame", "pygame", "pygame"),
    ("requests", "requests", "requests"),
]

OPTIONAL_SYSTEM_PACKAGES = [
    (
        "picamera2",
        "Picamera2",
        "Install on Raspberry Pi OS with: sudo apt install -y python3-picamera2",
    ),
]


def is_importable(module_name):
    return importlib.util.find_spec(module_name) is not None


def install_packages(package_names):
    command = [sys.executable, "-m", "pip", "install", *package_names]
    print("\nInstalling missing pip packages:")
    print(" ".join(command))
    subprocess.check_call(command)


def main():
    parser = argparse.ArgumentParser(
        description="Check and optionally install dependencies for TOY."
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install missing pip packages into the current Python environment.",
    )
    args = parser.parse_args()

    print(f"Python: {sys.version.split()[0]}")
    print(f"Executable: {sys.executable}\n")

    missing = []
    for module_name, package_name, display_name in REQUIRED_PACKAGES:
        if is_importable(module_name):
            print(f"[OK]      {display_name}")
        else:
            print(f"[MISSING] {display_name}  -> pip package: {package_name}")
            missing.append(package_name)

    optional_missing = []
    for module_name, display_name, hint in OPTIONAL_SYSTEM_PACKAGES:
        if is_importable(module_name):
            print(f"[OK]      {display_name}")
        else:
            print(f"[OPTION]  {display_name}  -> {hint}")
            optional_missing.append(display_name)

    if missing and args.install:
        install_packages(sorted(set(missing)))
        print("\nRe-run this command to verify everything imports cleanly.")
    elif missing:
        print("\nMissing pip packages found.")
        print("Install them with:")
        print(f"  {sys.executable} -m pip install " + " ".join(sorted(set(missing))))
        print("or run:")
        print(f"  {sys.executable} tools/check_deps.py --install")
    else:
        print("\nAll required pip dependencies are importable.")

    if optional_missing:
        print("\nOptional Raspberry Pi camera dependency is missing in this Python.")
        print("If the app cannot import Picamera2 inside conda, run the app with the")
        print("system Python environment that has python3-picamera2 installed, or install")
        print("Picamera2 into this environment using the Raspberry Pi OS-supported path.")

    if is_importable("mediapipe") and not is_importable("cv2"):
        print("\nOpenCV package metadata may be installed without an importable cv2 module.")
        print("Repair it with:")
        print("  python -m pip uninstall -y opencv-python opencv-contrib-python opencv-python-headless opencv-contrib-python-headless")
        print("  python -m pip install --no-cache-dir opencv-contrib-python-headless==4.11.0.86")


if __name__ == "__main__":
    main()
