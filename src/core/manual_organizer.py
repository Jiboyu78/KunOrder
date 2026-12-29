"""Plan deterministic, direct transfers. Planning never mutates the filesystem."""

import logging
import os
import re
import shutil
import stat
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from threading import Event

from src.core.config_manager import date_folder
from src.utils.helpers import app_dir, data_dir

log = logging.getLogger(__name__)


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or is_link(info):
        raise ValueError(f"不是普通目录或包含链接 · {path}")
    return info.st_dev, info.st_ino


def _protected():
    paths = {data_dir(), Path(sys.executable)}
    # A standalone EXE can live in Downloads. Protect the EXE itself, not Downloads.
    if not getattr(sys, "frozen", False) or (app_dir() / "unins000.exe").is_file():
        paths.add(app_dir())
    return paths


def checked_root(folder):
    if not folder:
        raise ValueError("请选择文件夹")
    root = Path(os.path.abspath(folder))
    _directory(root)
    root = root.resolve(strict=True)
    protected = _protected() | {Path.home()}
    if os.name == "nt":
        protected.update(
            Path(os.environ[k])
            for k in (
                "WINDIR",
                "ProgramFiles",
                "ProgramFiles(x86)",
                "ProgramData",
                "LOCALAPPDATA",
                "APPDATA",
            )
            if k in os.environ
        )
    if not root.name or root in protected:
        raise ValueError("请选择具体的工作目录，不能整理磁盘根目录、用户主目录或程序目录")
    return root


def _fingerprint(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


@dataclass(frozen=True)
class Transfer:
    source: Path
    target: Path
    fingerprint: tuple


@dataclass
class Plan:
    root: Path
    identity: tuple
    copy: bool
    items: list = field(default_factory=list)
    skipped: int = 0
    failed: int = 0
    renamed: int = 0


@dataclass
class Result:
    completed: int = 0
    skipped: int = 0
    failed: int = 0
    cancelled: bool = False

    def summary(self):
        state = "已取消" if self.cancelled else "整理结束"
        return f"{state}  ·  已处理 {self.completed}  ·  跳过 {self.skipped}  ·  失败 {self.failed}"


def _same_copy(source, dest, info, cancel):
    other = dest.lstat()
    if (
        is_link(other)
        or not stat.S_ISREG(other.st_mode)
        or (other.st_size, other.st_mtime_ns) != (info.st_size, info.st_mtime_ns)
    ):
        return False
    with source.open("rb") as left, dest.open("rb") as right:
        while not cancel.is_set():
            block = left.read(1024 * 1024)
            if block != right.read(1024 * 1024):
                return False
            if not block:
                return True
    return False


def _matching_copy(source, first, info, reserved, numbered, cancel):
    if first not in reserved and os.path.lexists(first) and _same_copy(source, first, info, cancel):
        return first

    # Allocation stops at the first free number, but a previous copy may be
    # beyond that gap. Index numbered names once per date directory and plan.
    folder = first.parent
    if folder not in numbered:
        by_name = {}
        with os.scandir(folder) as entries:
            for entry in entries:
                if cancel.is_set():
                    return None
                path = Path(entry.path)
                match = re.fullmatch(r"(.+)\(([1-9][0-9]*)\)", path.stem)
                if match:
                    original = folder / (match[1] + path.suffix)
                    by_name.setdefault(original, []).append((int(match[2]), path))
        for candidates in by_name.values():
            candidates.sort(reverse=True)
        numbered[folder] = by_name

    # Try low numbers first. Drop consumed names from the tail in the common
    # case where the source order is unchanged between runs.
    candidates = numbered[folder].get(first, [])
    for index in range(len(candidates) - 1, -1, -1):
        if cancel.is_set():
            break
        _, target = candidates[index]
        if target in reserved:
            candidates.pop(index)
        elif _same_copy(source, target, info, cancel):
            candidates.pop(index)
            return target
    return None


def _move_no_replace(src, dest):
    if os.name == "nt":
        # Windows rename fails if dest exists. Never use replace or shutil.move here.
        os.rename(src, dest)
    else:
        os.link(src, dest, follow_symlinks=False)
        src.unlink()


def _transfer(item, copy):
    src, dest = item.source, item.target
    if not copy:
        _move_no_replace(src, dest)
        return

    # Do not publish a partially written file, even when a copy is interrupted.
    writer = tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".kunorder-", suffix=".tmp", delete=False)
    temporary = Path(writer.name)
    try:
        with writer, src.open("rb") as reader:
            shutil.copyfileobj(reader, writer, length=1024 * 1024)
            writer.flush()
            os.fsync(writer.fileno())
        if _fingerprint(src.lstat()) != item.fingerprint:
            raise OSError("复制过程中文件发生变化")
        shutil.copystat(src, temporary)
        _move_no_replace(temporary, dest)
    finally:
        if temporary.exists():
            temporary.chmod(stat.S_IWRITE | stat.S_IREAD)
            temporary.unlink()


