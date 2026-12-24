import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.core.config_manager import ConfigManager
from src.gui.main_window import MainWindow
from src.gui.window_state import WindowState
from src.utils.helpers import resource


class WindowPolicyTest(unittest.TestCase):
    def setUp(self):
        self.window = Mock()
        self.window.state.return_value = "normal"
        self.tray = Mock()
        self.tray.ensure.return_value = True
        self.settings = ConfigManager()
        self.quit = Mock()
        self.state = WindowState(self.window, self.settings, self.tray, self.quit)

    def test_failed_icon_never_strands_startup_or_close(self):
        self.tray.ensure.return_value = False
        self.state.start(True)
        self.window.iconify.assert_called_once()
        self.window.withdraw.assert_not_called()
        self.state.close()
        self.quit.assert_called_once()

    def test_missing_tray_uses_taskbar(self):
        self.state.tray = None
        self.state.minimize()
        self.window.iconify.assert_called_once()
        self.assertFalse(self.state.hidden)

    def test_normal_start_close_and_restore(self):
        self.state.start(False)
        self.window.deiconify.assert_called_once()
        self.state.close()
        self.assertTrue(self.state.hidden)
        self.window.withdraw.assert_called_once()
        self.state.restore()
        self.assertFalse(self.state.hidden)
        self.window.lift.assert_called_once()
        self.quit.assert_not_called()

    def test_explorer_restart_with_and_without_recovery(self):
        self.state.start(True)
        self.state.refresh()
        self.assertTrue(self.state.hidden)
        self.tray.ensure.return_value = False
        self.state.refresh()
        self.assertFalse(self.state.hidden)
        self.window.deiconify.assert_called_once()

    def test_close_can_exit(self):
        self.settings.save({"general.close_to_tray": False})
        self.state.close()
        self.quit.assert_called_once()
        self.window.withdraw.assert_not_called()

    def test_title_bar_minimize_is_opt_in_and_child_unmap_is_ignored(self):
        self.window.state.return_value = "iconic"
        event = SimpleNamespace(widget=self.window)
        self.state._unmap(event)
        self.settings.save({"general.minimize_to_tray": True})
        self.state._unmap(SimpleNamespace(widget=Mock()))
        self.window.after_idle.assert_not_called()
        self.state._unmap(event)
        self.window.after_idle.call_args.args[0]()
        self.window.withdraw.assert_called_once()


class WindowSmokeTest(unittest.TestCase):
    def test_preview_confirm_and_activity(self):
        errors = []
        with patch.object(MainWindow, "_make_tray", return_value=None):
            try:
                app = MainWindow(ConfigManager())
            except tk.TclError as exc:
                if os.name != "nt" and "display" in str(exc):
                    self.skipTest(str(exc))
                raise
        self.addCleanup(app.quit_app)
        app.report_callback_exception = lambda kind, exc, tb: errors.append(exc)

        def settle():
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                app.update()
                if not app.job:
                    return
                time.sleep(0.01)
            self.fail("GUI did not dispatch job result")

        app.start()
        for key in app.pages:
            app.navigate(key)
            settle()
            self.assertTrue(app.pages[key].winfo_manager())
        app.navigate("folder")
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "演示.txt"
            file.write_text("test")
            app.submit(root, preview=True)
            settle()
            self.assertTrue(file.exists())
            self.assertEqual(len(app.home.review.plan.items), 1)
            self.assertTrue(app.save({"manual.keep_original": True}))
            self.assertIsNone(app.home.review.plan)
            app.confirm()
            self.assertTrue(file.exists())
            self.assertTrue(app.save({"manual.keep_original": False}))
            app.submit(root, preview=True)
            settle()
            app.confirm()
            settle()
            self.assertEqual(len(list(Path(root).glob("*/演示.txt"))), 1)
            self.assertIn("已处理 1", app.home.log.get("1.0", "end"))
        self.assertEqual(errors, [])

    @unittest.skipUnless(os.name == "nt", "Windows shell callbacks")
    def test_windows_native_tray_messages_and_cleanup(self):
        import ctypes

        from src.utils import tray_icon as tray

        self.assertEqual(
            ctypes.sizeof(tray.NotifyData), 976 if ctypes.sizeof(ctypes.c_void_p) == 8 else 956
        )
        window = tk.Tk()
        window.withdraw()
        self.addCleanup(window.destroy)
        actions = []
        with patch.object(tray, "_notify", return_value=True) as notify:
            icon = tray.TrayIcon(actions.append, resource("resources/icon.ico"))
            try:
                self.assertTrue(icon.visible)
                self.assertTrue(tray.show_existing())
                tray._post(icon.data.hWnd, tray.WM_TRAY, 1, tray.WM_LBUTTONUP)
                tray._post(icon.data.hWnd, icon.recreated, 0, 0)
                window.update()
                self.assertIn("show", actions)
                self.assertIn("refresh", actions)
                notify.return_value = False
                self.assertFalse(icon.ensure())
            finally:
                icon.close()
            self.assertIsNone(icon.data.hWnd)
            self.assertIsNone(icon.data.hIcon)
            self.assertEqual(notify.call_args.args[0], tray.NIM_DELETE)
