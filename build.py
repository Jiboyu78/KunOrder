"""Build the Windows binary and, optionally, a per-user Inno Setup installer."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from src import VERSION

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"


def version_file():
    numbers = tuple(map(int, VERSION.split(".")))
    numeric = numbers + (0,) * (4 - len(numbers))
    path = BUILD / "version.txt"
    path.write_text(
        f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numeric}, prodvers={numeric}, mask=0x3f, flags=0,
                    OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('FileDescription', 'KunOrder'),
    StringStruct('FileVersion', '{VERSION}'),
    StringStruct('ProductName', 'KunOrder'),
    StringStruct('ProductVersion', '{VERSION}'),
    StringStruct('OriginalFilename', 'KunOrder.exe')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])""",
        encoding="utf-8",
    )
    return path


def build(debug, clean):
    BUILD.mkdir(exist_ok=True)
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--noupx",
        "--name=KunOrder",
        "--specpath",
        str(BUILD),
        "--paths",
        str(ROOT),
        "--console" if debug else "--windowed",
        "--icon",
        str(ROOT / "resources/icon.ico"),
        "--version-file",
        str(version_file()),
        "--add-data",
        f"{ROOT / 'resources'};resources",
        "--add-data",
        f"{ROOT / 'config/default_config.json'};config",
    ]
    if clean:
        args.append("--clean")
    subprocess.run([*args, str(ROOT / "src/main.py")], check=True, cwd=ROOT)
    if not (DIST / "KunOrder.exe").is_file():
        raise FileNotFoundError("PyInstaller did not produce KunOrder.exe")


def installer():
    compiler = shutil.which("ISCC.exe")
    if not compiler:
        for env in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            if env not in os.environ:
                continue
            base = Path(os.environ[env])
            for folder in (base, base / "Programs"):
                for version in (6, 7):
                    exe = folder / f"Inno Setup {version}" / "ISCC.exe"
                    if exe.is_file():
                        compiler = str(exe)
                        break
    if not compiler:
        raise FileNotFoundError("Install Inno Setup 6 or add ISCC.exe to PATH")
    cmd = [compiler, f"/DKunVersion={VERSION}"]
    for path in (
        Path(compiler).parent / "Languages/ChineseSimplified.isl",
        BUILD / "ChineseSimplified.isl",
    ):
        if path.is_file():
            cmd.append(f"/DChineseMessages={path}")
            break
    subprocess.run([*cmd, str(ROOT / "installer/setup.iss")], check=True, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--debug", action="store_true", help="show the console")
    parser.add_argument("--clean", action="store_true", help="clean PyInstaller caches before building")
    parser.add_argument("--installer", action="store_true", help="also compile KunOrderSetup.exe")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Windows is required. Use the Windows build workflow on other systems.")
    build(args.debug, args.clean)
    if args.installer:
        installer()


if __name__ == "__main__":
    main()