class ManualOrganizer:
    def __init__(self, config_manager):
        settings = config_manager.get("manual")
        self.pattern = settings["date_format"]
        self.copy = settings["keep_original"]
        self.excluded = tuple(settings["exclude_extensions"])

    def accepts(self, name):
        return not (name.startswith(".kunorder-") and name.endswith(".tmp")) and not name.lower().endswith(
            self.excluded
        )

    def plan(self, root_folder, report=log.warning, cancel=None):
        cancel = cancel or Event()
        root = checked_root(root_folder)
        plan = Plan(root, _directory(root), self.copy)
        reserved = set()
        counters = {}
        numbered = {}
        protected = _protected()
        pending = [root]
        while pending and not cancel.is_set():
            folder = pending.pop()
            try:
                _directory(folder)
                with os.scandir(folder) as scan:
                    entries = sorted(scan, key=lambda e: (e.name.casefold(), e.name))
            except (ValueError, OSError) as exc:
                plan.failed += 1
                report(f"无法扫描 {folder} · {exc}")
                continue

            children = []
            for entry in entries:
                if cancel.is_set():
                    break
                src = Path(entry.path)
                try:
                    # Windows DirEntry.stat may return zero for both device and inode.
                    # Use the same uncached identity source as the execution check.
                    info = src.lstat()
                    if is_link(info) or src in protected:
                        plan.skipped += 1
                    elif stat.S_ISDIR(info.st_mode):
                        children.append(src)
                    elif not stat.S_ISREG(info.st_mode) or not self.accepts(src.name):
                        plan.skipped += 1
                    else:
                        day = date_folder(self.pattern, datetime.fromtimestamp(info.st_mtime))
                        dest_dir = root / day
                        if folder == dest_dir:
                            plan.skipped += 1
                            continue
                        first = dest_dir / src.name
                        if os.path.lexists(dest_dir):
                            _directory(dest_dir)
                            if self.copy:
                                match = _matching_copy(src, first, info, reserved, numbered, cancel)
                                if match is not None:
                                    reserved.add(match)
                                    plan.skipped += 1
                                    continue
                        target = first
                        n = counters.get(first, 0)
                        while not cancel.is_set():
                            if n:
                                target = dest_dir / f"{src.stem}({n}){src.suffix}"
                            n += 1
                            if target in reserved:
                                continue
                            if not os.path.lexists(target):
                                plan.items.append(Transfer(src, target, _fingerprint(info)))
                                plan.renamed += target != first
                                break
                        reserved.add(target)
                        counters[first] = n
                except (OSError, ValueError, OverflowError) as exc:
                    plan.failed += 1
                    report(f"无法规划 {src} · {exc}")
            pending.extend(reversed(children))
        return plan

    @staticmethod
    def execute(plan, report=log.warning, cancel=None, progress=None):
        cancel = cancel or Event()
        result = Result(skipped=plan.skipped, failed=plan.failed)
        cleanup = set()
        for index, item in enumerate(plan.items, 1):
            if cancel.is_set():
                break
            try:
                if _directory(plan.root) != plan.identity:
                    raise ValueError("原目录已被替换")
                # Do not follow a substituted junction in either path.
                if plan.root not in item.source.parents or item.target.parent.parent != plan.root:
                    raise ValueError("文件不在所选的整理目录中")
                parent = item.source.parent
                while parent != plan.root:
                    _directory(parent)
                    parent = parent.parent
                info = item.source.lstat()
                if (
                    is_link(info)
                    or not stat.S_ISREG(info.st_mode)
                    or _fingerprint(info) != item.fingerprint
                ):
                    raise ValueError("文件已变化，请重新扫描")
                item.target.parent.mkdir(exist_ok=True)
                _directory(item.target.parent)
                _transfer(item, plan.copy)
                result.completed += 1
                if not plan.copy:
                    parent = item.source.parent
                    while parent != plan.root:
                        cleanup.add(parent)
                        parent = parent.parent
            except (OSError, ValueError) as exc:
                result.failed += 1
                report(f"处理失败 {item.source} → {item.target} · {exc}")
            if progress and (index % 50 == 0 or index == len(plan.items)):
                progress(index, len(plan.items))
        # Only prune directories emptied by this operation. Never recurse on deletion.
        for folder in sorted(cleanup, key=lambda p: len(p.parts), reverse=True):
            if cancel.is_set():
                break
            try:
                _directory(folder)
                folder.rmdir()
            except (OSError, ValueError):
                pass  # May still contain excluded files or a new download.
        result.cancelled = cancel.is_set()
        return result

    def organize(self, root_folder, report=log.warning, cancel=None, progress=None):
        plan = self.plan(root_folder, report, cancel)
        return self.execute(plan, report, cancel, progress)
