"""Current-user Windows startup registration, shared with the installer."""

import os
import subprocess
import sys
from pathlib import Path

from src.utils.helpers import app_dir

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "KunOrder"


def command():
    executable = Path(sys.executable)
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([str(executable)])
    pythonw = executable.with_name("pythonw.exe")
    return subprocess.list2cmdline(
        [str(pythonw if pythonw.exists() else executable), str(app_dir() / "src" / "main.py")]
    )


def read():
    if os.name != "nt":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0]
    except FileNotFoundError:
        return None


def write(value):
    if os.name != "nt":
        return
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if value is None:
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, value)
