import os
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from src.core.config_manager import ConfigManager
from src.core.manual_organizer import ManualOrganizer, checked_root

DAY = "2024-05-06"


class OrganizerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "示例 文件夹"
        self.root.mkdir()
        self.config = ConfigManager()
        self.engine = ManualOrganizer(self.config)
        self.errors = []

    def file(self, name, text="content", day=6):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        stamp = datetime(2024, 5, day, 12).timestamp()
        os.utime(path, (stamp, stamp))
        return path

    def copy_mode(self):
        self.config.save({"manual.keep_original": True})
        self.engine = ManualOrganizer(self.config)

    def link(self, path, target):
        try:
            path.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as exc:
            self.skipTest(f"Symbolic links unavailable: {exc}")

    def test_read_only_preview_direct_move_and_repeat(self):
        a = self.file("a/收据.txt", "alpha")
        b = self.file("b/收据.txt", "beta")
        c = self.file("收据.txt", "gamma", 7)
        plan = self.engine.plan(self.root)
        self.assertTrue(all(f.exists() for f in (a, b, c)))
        self.assertFalse((self.root / DAY).exists())
        self.assertEqual(plan.renamed, 1)
        result = self.engine.execute(plan)
        self.assertEqual((result.completed, result.failed), (3, 0))
        self.assertEqual((self.root / DAY / "收据.txt").read_text(), "alpha")
        self.assertEqual((self.root / DAY / "收据(1).txt").read_text(), "beta")
        self.assertEqual((self.root / "2024-05-07" / c.name).read_text(), "gamma")
        self.assertFalse(a.parent.exists())
        self.assertEqual(self.engine.organize(self.root).completed, 0)

    def test_original_retained_at_both_levels_and_no_endless_copies(self):
        self.copy_mode()
        paths = [self.file("report.txt", "root"), self.file("a/report.txt", "other")]
        self.assertEqual(self.engine.organize(self.root).completed, 2)
        self.assertEqual([p.read_text() for p in paths], ["root", "other"])
        self.assertEqual(self.engine.organize(self.root).completed, 0)
        self.assertEqual(len(list(self.root.rglob("*.txt"))), 4)

    def test_copy_compares_contents_even_if_time_and_size_match(self):
        self.copy_mode()
        self.file("data", "new")
        existing = self.file(f"{DAY}/data", "old")
        self.assertEqual(self.engine.organize(self.root).completed, 1)
        self.assertEqual(existing.read_text(), "old")
        self.assertEqual(existing.with_name("data(1)").read_text(), "new")

    def test_new_earlier_source_does_not_duplicate_the_later_one(self):
        self.copy_mode()
        self.file("b/收据.txt", "beta")
        self.assertEqual(self.engine.organize(self.root).completed, 1)
        earlier = self.file("a/收据.txt", "same")  # Same length and timestamp, different contents.
        plan = self.engine.plan(self.root)
        self.assertEqual([(t.source, t.target.name) for t in plan.items], [(earlier, "收据(1).txt")])
        self.assertEqual(plan.renamed, 1)
        self.assertEqual(self.engine.execute(plan).completed, 1)
        self.assertEqual(self.engine.organize(self.root).completed, 0)

    def test_copy_matches_across_numbering_gaps_and_still_allocates_the_first_gap(self):
        self.copy_mode()
        self.file(f"{DAY}/图.final.png", "base")
        self.file(f"{DAY}/图.final(3).png", "copy")
        self.file("a/图.final.png", "copy")
        other = self.file("b/图.final.png", "more")
        plan = self.engine.plan(self.root)
        self.assertEqual([(t.source, t.target.name) for t in plan.items], [(other, "图.final(1).png")])
        self.assertEqual(self.engine.execute(plan).completed, 1)
        self.assertEqual(self.engine.organize(self.root).completed, 0)

    def test_a_numbered_copy_only_accounts_for_one_original(self):
        self.copy_mode()
        self.file(f"{DAY}/data(12)")
        self.file("a/data")
        self.file("b/data")
        plan = self.engine.plan(self.root)
        self.assertEqual([t.target.name for t in plan.items], ["data"])
        self.assertEqual(plan.renamed, 0)
        self.assertEqual(self.engine.execute(plan).completed, 1)
        self.assertEqual(self.engine.organize(self.root).completed, 0)

    def test_non_generated_numbers_are_not_copy_candidates(self):
        self.copy_mode()
        self.file(f"{DAY}/notes(01).txt")
        self.file(f"{DAY}/notes(0).txt")
        self.file("notes.txt")
        self.assertEqual(self.engine.organize(self.root).completed, 1)
        self.assertTrue((self.root / DAY / "notes.txt").exists())

    def test_exclusions_and_safe_cleanup(self):
        skipped = self.file("x/archive.TAR.GZ")
        empty = self.root / "unrelated"
        empty.mkdir()
        self.file("x/dir/file")
        self.config.save({"manual.exclude_extensions": ["Tar.GZ"]})
        result = ManualOrganizer(self.config).organize(self.root)
        self.assertEqual(result.skipped, 1)
        self.assertTrue(skipped.exists() and empty.is_dir())
        self.assertFalse((self.root / "x/dir").exists())

    def test_existing_same_day_file_never_rewritten(self):
        before = self.file(f"{DAY}/a.jpg", "archived")
        self.file("a.jpg", "fresh")
        self.assertEqual(self.engine.organize(self.root).completed, 1)
        self.assertEqual(before.read_text(), "archived")
        self.assertEqual(before.with_name("a(1).jpg").read_text(), "fresh")

    def test_destination_appeared_after_preview(self):
        for copy in (False, True):
            with self.subTest(copy=copy):
                if copy:
                    self.copy_mode()
                source = self.file(f"input{copy}", "first")
                plan = self.engine.plan(self.root)
                late = self.file(f"{DAY}/{source.name}", "late")
                result = self.engine.execute(plan, self.errors.append)
                self.assertEqual(result.failed, 1)
                self.assertEqual(late.read_text(), "late")
                self.assertEqual(source.read_text(), "first")
                source.unlink()

    def test_source_changed_after_preview(self):
        source = self.file("a")
        plan = self.engine.plan(self.root)
        source.write_text("different file")
        self.assertEqual(self.engine.execute(plan, self.errors.append).failed, 1)
        self.assertTrue(source.exists())

    def test_transfer_failure_does_not_abort_other_files(self):
        source = self.file("a")
        self.file(DAY, "blocking file", day=7)
        self.file("c", day=8)
        result = self.engine.organize(self.root, self.errors.append)
        self.assertEqual((result.completed, result.failed), (2, 1))
        self.assertTrue(source.exists())

    def test_copy_rollback_on_partial_write(self):
        self.copy_mode()
        source = self.file("a")
        with patch("shutil.copyfileobj", side_effect=OSError("disk full")):
            result = self.engine.organize(self.root, self.errors.append)
        self.assertEqual(result.failed, 1)
        self.assertTrue(source.exists())
        self.assertFalse((self.root / DAY / "a").exists())

    def test_links_are_not_traversed(self):
        outside = self.root.parent / "other"
        outside.mkdir()
        original = outside / "private.txt"
        original.write_text("private")
        self.link(self.root / "shortcut", outside)
        self.link(self.root / "shortcut.txt", original)
        self.assertEqual(self.engine.organize(self.root).completed, 0)
        self.assertTrue(original.exists())

    def test_destination_link_substituted_after_scan(self):
        original = self.file("a")
        plan = self.engine.plan(self.root)
        outside = self.root.parent / "elsewhere"
        outside.mkdir()
        self.link(self.root / DAY, outside)
        self.assertEqual(self.engine.execute(plan, self.errors.append).failed, 1)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertTrue(original.exists())

    def test_cancel_and_invalid_root(self):
        file = self.file("data")
        stop = threading.Event()
        stop.set()
        self.assertTrue(self.engine.execute(self.engine.plan(self.root), cancel=stop).cancelled)
        self.assertTrue(file.exists())
        for path in (self.root.anchor, Path.home(), "", file):
            with self.assertRaises(ValueError):
                checked_root(path)
