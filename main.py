"""
main.py
-------
Ransomware Behavior Detection Simulator - the single Tkinter dashboard.

Run the application with:

    python main.py

The dashboard connects the three small modules of the project:

    simulator.py  writes harmless "ransomware-like" activity into test_files/
    monitor.py    Watchdog reports every file event that happens in test_files/
    detector.py   counts Modified events in a rolling 5-second window and
                  raises an alert when 10 or more happen inside the window

The test_files/ folder is created fresh with 5 dummy files when the app
starts, and it is deleted again when the app is closed.  The "Open Test
Folder" button opens that real folder in Windows Explorer.

Tkinter widgets may only be changed from the main thread.  Watchdog and the
simulator thread therefore never touch the GUI directly: they put messages
into a queue.Queue, and the main thread reads that queue every 100 ms.
"""

import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk

from detector import ALERT_THRESHOLD, WINDOW_SECONDS, ModificationDetector
from monitor import FolderMonitor
from simulator import remove_test_folder, reset_test_folder, simulate_ransomware

# ---------------------------------------------------------------------------
# Small settings
# ---------------------------------------------------------------------------

POLL_INTERVAL_MS = 100     # how often the GUI reads the event queue (milliseconds)
MAX_LOG_ROWS = 500         # older rows are removed from the table after this limit
RESET_SETTLE_MS = 400      # short wait so Watchdog can deliver reset events
FONT = "Segoe UI"          # normal interface font (Windows default)
MONO_FONT = "Consolas"     # fixed-width font for the activity log

# Dark cybersecurity colour palette
COLORS = {
    "bg": "#0B1220",
    "panel": "#111A2E",
    "log_bg": "#0D1526",
    "border": "#1E2A44",
    "text": "#E6EDF3",
    "muted": "#8B98B8",
    "accent": "#22D3EE",
    "green": "#22C55E",
    "green_text": "#4ADE80",
    "green_bg": "#0F2A22",
    "amber": "#F59E0B",
    "red": "#EF4444",
    "red_text": "#F87171",
    "red_bg": "#3A1218",
    "blue": "#3B82F6",
    "blue_text": "#93C5FD",
    "blue_bg": "#12203A",
}

# Colours of the alert banner for the three message kinds: info, ok, alert
BANNER_STYLES = {
    "info": {"bar": "#3B82F6", "bg": "#12203A", "title": "#93C5FD"},
    "ok": {"bar": "#22C55E", "bg": "#0F2A22", "title": "#86EFAC"},
    "alert": {"bar": "#EF4444", "bg": "#2B1218", "title": "#FCA5A5"},
}

# Colours of the rows in the live activity log
EVENT_COLORS = {
    "Created": "#4ADE80",
    "Modified": "#38BDF8",
    "Deleted": "#F87171",
    "Renamed": "#FBBF24",
}

# Colours of the "current security status" pill
STATUS_STYLES = {
    "NORMAL": {"bg": "#0F2A22", "fg": "#4ADE80"},
    "SUSPICIOUS": {"bg": "#4A1218", "fg": "#FCA5A5"},
    "NOT MONITORING": {"bg": "#1B2438", "fg": "#8B98B8"},
}


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------

