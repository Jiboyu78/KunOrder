"""Window lifecycle policy, separate from the Windows notification API."""

import logging

log = logging.getLogger(__name__)


class WindowState:
    def __init__(self, window, config, tray, quit_app):
        self.window = window
        self.config = config
        self.tray = tray
        self.quit_app = quit_app
        self.hidden = False
        self.maximized = False
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Unmap>", self._unmap, add="+")
        self.window.bind("<Configure>", self._remember, add="+")

    def _remember(self, event):
        if event.widget is self.window and self.window.state() in ("normal", "zoomed"):
            self.maximized = self.window.state() == "zoomed"

    def _unmap(self, event):
        if event.widget is self.window and self.config.get("general.minimize_to_tray"):
            self.window.after_idle(self._on_minimized)

    def _on_minimized(self):
        if self.window.state() == "iconic" and not self.hidden:
            self.minimize()

    def available(self):
        try:
            return bool(self.tray and self.tray.ensure())
        except OSError:
            log.exception("Tray unavailable")
            return False

    def start(self, minimized):
        if minimized:
            self.minimize()
        else:
            self.window.deiconify()

    def minimize(self):
        if self.available():
            self.hidden = True
            self.window.withdraw()
        elif self.window.state() != "iconic":
            self.hidden = False
            self.window.iconify()

    def restore(self):
        maximized = self.maximized
        self.hidden = False
        self.window.deiconify()
        if maximized:
            self.window.state("zoomed")
        self.window.lift()
        self.window.focus_force()

    def refresh(self):
        if not self.available() and self.hidden:
            self.restore()

    def close(self):
        if self.config.get("general.close_to_tray") and self.available():
            self.hidden = True
            self.window.withdraw()
        else:
            self.quit_app()
