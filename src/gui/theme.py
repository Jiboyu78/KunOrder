"""A small Tk/ttk theme. User-facing controls remain focusable ttk widgets."""

import math
import sys
import tkinter as tk
from tkinter import ttk

from src.utils.helpers import resource

BG = "#f3f6fa"
WHITE = "#ffffff"
INK = "#142e40"
MUTED = "#597084"
RULE = "#e3eaf0"
NAV = "#112b3b"
TEAL = "#08796d"
MINT = "#e0f6f0"
RED = "#b4413c"


class Theme:
    def __init__(self, window):
        self.window = window
        screen = min(window.winfo_screenheight() / 700, window.winfo_screenwidth() / 980)
        factor = window.winfo_fpixels("1i") / 96 if sys.platform == "win32" else 1
        self.scale = min(2, max(0.8, min(screen, factor)))
        self.family = {"win32": "Microsoft YaHei UI", "darwin": "PingFang SC"}.get(
            sys.platform, "sans-serif"
        )
        self.images = {}
        self.style = ttk.Style(window)
        self.style.theme_use("clam")
        self._button("Primary", TEAL, "#05685e", WHITE)
        self._button("Accent", TEAL, "#05685e", WHITE, surface=MINT)
        self._button("Save", TEAL, "#05685e", WHITE, surface=BG)
        self._button("Plain", WHITE, "#e4f4f0", TEAL, surface=BG)
        self._button("Soft", "#edf4f7", "#e1efef", TEAL)
        self._button("Link", WHITE, MINT, TEAL, pad=7)
        self._button("Nav", NAV, "#1c4050", "#bbccd6", nav=True)
        self._button("Current", "#18605f", "#176864", WHITE, nav=True)
        self.style.configure(
            "TCheckbutton",
            background=WHITE,
            foreground=INK,
            font=self.font(14),
            padding=(0, self.px(4)),
            indicatorsize=self.px(16),
        )
        self.style.map(
            "TCheckbutton",
            background=[("active", WHITE)],
            foreground=[("disabled", MUTED)],
            indicatorbackground=[("selected", TEAL)],
            indicatorforeground=[("selected", WHITE)],
        )
        self.style.configure(
            "TEntry",
            padding=self.px(7),
            bordercolor=RULE,
            lightcolor=RULE,
            darkcolor=RULE,
            fieldbackground=WHITE,
            foreground=INK,
        )
        self.style.map("TEntry", bordercolor=[("focus", TEAL)])
        self.style.configure(
            "TProgressbar",
            background=TEAL,
            troughcolor=RULE,
            borderwidth=0,
            lightcolor=TEAL,
            darkcolor=TEAL,
            thickness=self.px(6),
        )
        self.style.configure(
            "Treeview",
            font=self.font(13),
            foreground=INK,
            background=WHITE,
            fieldbackground=WHITE,
            rowheight=self.px(32),
            borderwidth=0,
        )
        self.style.map("Treeview", background=[("selected", MINT)], foreground=[("selected", TEAL)])
        self.style.configure(
            "Treeview.Heading",
            font=self.font(13, True),
            background=BG,
            foreground=MUTED,
            padding=self.px(6),
            relief="flat",
        )
        self.style.configure(
            "Vertical.TScrollbar", arrowsize=self.px(12), background=RULE, troughcolor=WHITE, borderwidth=0
        )
        self.style.configure(
            "Horizontal.TScrollbar",
            arrowsize=self.px(12),
            background=RULE,
            troughcolor=WHITE,
            borderwidth=0,
        )

    def px(self, value):
        return round(value * self.scale)

    def font(self, size=14, bold=False):
        return self.family, -self.px(size), "bold" if bold else "normal"

    def image(self, name):
        if name not in self.images:
            factor = 2 if self.scale >= 1.45 else 1
            path = resource(f"resources/{factor}x/{name}.png")
            image = tk.PhotoImage(master=self.window, file=str(path))
            if factor == 2 and self.scale < 1.9:
                image = image.zoom(3).subsample(4)
            elif self.scale < 0.97 and name == "hero":
                image = image.zoom(4).subsample(5)
            self.images[name] = image
        return self.images[name]

    def _rounded(self, color, radius, surface):
        # Nine-slice button background, including anti-aliased corners on the parent color.
        size = 2 * radius + 1
        pic = tk.PhotoImage(master=self.window, width=size, height=size)
        outer = bytes.fromhex(surface[1:])
        inner = bytes.fromhex(color[1:])
        for y in range(size):
            row = []
            for x in range(size):
                alpha = min(1, max(0, radius + 0.5 - math.hypot(x - radius, y - radius)))
                rgb = bytes(round(a + alpha * (b - a)) for a, b in zip(outer, inner))
                row.append("#" + rgb.hex())
            pic.put("{" + " ".join(row) + "}", to=(0, y))
        self.images[str(pic)] = pic
        return pic

    def _button(self, name, bg, hover, fg, nav=False, pad=15, surface=WHITE):
        if nav:
            surface = NAV
        radius = self.px(8)
        element = name + ".surface"
        key = name + ".TButton"
        self.style.element_create(
            element,
            "image",
            self._rounded(bg, radius, surface),
            ("disabled", self._rounded("#e2eaed", radius, surface)),
            ("pressed", self._rounded(hover, radius, surface)),
            ("active", self._rounded(hover, radius, surface)),
            border=radius,
            padding=0,
            sticky="nsew",
        )
        self.style.layout(
            key,
            [
                (
                    element,
                    {
                        "sticky": "nsew",
                        "children": [
                            (
                                "Button.padding",
                                {
                                    "sticky": "nsew",
                                    "children": [
                                        (
                                            "Button.focus",
                                            {
                                                "sticky": "nsew",
                                                "children": [("Button.label", {"sticky": "nsew"})],
                                            },
                                        )
                                    ],
                                },
                            )
                        ],
                    },
                )
            ],
        )
        self.style.configure(
            key,
            foreground=fg,
            font=self.font(15 if nav else 14, name != "Nav"),
            anchor="w" if nav else "center",
            width=0,
            focusthickness=1,
            focuscolor="#42bda6",
            padding=(self.px(pad), self.px(11 if nav else 8)),
        )
        self.style.map(key, foreground=[("disabled", MUTED)])

    def label(self, parent, text="", size=14, bold=False, color=INK, **kw):
        return tk.Label(
            parent,
            text=text,
            bg=parent["background"],
            fg=color,
            font=self.font(size, bold),
            bd=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            **kw,
        )

    def button(self, parent, text, command, kind="Primary", icon=None):
        if kind == "Primary":
            kind = {MINT: "Accent", BG: "Save"}.get(parent["background"], kind)
        image = self.image(icon) if icon else ""
        return ttk.Button(
            parent,
            text=("  " if icon else "") + text,
            image=image,
            compound="left",
            command=command,
            style=kind + ".TButton",
            cursor="hand2",
            takefocus=True,
        )

    def card(self, parent, color=WHITE, pad=22):
        frame = tk.Frame(parent, bg=color, padx=self.px(pad), pady=self.px(pad))
        return frame

    def entry(self, parent, variable, width=16):
        return ttk.Entry(parent, textvariable=variable, width=width, font=self.font())

    def line(self, parent, pady=0):
        tk.Frame(parent, height=1, bg=RULE).pack(fill="x", pady=self.px(pady))


def scrollable(widget, horizontal=False):
    """Only allocate space for scrollbars on axes that actually overflow."""
    box = widget.master
    box.columnconfigure(0, weight=1)
    box.rowconfigure(0, weight=1)
    widget.grid(row=0, column=0, sticky="nsew")

    def attach(axis, row, column, orient):
        bar = ttk.Scrollbar(box, command=getattr(widget, axis + "view"), orient=orient)
        bar.grid(row=row, column=column, sticky="nsew")

        def show(first, last):
            if float(first) <= 0 and float(last) >= 1:
                bar.grid_remove()
            else:
                bar.grid()
                bar.set(first, last)

        widget.configure(**{axis + "scrollcommand": show})

    attach("y", 0, 1, "vertical")
    if horizontal:
        attach("x", 1, 0, "horizontal")
