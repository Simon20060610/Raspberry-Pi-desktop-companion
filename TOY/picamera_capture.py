import argparse
import os
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--format", default="RGB888")
    args = parser.parse_args()

    raw_output = os.fdopen(os.dup(sys.stdout.fileno()), "wb", buffering=0)
    sys.stdout = sys.stderr

    from picamera2 import Picamera2

    picam2 = Picamera2()
    config = picam2.create_preview_configuration(
        main={"size": (args.width, args.height), "format": args.format}
    )
    picam2.configure(config)
    picam2.start()
    time.sleep(2.0)

    frame_size = args.width * args.height * 3
    try:
        while True:
            frame = picam2.capture_array()
            if frame.ndim == 2:
                frame = frame[:, :, None].repeat(3, axis=2)
            if frame.shape[2] > 3:
                frame = frame[:, :, :3]
            data = frame.astype("uint8", copy=False).tobytes()
            if len(data) == frame_size:
                raw_output.write(data)
    finally:
        picam2.stop()


if __name__ == "__main__":
    main()
