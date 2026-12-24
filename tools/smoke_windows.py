"""End-to-end exercise for the disposable GitHub-hosted Windows runner only."""

import ctypes
import hashlib
import json
import os
import subprocess
import tempfile
import time
import winreg
from ctypes import wintypes
from pathlib import Path

from src import WINDOW_TITLE
from src.utils import tray_icon as tray

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SILENT = ["/SP-", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
SHELL_KEY = r"Software\Classes\Directory\shell\KunOrder\command"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def registry(path, key=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as handle:
            return winreg.QueryValueEx(handle, key)[0]
    except FileNotFoundError:
        return None


def restore_and_close(app):
    """Exercise the real native callback and Tk pump without a physical mouse."""
    visible = ctypes.windll.user32.IsWindowVisible
    iconic = ctypes.windll.user32.IsIconic
    visible.argtypes = iconic.argtypes = (wintypes.HWND,)
    hwnd = tray._find(tray.CLASS_NAME, "KunOrder")
    assert hwnd, "Missing native tray message window"
    main = tray._find(None, WINDOW_TITLE)
    assert not main or not visible(main) or iconic(main), "Expected minimized startup"
    assert tray._post(hwnd, tray.WM_TRAY, 1, tray.WM_LBUTTONUP)
    for _ in range(100):
        main = tray._find(None, WINDOW_TITLE)
        if main and visible(main) and not iconic(main):
            assert tray._post(main, tray.WM_CLOSE, 0, 0)
            assert app.wait(timeout=20) == 0
            print("Native tray click restored the window and WM_CLOSE exited cleanly.")
            return
        time.sleep(0.1)
    raise TimeoutError("Window not restored from tray")


def exercise_app(executable, temp):
    base = temp / "Local"
    profile = base / "KunOrder"
    profile.mkdir(parents=True)
    settings = {"general": {"close_to_tray": False}}
    (profile / "config.json").write_text(json.dumps(settings), encoding="utf-8")
    folder = temp / "整理 示例"
    folder.mkdir()
    source = folder / "输入.txt"
    source.write_text("KunOrder", encoding="utf-8")
    app = subprocess.Popen(
        [executable, "--minimized", "--manual", folder], env=dict(os.environ, LOCALAPPDATA=str(base))
    )
    try:
        for _ in range(180):
            if app.poll() is not None:
                raise RuntimeError(f"program exited unexpectedly: {app.returncode}")
            moved = list(folder.glob("*/输入.txt"))
            if moved and not source.exists() and moved[0].read_text(encoding="utf-8") == "KunOrder":
                print("Packaged app started minimized and organized a Unicode path.")
                restore_and_close(app)
                return
            time.sleep(0.25)
        logfile = profile / "logs" / "kunorder.log"
        if logfile.exists():
            print(logfile.read_text(encoding="utf-8"))
        raise TimeoutError("Packaged app did not complete --manual")
    finally:
        if app.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(app.pid)], check=False, timeout=15)
            app.wait(15)


def verify():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
    ):
        raise RuntimeError("Use a disposable GitHub-hosted Windows runner")
    if registry(SHELL_KEY) or registry(RUN_KEY, "KunOrder"):
        raise RuntimeError("Refusing to replace an existing KunOrder registration")
    with tempfile.TemporaryDirectory() as name:
        temp = Path(name)
        install = temp / "Installed"
        subprocess.run(
            [DIST / "KunOrderSetup.exe", *SILENT, f"/DIR={install}", "/TASKS=contextmenu,autostart"],
            check=True,
            timeout=90,
        )
        try:
            exe = install / "KunOrder.exe"
            assert exe.read_bytes() == (DIST / "KunOrder.exe").read_bytes()
            assert "--preview" in registry(SHELL_KEY)
            assert "KunOrder.exe" in registry(RUN_KEY, "KunOrder")
            exercise_app(exe, temp)
        finally:
            subprocess.run([install / "unins000.exe", *SILENT], check=True, timeout=90)
        assert not exe.exists()
        assert not registry(SHELL_KEY)
        assert not registry(RUN_KEY, "KunOrder")
        print("Install, registry, installed executable and uninstall checks passed.")
    with (DIST / "SHA256SUMS.txt").open("w", encoding="ascii", newline="\n") as checksums:
        for name in ("KunOrder.exe", "KunOrderSetup.exe"):
            digest = hashlib.sha256((DIST / name).read_bytes()).hexdigest()
            checksums.write(f"{digest}  {name}\n")


if __name__ == "__main__":
    verify()
