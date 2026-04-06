from __future__ import annotations

import argparse
import configparser
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.ini"
HEALTH_URL = "http://127.0.0.1:5000/health"


def load_config() -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH, encoding="utf-8")
    return config


def is_proxy_running() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False


def start_proxy(mode: str) -> subprocess.Popen[bytes]:
    creationflags = 0
    stdout = None
    stderr = None
    if mode == "hidden" and sys.platform.startswith("win"):
        creationflags = subprocess.CREATE_NO_WINDOW
        stdout = subprocess.DEVNULL
        stderr = subprocess.DEVNULL

    return subprocess.Popen(
        [sys.executable, "Danmaku_to_ass_proxy.py"],
        cwd=BASE_DIR,
        creationflags=creationflags,
        stdout=stdout,
        stderr=stderr,
    )


def wait_for_proxy(timeout_seconds: float = 10.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if is_proxy_running():
            return True
        time.sleep(0.4)
    return False


def launch_potplayer(potplayer_path: str, extra_args: list[str]) -> subprocess.Popen[bytes]:
    if sys.platform.startswith("win"):
        return subprocess.Popen([potplayer_path, *extra_args], cwd=BASE_DIR)
    return subprocess.Popen([potplayer_path, *extra_args], cwd=BASE_DIR)


def terminate_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch PotPlayer with local danmaku proxy")
    parser.add_argument(
        "--proxy-mode",
        choices=["hidden", "console"],
        default="hidden",
        help="How to start the danmaku proxy if it is not already running",
    )
    parser.add_argument(
        "potplayer_args",
        nargs="*",
        help="Optional arguments passed through to PotPlayer, for example a video URL",
    )
    args = parser.parse_args()

    config = load_config()
    potplayer_path = config.get(
        "PotPlayer",
        "Path",
        fallback=r"D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe",
    )

    proxy_started_by_launcher = False
    proxy_process: subprocess.Popen[bytes] | None = None

    if not is_proxy_running():
        proxy_process = start_proxy(args.proxy_mode)
        proxy_started_by_launcher = True
        if not wait_for_proxy():
            print("Failed to start danmaku proxy.", file=sys.stderr)
            terminate_process(proxy_process)
            return 1

    potplayer_process = launch_potplayer(potplayer_path, args.potplayer_args)

    try:
        return potplayer_process.wait()
    finally:
        if proxy_started_by_launcher and proxy_process is not None:
            terminate_process(proxy_process)


if __name__ == "__main__":
    raise SystemExit(main())