def enable_dpi_awareness():
    """Ask Windows to draw the window sharply on scaled displays.

    Without this, Windows stretches the window on a 125 % or 150 % display
    and everything looks slightly blurry.  On other systems, or older
    Windows versions, this function simply does nothing.
    """
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def get_work_area(root):
    """Return (left, top, right, bottom) of the desktop without the taskbar."""
    try:
        import ctypes
        from ctypes import wintypes
        rectangle = wintypes.RECT()
        # 0x0030 is the SPI_GETWORKAREA constant of the Windows API.
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rectangle), 0)
        if rectangle.right > rectangle.left and rectangle.bottom > rectangle.top:
            return rectangle.left, rectangle.top, rectangle.right, rectangle.bottom
    except Exception:
        pass
    # Fallback: use the whole screen.
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def get_base_folder():
    """Return the folder that holds test_files/ and logs/.

    When running from source code this is the folder of main.py.
    When running as a PyInstaller .exe this is the folder containing the
    .exe (sys.executable), because __file__ would point into PyInstaller's
    temporary extraction folder.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def open_folder_in_file_manager(folder):
    """Open a folder in the operating system's normal file manager.

    On Windows this is the familiar File Explorer window.  The function is
    separated from the button handler so it is easy to replace in tests.
    """
    folder = os.path.abspath(folder)
    if sys.platform == "win32":
        os.startfile(folder)  # opens the folder in Windows File Explorer
    elif sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])


# ---------------------------------------------------------------------------
# The application
# ---------------------------------------------------------------------------

class SimulatorApp:
    """The single dashboard window of the simulator."""

    def __init__(self, root):
        self.root = root

        # Scale factor of the display: 1.0 at 100 %, 1.25 at 125 %, ...
        # Fonts in points scale automatically; self.px() scales pixel values.
        self.scale = self.root.winfo_fpixels("1i") / 96.0

        # Folders used by the application (all inside the project folder).
        # test_files/ is created fresh on every start, so the demo always
        # begins with the same 5 harmless dummy files.
        self.base_folder = get_base_folder()
        self.test_folder = os.path.join(self.base_folder, "test_files")
        self.logs_folder = os.path.join(self.base_folder, "logs")
        os.makedirs(self.logs_folder, exist_ok=True)
        reset_test_folder(self.test_folder)

        # Core objects
        self.detector = ModificationDetector(ALERT_THRESHOLD, WINDOW_SECONDS)
        self.event_queue = queue.Queue()
        self.monitor = FolderMonitor(self.test_folder, self.on_file_event)
        self.simulation_stop = threading.Event()
        self.simulation_thread = None

        # State of the dashboard
        self.monitoring = False
        self.simulation_running = False
        self.resetting = False
        self.ignore_events = False

        self.modified_count = 0
        self.suspicious_count = 0
        self.security_status = "NOT MONITORING"
        self.meter_value = -1
        self.log_row_count = 0

        # JSON log of the current monitoring session
        self.log_data = None
        self.log_file_path = None
        self.current_alert_record = None
        self.closing = False
        self._poll_job = None

        self._setup_window()
        self._setup_styles()
        self._build_layout()
        self._update_buttons()
        self._update_window_meter(0)
        self._set_header_pill(False)
        self._set_security_status("NOT MONITORING")
        self._show_banner(
            "info",
            "Monitoring is stopped",
            "A fresh test_files folder with 5 dummy files was created next to the app and is deleted "
            "again when you close it. Click Start Monitoring to watch it, then click Simulate "
            "Ransomware. The detector raises an alert when " + str(self.detector.threshold)
            + " or more file modifications happen within "
            + str(int(self.detector.window_seconds)) + " seconds.",
        )

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._poll_job = self.root.after(POLL_INTERVAL_MS, self._poll_queue)

    # ------------------------------------------------------------------
    # Window and style setup
    # ------------------------------------------------------------------

    def px(self, value):
        """Convert a pixel value designed for 100 % scaling to this display."""
        return int(round(value * self.scale))

    def _setup_window(self):
        self.root.title("Ransomware Behavior Detection Simulator")
        self.root.configure(bg=COLORS["bg"])

        # Size the window for this display and centre it in the work area.
        left, top, right, bottom = get_work_area(self.root)
        area_width = right - left
        area_height = bottom - top
        width = min(self.px(1180), area_width - self.px(20))
        height = min(self.px(760), area_height - self.px(50))  # room for title bar
        x = left + max(0, (area_width - width) // 2)
        y = top + max(0, (area_height - height - self.px(40)) // 2)
        self.root.geometry(str(width) + "x" + str(height) + "+" + str(x) + "+" + str(y))
        self.root.minsize(self.px(1000), self.px(700))

    def _setup_styles(self):
        """Configure the ttk widgets (buttons, table, progress bar, scrollbar)."""
        style = ttk.Style(self.root)
        style.theme_use("clam")  # "clam" allows us to change colours freely

        # --- Buttons -----------------------------------------------------
        button_colors = {
            "Start": {"bg": "#16A34A", "hover": "#22C55E", "pressed": "#15803D", "fg": "#FFFFFF"},
            "Stop": {"bg": "#B91C1C", "hover": "#DC2626", "pressed": "#991B1B", "fg": "#FFFFFF"},
            "Simulate": {"bg": "#F59E0B", "hover": "#FBBF24", "pressed": "#D97706", "fg": "#111827"},
            "Reset": {"bg": "#334155", "hover": "#475569", "pressed": "#1E293B", "fg": "#E2E8F0"},
            "Open": {"bg": "#1D4ED8", "hover": "#2563EB", "pressed": "#1E40AF", "fg": "#FFFFFF"},
        }
        for name, colors in button_colors.items():
            style_name = name + ".TButton"
            style.configure(
                style_name,
                background=colors["bg"],
                foreground=colors["fg"],
                font=(FONT, 10, "bold"),
                borderwidth=0,
                focuscolor=colors["bg"],
                focusthickness=0,
                relief="flat",
                padding=(self.px(16), self.px(10)),
                lightcolor=colors["bg"],
                darkcolor=colors["bg"],
            )
            style.map(
                style_name,
                background=[
                    ("disabled", "#1B2438"),
                    ("pressed", colors["pressed"]),
                    ("active", colors["hover"]),
                ],
                foreground=[("disabled", "#55617A")],
                lightcolor=[
                    ("disabled", "#1B2438"),
                    ("pressed", colors["pressed"]),
                    ("active", colors["hover"]),
                ],
                darkcolor=[
                    ("disabled", "#1B2438"),
                    ("pressed", colors["pressed"]),
                    ("active", colors["hover"]),
                ],
                focuscolor=[("pressed", colors["pressed"]), ("active", colors["hover"])],
            )

        # --- Rolling window progress bar ---------------------------------
        for name, color in (("Normal", COLORS["green"]), ("Alert", COLORS["red"])):
            style.configure(
                name + ".Horizontal.TProgressbar",
                troughcolor=COLORS["log_bg"],
                background=color,
                bordercolor=COLORS["log_bg"],
                lightcolor=color,
                darkcolor=color,
                thickness=self.px(8),
            )

        # --- Live activity log (Treeview) --------------------------------
        style.configure(
            "Log.Treeview",
            background=COLORS["log_bg"],
            fieldbackground=COLORS["log_bg"],
            foreground=COLORS["text"],
            font=(MONO_FONT, 10),
            rowheight=self.px(27),
            borderwidth=0,
            relief="flat",
        )
        style.map(
            "Log.Treeview",
            background=[("selected", "#1E3A5F")],
            foreground=[("selected", "#FFFFFF")],
        )
        style.configure(
            "Log.Treeview.Heading",
            background="#16213A",
            foreground=COLORS["muted"],
            font=(FONT, 9, "bold"),
            borderwidth=0,
            relief="flat",
            padding=(self.px(8), self.px(7)),
        )
        style.map("Log.Treeview.Heading", background=[("active", "#16213A")])
        # This layout removes the light default border around the table.
        style.layout("Log.Treeview", [("Log.Treeview.treearea", {"sticky": "nswe"})])

        # --- Scrollbar ----------------------------------------------------
        style.configure(
            "Dark.Vertical.TScrollbar",
            background="#24324F",
            troughcolor=COLORS["log_bg"],
            bordercolor=COLORS["log_bg"],
            arrowcolor=COLORS["muted"],
            arrowsize=self.px(11),
            borderwidth=0,
            relief="flat",
            lightcolor="#24324F",
            darkcolor="#24324F",
        )
        style.map("Dark.Vertical.TScrollbar", background=[("active", "#33456B")])

    # ------------------------------------------------------------------
    # Building the layout
    # ------------------------------------------------------------------

    def _build_layout(self):
        outer = tk.Frame(self.root, bg=COLORS["bg"])
        outer.pack(fill="both", expand=True, padx=self.px(22), pady=self.px(16))
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(4, weight=1)  # the live log takes the free space

        self._build_header(outer)   # row 0
        self._build_buttons(outer)  # row 1
        self._build_cards(outer)    # row 2
        self._build_banner(outer)   # row 3
        self._build_log(outer)      # row 4
        self._build_footer(outer)   # row 5

    def _build_header(self, parent):
        header = tk.Frame(parent, bg=COLORS["bg"])
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_box = tk.Frame(header, bg=COLORS["bg"])
        title_box.grid(row=0, column=0, sticky="w")
        tk.Label(
            title_box, text="Ransomware Behavior Detection Simulator",
            bg=COLORS["bg"], fg=COLORS["text"], font=(FONT, 21, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="Watches one test folder and raises an alert when 10 or more file modifications happen within 5 seconds.",
            bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 10),
        ).pack(anchor="w", pady=(self.px(2), 0))

        # The pill on the right shows whether the monitor is running.
        self.header_pill = tk.Label(
            header, text="●  STOPPED", bg="#1B2438", fg=COLORS["muted"],
            font=(FONT, 10, "bold"), padx=self.px(14), pady=self.px(7),
        )
        self.header_pill.grid(row=0, column=1, sticky="e")

    def _build_buttons(self, parent):
        bar = tk.Frame(parent, bg=COLORS["bg"])
        bar.grid(row=1, column=0, sticky="ew", pady=(self.px(14), self.px(14)))

        self.start_button = ttk.Button(
            bar, text="▶  Start Monitoring", style="Start.TButton",
            command=self.on_start, cursor="hand2",
        )
        self.stop_button = ttk.Button(
            bar, text="■  Stop Monitoring", style="Stop.TButton",
            command=self.on_stop, cursor="hand2",
        )
        self.simulate_button = ttk.Button(
            bar, text="⚡  Simulate Ransomware", style="Simulate.TButton",
            command=self.on_simulate, cursor="hand2",
        )
        self.reset_button = ttk.Button(
            bar, text="↺  Reset Test Folder", style="Reset.TButton",
            command=self.on_reset, cursor="hand2",
        )
        self.open_button = ttk.Button(
            bar, text="📂  Open Test Folder", style="Open.TButton",
            command=self.on_open_folder, cursor="hand2",
        )

        buttons = [
            self.start_button, self.stop_button, self.simulate_button,
            self.reset_button, self.open_button,
        ]
        for column, button in enumerate(buttons):
            button.grid(row=0, column=column, sticky="w", padx=(0, self.px(10)))

    def _make_card(self, parent, column):
        """Create one statistic card and return the frame inside it."""
        card = tk.Frame(
            parent, bg=COLORS["panel"],
            highlightbackground=COLORS["border"], highlightthickness=1,
        )
        left_pad = 0 if column == 0 else self.px(6)
        right_pad = 0 if column == 3 else self.px(6)
        card.grid(row=0, column=column, sticky="nsew", padx=(left_pad, right_pad))
        body = tk.Frame(card, bg=COLORS["panel"])
        body.pack(fill="both", expand=True, padx=self.px(16), pady=self.px(12))
        return body

    def _card_title(self, parent, text):
        tk.Label(
            parent, text=text, bg=COLORS["panel"], fg=COLORS["muted"],
            font=(FONT, 9, "bold"),
        ).pack(anchor="w")

    def _card_caption(self, parent, text):
        tk.Label(
            parent, text=text, bg=COLORS["panel"], fg=COLORS["muted"],
            font=(FONT, 9),
        ).pack(anchor="w", pady=(self.px(2), 0))

    def _build_cards(self, parent):
        row = tk.Frame(parent, bg=COLORS["bg"])
        row.grid(row=2, column=0, sticky="ew")
        for column in range(4):
            row.grid_columnconfigure(column, weight=1, uniform="cards")

        # Card 1: how many "Modified" events have been seen in this session
        body = self._make_card(row, 0)
        self._card_title(body, "FILE MODIFICATIONS")
        self.modified_value = tk.Label(
            body, text="0", bg=COLORS["panel"], fg=COLORS["accent"],
            font=(FONT, 26, "bold"),
        )
        self.modified_value.pack(anchor="w", pady=(self.px(2), 0))
        self._card_caption(body, "Modified events detected")

        # Card 2: how many alerts (suspicious bursts) have been raised
        body = self._make_card(row, 1)
        self._card_title(body, "SUSPICIOUS EVENTS")
        self.suspicious_value = tk.Label(
            body, text="0", bg=COLORS["panel"], fg=COLORS["amber"],
            font=(FONT, 26, "bold"),
        )
        self.suspicious_value.pack(anchor="w", pady=(self.px(2), 0))
        self._card_caption(body, "Alerts raised (bursts of 10+ in 5 s)")

        # Card 3: the current security status
        body = self._make_card(row, 2)
        self._card_title(body, "SECURITY STATUS")
        self.status_value = tk.Label(
            body, text="NOT MONITORING", bg="#1B2438", fg=COLORS["muted"],
            font=(FONT, 12, "bold"), padx=self.px(12), pady=self.px(4),
        )
        self.status_value.pack(anchor="w", pady=(self.px(9), self.px(6)))
        self._card_caption(body, "Current security status")

        # Card 4: the detection rule with a live view of the rolling window
        body = self._make_card(row, 3)
        self._card_title(body, "DETECTION RULE")
        tk.Label(
            body, text="10 mods in 5 seconds",
            bg=COLORS["panel"], fg=COLORS["text"], font=(FONT, 15, "bold"),
        ).pack(anchor="w", pady=(self.px(8), 0))
        self.window_label = tk.Label(
            body, text="In last 5 s: 0 / 10 modifications",
            bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9),
        )
        self.window_label.pack(anchor="w", pady=(self.px(4), self.px(5)))
        self.window_bar = ttk.Progressbar(
            body, style="Normal.Horizontal.TProgressbar",
            maximum=ALERT_THRESHOLD, value=0, mode="determinate",
        )
        self.window_bar.pack(fill="x", anchor="w")

    def _build_banner(self, parent):
        # The banner is recoloured by _show_banner().
        self.banner = tk.Frame(parent, bg=COLORS["blue_bg"])
        self.banner.grid(row=3, column=0, sticky="ew", pady=(self.px(4), self.px(12)))
        self.banner.grid_columnconfigure(0, minsize=self.px(6))
        self.banner.grid_columnconfigure(1, weight=1)

        self.banner_bar = tk.Frame(self.banner, bg=COLORS["blue"])
        self.banner_bar.grid(row=0, column=0, sticky="ns")

        self.banner_text_frame = tk.Frame(self.banner, bg=COLORS["blue_bg"])
        self.banner_text_frame.grid(
            row=0, column=1, sticky="ew",
            padx=self.px(16), pady=self.px(11),
        )
        self.banner_text_frame.grid_columnconfigure(0, weight=1)

        self.banner_title = tk.Label(
            self.banner_text_frame, text="", bg=COLORS["blue_bg"],
            fg=COLORS["blue_text"], font=(FONT, 11, "bold"),
            anchor="w", justify="left",
        )
        self.banner_title.grid(row=0, column=0, sticky="w")

        self.banner_message = tk.Label(
            self.banner_text_frame, text="", bg=COLORS["blue_bg"],
            fg="#CBD5E1", font=(FONT, 10),
            anchor="w", justify="left",
        )
        self.banner_message.grid(row=1, column=0, sticky="w", pady=(self.px(3), 0))

        # Make the text wrap nicely when the window is resized.
        self.banner.bind("<Configure>", self._resize_banner_text)

    def _resize_banner_text(self, event):
        wrap_width = max(self.px(200), event.width - self.px(50))
        self.banner_title.config(wraplength=wrap_width)
        self.banner_message.config(wraplength=wrap_width)

    def _build_log(self, parent):
        panel = tk.Frame(
            parent, bg=COLORS["panel"],
            highlightbackground=COLORS["border"], highlightthickness=1,
        )
        panel.grid(row=4, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        header = tk.Frame(panel, bg=COLORS["panel"])
        header.grid(
            row=0, column=0, columnspan=2, sticky="ew",
            padx=self.px(16), pady=(self.px(11), self.px(8)),
        )
        header.grid_columnconfigure(0, weight=1)
        tk.Label(
            header, text="LIVE FILE ACTIVITY LOG", bg=COLORS["panel"],
            fg=COLORS["text"], font=(FONT, 10, "bold"),
        ).grid(row=0, column=0, sticky="w")
        self.log_summary = tk.Label(
            header, text="Newest events first  •  0 events", bg=COLORS["panel"],
            fg=COLORS["muted"], font=(FONT, 9),
        )
        self.log_summary.grid(row=0, column=1, sticky="e")

        self.log_tree = ttk.Treeview(
            panel, columns=("time", "event", "file"), show="headings",
            style="Log.Treeview", selectmode="browse",
        )
        self.log_tree.heading("time", text="  TIME", anchor="w")
        self.log_tree.heading("event", text="  EVENT", anchor="w")
        self.log_tree.heading("file", text="  FILE", anchor="w")
        self.log_tree.column("time", width=self.px(110), minwidth=self.px(90), stretch=False, anchor="w")
        self.log_tree.column("event", width=self.px(120), minwidth=self.px(100), stretch=False, anchor="w")
        self.log_tree.column("file", width=self.px(600), minwidth=self.px(200), stretch=True, anchor="w")
        self.log_tree.grid(row=1, column=0, sticky="nsew", padx=(self.px(8), 0), pady=(0, self.px(8)))

        # Each event type gets its own row colour.
        for event_type, color in EVENT_COLORS.items():
            self.log_tree.tag_configure(event_type, foreground=color, background=COLORS["log_bg"])

        # Friendly message that floats over the table while it is empty.
        self.log_placeholder = tk.Label(
            self.log_tree, text="No file activity yet.\nStart monitoring to see file events here.",
            bg=COLORS["log_bg"], fg="#55617A", font=(FONT, 10), justify="center",
        )
        self.log_placeholder.place(relx=0.5, rely=0.55, anchor="center")

        scrollbar = ttk.Scrollbar(
            panel, orient="vertical", command=self.log_tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        scrollbar.grid(row=1, column=1, sticky="ns", padx=(0, self.px(6)), pady=(0, self.px(8)))
        self.log_tree.configure(yscrollcommand=scrollbar.set)

    def _build_footer(self, parent):
        footer = tk.Frame(parent, bg=COLORS["bg"])
        footer.grid(row=5, column=0, sticky="ew", pady=(self.px(9), 0))
        footer.grid_columnconfigure(0, weight=1)

        tk.Label(
            footer, text="Test folder (removed on exit):  " + self.test_folder, bg=COLORS["bg"],
            fg=COLORS["muted"], font=(FONT, 9),
        ).grid(row=0, column=0, sticky="w")
        self.logfile_label = tk.Label(
            footer, text="Log file:  — (start monitoring to create a log)",
            bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 9),
        )
        self.logfile_label.grid(row=0, column=1, sticky="e")

    # ------------------------------------------------------------------
    # Small GUI update helpers
    # ------------------------------------------------------------------

    def _set_header_pill(self, monitoring):
        if monitoring:
            self.header_pill.config(text="●  MONITORING", bg=COLORS["green_bg"], fg=COLORS["green_text"])
        else:
            self.header_pill.config(text="●  STOPPED", bg="#1B2438", fg=COLORS["muted"])

    def _set_security_status(self, status):
        self.security_status = status
        style = STATUS_STYLES[status]
        self.status_value.config(text=status, bg=style["bg"], fg=style["fg"])

    def _update_window_meter(self, count):
        """Show how full the rolling 5-second window currently is."""
        if count == self.meter_value:
            return  # nothing changed, no need to redraw
        self.meter_value = count

        threshold = self.detector.threshold
        if count >= threshold:
            self.window_bar.config(value=threshold, style="Alert.Horizontal.TProgressbar")
            self.window_label.config(text="In last 5 s: " + str(count) + " / " + str(threshold) + " modifications", fg=COLORS["red_text"])
        else:
            self.window_bar.config(value=count, style="Normal.Horizontal.TProgressbar")
            self.window_label.config(text="In last 5 s: " + str(count) + " / " + str(threshold) + " modifications", fg=COLORS["muted"])

    def _show_banner(self, kind, title, message):
        """Show a message in the alert banner (kind = 'info', 'ok' or 'alert')."""
        style = BANNER_STYLES[kind]
        self.banner.config(bg=style["bg"])
        self.banner_bar.config(bg=style["bar"])
        self.banner_text_frame.config(bg=style["bg"])
        self.banner_title.config(text=title, bg=style["bg"], fg=style["title"])
        self.banner_message.config(text=message, bg=style["bg"])

    def _update_buttons(self):
        busy = self.simulation_running or self.resetting
        self.start_button.config(state="disabled" if (self.monitoring or busy) else "normal")
        self.stop_button.config(state="normal" if self.monitoring else "disabled")
        self.simulate_button.config(state="disabled" if busy else "normal")
        self.reset_button.config(state="disabled" if busy else "normal")
        # Opening the folder is always allowed, except while it is being reset.
        self.open_button.config(state="disabled" if self.resetting else "normal")

    def _alert_text(self, count):
        """The explanation shown when a suspicious burst is detected."""
        return (
            "Suspicious activity detected because " + str(count) + " file modifications occurred within "
            + str(int(self.detector.window_seconds)) + " seconds. This is significantly higher than the configured "
            "threshold of " + str(self.detector.threshold) + " modifications. Ransomware often changes many files in a "
            "short time, but legitimate software (backups, sync tools, installers) can do this too - so this is a "
            "basic demonstration, not a complete antivirus."
        )

    # ------------------------------------------------------------------
    # Live activity log and JSON log file
    # ------------------------------------------------------------------

    def _set_log_placeholder(self, text):
        """Show (or update) the message that is visible while the log is empty."""
        self.log_placeholder.config(text=text)
        self.log_placeholder.place(relx=0.5, rely=0.55, anchor="center")

    def _clear_log(self):
        for item in self.log_tree.get_children():
            self.log_tree.delete(item)
        self.log_row_count = 0
        self.log_summary.config(text="Newest events first  •  0 events")
        self._set_log_placeholder("No file activity yet.\nStart monitoring to see file events here.")

    def _add_log_row(self, time_text, event_type, file_name):
        # Newest events are inserted at the top, so the latest activity is
        # always visible without scrolling.
        self.log_placeholder.place_forget()
        self.log_row_count += 1
        self.log_tree.insert(
            "", 0,
            values=("  " + time_text, "  " + event_type, "  " + file_name),
            tags=(event_type,),
        )
        # Keep the table small so the GUI stays fast during long bursts.
        children = self.log_tree.get_children()
        if len(children) > MAX_LOG_ROWS:
            for item in children[MAX_LOG_ROWS:]:
                self.log_tree.delete(item)
        self.log_summary.config(text="Newest events first  •  " + str(len(self.log_data["events"])) + " events")

    def _start_new_log_file(self):
        """Create a fresh JSON log for the monitoring session that starts now."""
        time_stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        self.log_file_path = os.path.join(self.logs_folder, "activity_" + time_stamp + ".json")
        self.log_data = {
            "session_started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "session_ended": None,
            "detection_rule": {
                "alert_threshold_modifications": self.detector.threshold,
                "window_seconds": self.detector.window_seconds,
            },
            "events": [],
            "alerts": [],
        }
        self.current_alert_record = None
        self._save_log()
        relative_path = os.path.relpath(self.log_file_path, self.base_folder).replace("\\", "/")
        self.logfile_label.config(text="Log file:  " + relative_path)

    def _save_log(self):
        """Write the current session log to disk as a JSON file."""
        if self.log_data is None or self.log_file_path is None:
            return
        try:
            with open(self.log_file_path, "w", encoding="utf-8") as file:
                json.dump(self.log_data, file, indent=2, ensure_ascii=False)
        except OSError as error:
            print("Could not save the log file:", error)

    # ------------------------------------------------------------------
    # Events coming from Watchdog and from the simulator thread
    # ------------------------------------------------------------------

    def on_file_event(self, event_type, file_name, time_stamp):
        """Callback used by monitor.py.  Runs on Watchdog's background thread!

        It only puts the event into the queue; the GUI thread handles it in
        _poll_queue().  This keeps Tkinter safe and responsive.
        """
        self.event_queue.put(("file_event", (event_type, file_name, time_stamp)))

    def _run_simulation(self):
        """Runs on a background thread so the dashboard stays responsive."""
        try:
            simulate_ransomware(self.test_folder, should_stop=self.simulation_stop.is_set)
        except Exception as error:
            self.event_queue.put(("simulation_error", str(error)))
            return
        self.event_queue.put(("simulation_finished", None))

    def _poll_queue(self):
        """Main-thread loop: runs every 100 ms, handles events, updates the UI."""
        if self.closing:
            return
        handled_event = False
        while True:
            try:
                kind, data = self.event_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "file_event":
                self._handle_file_event(*data)
                handled_event = True
            elif kind == "simulation_finished":
                self.simulation_running = False
                self._update_buttons()
            elif kind == "simulation_error":
                self.simulation_running = False
                self._update_buttons()
                self._show_banner("alert", "Simulation error", str(data))

        if handled_event:
            self._save_log()

        # Let the detector remove timestamps that have left the 5-second
        # window.  This also happens when no new file event arrives.
        if self.monitoring:
            window_count = self.detector.current_count(time.time())
            self._update_window_meter(window_count)
            if self.detector.alert_active:
                if self.security_status != "SUSPICIOUS":
                    self._set_security_status("SUSPICIOUS")
            elif self.security_status == "SUSPICIOUS":
                # The burst is over: fewer than 10 modifications are left in
                # the window, so the detector has re-armed and status is normal.
                self._set_security_status("NORMAL")

        self._poll_job = self.root.after(POLL_INTERVAL_MS, self._poll_queue)

    def _handle_file_event(self, event_type, file_name, time_stamp):
        """Update the log, the counters and the detector for one file event."""
        if self.ignore_events or not self.monitoring:
            return

        time_text = time.strftime("%H:%M:%S", time.localtime(time_stamp))

        # 1. Every event type goes into the JSON log and the live table.
        self.log_data["events"].append({"time": time_text, "event": event_type, "file": file_name})
        self._add_log_row(time_text, event_type, file_name)

        # 2. Only "Modified" events feed the detection rule.
        if event_type != "Modified":
            return

        self.modified_count += 1
        self.modified_value.config(text=str(self.modified_count))

        alert_triggered, _window_count = self.detector.record_modification(time_stamp)
        if alert_triggered:
            # A new suspicious burst has started: remember it in the log.
            self.suspicious_count += 1
            self.suspicious_value.config(text=str(self.suspicious_count))
            self.current_alert_record = {
                "time": time_text,
                "count_at_trigger": self.detector.peak_count,
                "modifications_in_window": self.detector.peak_count,
                "threshold": self.detector.threshold,
                "window_seconds": self.detector.window_seconds,
                "message": self._alert_text(self.detector.peak_count),
            }
            self.log_data["alerts"].append(self.current_alert_record)

        if self.detector.alert_active:
            # The burst is still going on.  Update the alert with the busiest
            # count of the window (for example 40 instead of 10).
            peak = self.detector.peak_count
            if self.current_alert_record is not None:
                self.current_alert_record["modifications_in_window"] = peak
                self.current_alert_record["message"] = self._alert_text(peak)
            self._show_banner("alert", "⚠ Suspicious activity detected", self._alert_text(peak))
            if self.security_status != "SUSPICIOUS":
                self._set_security_status("SUSPICIOUS")

    def _discard_pending_file_events(self):
        """Remove queued file events, keeping other messages."""
        kept_messages = []
        while True:
            try:
                message = self.event_queue.get_nowait()
            except queue.Empty:
                break
            if message[0] != "file_event":
                kept_messages.append(message)
        for message in kept_messages:
            self.event_queue.put(message)

    # ------------------------------------------------------------------
    # Button actions
    # ------------------------------------------------------------------

    def on_start(self):
        """Start Monitoring: begin a fresh monitoring session."""
        if self.monitoring or self.simulation_running or self.resetting:
            return

        try:
            self.monitor.start()
        except Exception as error:
            self._show_banner("alert", "Could not start monitoring", str(error))
            return

        # A new session starts with empty counters, a clear log and a clean
        # detection window.
        self.detector.reset()
        self.modified_count = 0
        self.suspicious_count = 0
        self.modified_value.config(text="0")
        self.suspicious_value.config(text="0")
        self._clear_log()
        self._set_log_placeholder("Watching test_files...\nWaiting for the first file event.")
        self._start_new_log_file()

        self.monitoring = True
        self._set_header_pill(True)
        self._set_security_status("NORMAL")
        self._update_window_meter(0)
        self._show_banner(
            "ok",
            "Monitoring started",
            "Watching test_files for created, modified, deleted and renamed files. Normal activity is "
            "logged; an alert needs " + str(self.detector.threshold) + " or more modifications within "
            + str(int(self.detector.window_seconds)) + " seconds.",
        )
        self._update_buttons()

    def on_stop(self):
        """Stop Monitoring: stop the observer and save the session log."""
        if not self.monitoring:
            return

        # If a simulation is still running, ask it to stop after its current file.
        self.simulation_stop.set()
        self.monitor.stop()
        self._discard_pending_file_events()

        self.monitoring = False
        self.detector.reset()
        # Mark the session as finished in the JSON log before saving it.
        self.log_data["session_ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self._save_log()

        self._set_header_pill(False)
        self._set_security_status("NOT MONITORING")
        self._update_window_meter(0)
        if self.log_row_count == 0:
            self._set_log_placeholder("Monitoring stopped.\nStart monitoring to see file events here.")
        self._show_banner(
            "info",
            "Monitoring stopped",
            "The test folder is no longer being watched. This session's activity log was saved in the logs folder.",
        )
        self._update_buttons()

    def on_simulate(self):
        """Simulate Ransomware: run the harmless simulation on a worker thread."""
        if self.simulation_running or self.resetting:
            return

        if not self.monitoring:
            self._show_banner(
                "info",
                "Monitoring is stopped",
                "Click Start Monitoring first - the simulator only creates harmless file activity, and the "
                "monitor must be running to detect it.",
            )
            return

        self.simulation_running = True
        self.simulation_stop.clear()

        # Start each simulation with a clean detection window, so that every
        # run is repeatable even if the previous burst was less than 5 s ago.
        self.detector.reset()
        self.current_alert_record = None
        self._update_window_meter(0)
        self._set_security_status("NORMAL")
        self._show_banner(
            "info",
            "Simulation running...",
            "Harmlessly creating 50 dummy text files, overwriting them twice and renaming 10 of them to "
            ".locked. Watch the live log and the detection window counter.",
        )
        self._update_buttons()

        self.simulation_thread = threading.Thread(target=self._run_simulation, daemon=True)
        self.simulation_thread.start()

    def on_reset(self):
        """Reset Test Folder: restore a clean test folder and a clean dashboard."""
        if self.simulation_running or self.resetting:
            return

        self.resetting = True
        self.ignore_events = True  # do not log the deletions caused by the reset
        self._update_buttons()

        try:
            reset_test_folder(self.test_folder)
        except Exception as error:
            self.ignore_events = False
            self.resetting = False
            self._update_buttons()
            self._show_banner("alert", "Could not reset the test folder", str(error))
            return

        # Give Watchdog a moment to deliver the events caused by the reset,
        # then throw them away so the demo starts with a clean slate.
        self.root.after(RESET_SETTLE_MS, self._finish_reset)

    def _finish_reset(self):
        self._discard_pending_file_events()
        self.detector.reset()

        self.modified_count = 0
        self.suspicious_count = 0
        self.modified_value.config(text="0")
        self.suspicious_value.config(text="0")
        self._clear_log()
        if self.monitoring:
            self._set_log_placeholder("Test folder reset.\nWaiting for the next file event.")

        if self.log_data is not None:
            self.log_data["events"] = []
            self.log_data["alerts"] = []
            self.current_alert_record = None
            self._save_log()

        self.ignore_events = False
        self.resetting = False
        self._update_window_meter(0)

        if self.monitoring:
            self._set_security_status("NORMAL")
            self._show_banner(
                "ok",
                "Test folder reset",
                "All files were removed from test_files and 5 fresh dummy files were created. Counters, "
                "alerts and the activity log were cleared.",
            )
        else:
            self._set_security_status("NOT MONITORING")
            self._show_banner(
                "info",
                "Test folder reset",
                "All files were removed from test_files and 5 fresh dummy files were created. Click Start "
                "Monitoring to begin again.",
            )
        self._update_buttons()

    def on_open_folder(self):
        """Open Test Folder: show test_files/ in the normal Windows Explorer.

        The folder is the real folder the simulator and Watchdog use, so the
        files can be watched changing there while the simulation runs.
        """
        if self.resetting:
            return
        try:
            if not os.path.isdir(self.test_folder):
                # The folder was removed outside the app: recreate it first.
                reset_test_folder(self.test_folder)
            open_folder_in_file_manager(self.test_folder)
        except Exception as error:
            self._show_banner("alert", "Could not open the test folder", str(error))

    def on_close(self):
        """Stop everything cleanly and delete the test folder when closed."""
        self.closing = True
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except tk.TclError:
                pass
            self._poll_job = None
        self.simulation_stop.set()
        # Wait for a running simulation to stop, so it cannot write another
        # file while the test folder is being deleted.
        if self.simulation_thread is not None and self.simulation_thread.is_alive():
            self.simulation_thread.join(timeout=5)
        if self.monitoring:
            self.monitor.stop()
            self.monitoring = False
        if self.log_data is not None:
            self.log_data["session_ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
            self._save_log()
        # Remove test_files/ completely (the JSON logs in logs/ are kept).
        remove_test_folder(self.test_folder)
        self.root.destroy()


# ---------------------------------------------------------------------------
# Program entry point
# ---------------------------------------------------------------------------

def cleanup_leftovers(app):
    """Make sure test_files/ is removed even if the window was not closed normally."""
    app.simulation_stop.set()
    if app.simulation_thread is not None and app.simulation_thread.is_alive():
        app.simulation_thread.join(timeout=5)
    if app.monitoring:
        app.monitor.stop()
        app.monitoring = False
    remove_test_folder(app.test_folder)


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    app = SimulatorApp(root)
    try:
        root.mainloop()
    finally:
        # on_close() already deletes test_files/ on a normal window close.
        # This also cleans up if the program is stopped with Ctrl+C or an error.
        cleanup_leftovers(app)
        try:
            root.destroy()
        except tk.TclError:
            pass


if __name__ == "__main__":
    main()
