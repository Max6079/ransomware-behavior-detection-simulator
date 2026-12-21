"""
capture_screenshots.py
----------------------
Captures the README screenshots from the REAL running application.

It starts the dashboard (which automatically creates a fresh test_files
folder with 5 dummy files), clicks the real buttons (Start Monitoring,
Reset Test Folder, Simulate Ransomware, Open Test Folder), performs a few
normal file edits in the test folder, and saves screenshots with Pillow's
ImageGrab.  One screenshot shows the real Windows File Explorer window
that the "Open Test Folder" button opened after the simulation.  Nothing
is mocked or drawn by hand.

Usage (from the project folder, on Windows):

    pip install pillow
    python screenshots/capture_screenshots.py

The script needs an interactive desktop session because it grabs the
actual windows from the screen.
"""

import ctypes
import os
import sys
import time
from ctypes import wintypes

from PIL import ImageGrab

SCREENSHOTS_FOLDER = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCREENSHOTS_FOLDER)
sys.path.insert(0, PROJECT_ROOT)

import tkinter as tk  # noqa: E402  (imported after sys.path is prepared)

import main  # noqa: E402

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


# Explicit argument types keep 64-bit window handles safe.
_user32 = ctypes.windll.user32
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
_user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
_user32.BringWindowToTop.argtypes = [wintypes.HWND]


def grab_window(root, file_name):
    """Save a screenshot of the application window (its client area)."""
    root.update_idletasks()
    root.update()
    x = root.winfo_rootx()
    y = root.winfo_rooty()
    width = root.winfo_width()
    height = root.winfo_height()
    image = ImageGrab.grab(bbox=(x, y, x + width, y + height))
    path = os.path.join(SCREENSHOTS_FOLDER, file_name)
    image.save(path)
    print("Saved", file_name, image.size)


def edit_file(folder, file_name, new_line):
    """A normal, harmless edit of one dummy file in the test folder."""
    path = os.path.join(folder, file_name)
    with open(path, "a", encoding="utf-8") as file:
        file.write(new_line + "\n")


# ---------------------------------------------------------------------------
# Helpers for the real Windows File Explorer window
# ---------------------------------------------------------------------------

def find_explorer_window(folder_name):
    """Return the window handle of the File Explorer window for the folder."""
    user32 = _user32
    found = []

    def callback(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        class_buffer = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, class_buffer, 64)
        if class_buffer.value != "CabinetWClass":
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        title_buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title_buffer, length + 1)
        if folder_name.lower() in title_buffer.value.lower():
            found.append(hwnd)
        return True

    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(callback_type(callback), 0)
    return found[0] if found else None


def grab_explorer_window(hwnd, file_name):
    """Bring the Explorer window to the front, resize it and save a screenshot."""
    user32 = _user32
    HWND_TOPMOST = wintypes.HWND(-1)
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_SHOWWINDOW = 0x0040

    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.MoveWindow(hwnd, 140, 90, 1180, 700, True)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(1.3)

    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    # Inset a few pixels to hide the rounded window corners and the shadow.
    image = ImageGrab.grab(bbox=(rect.left + 8, rect.top + 8, rect.right - 8, rect.bottom - 8))
    path = os.path.join(SCREENSHOTS_FOLDER, file_name)
    image.save(path)
    print("Saved", file_name, image.size)

    # Put the window back to normal and close it again.
    user32.SetWindowPos(hwnd, wintypes.HWND(-2), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE


def run_capture():
    main.enable_dpi_awareness()
    root = tk.Tk()
    app = main.SimulatorApp(root)  # creates a fresh test_files folder

    # Make sure the window is visible and in front of other windows.
    root.lift()
    root.attributes("-topmost", True)
    root.focus_force()

    state = {"explorer_hwnd": None, "explorer_tries": 0}

    # ------------------------------------------------------------------
    # 1. Main dashboard (idle, monitoring stopped)
    # ------------------------------------------------------------------
    def step_dashboard():
        grab_window(root, "main_dashboard.png")
        root.after(600, step_start_monitoring)

    # ------------------------------------------------------------------
    # 2. Normal file monitoring (a few ordinary edits, no alert)
    # ------------------------------------------------------------------
    def step_start_monitoring():
        app.start_button.invoke()  # real button click
        root.after(700, step_edit_one)

    def step_edit_one():
        edit_file(app.test_folder, "notes.txt", "Revision 1: normal edit made during the demo.")
        root.after(450, step_edit_two)

    def step_edit_two():
        edit_file(app.test_folder, "todo.txt", "Revision 1: buy notebooks for the project demo.")
        root.after(450, step_edit_three)

    def step_edit_three():
        edit_file(app.test_folder, "diary.txt", "Revision 1: practised the viva explanation today.")
        root.after(450, step_edit_four)

    def step_edit_four():
        # Create one new, harmless text file in the test folder.
        new_file = os.path.join(app.test_folder, "meeting_notes.txt")
        with open(new_file, "w", encoding="utf-8") as file:
            file.write("Project meeting notes: demo on Friday.\n")
        root.after(900, step_capture_normal)

    def step_capture_normal():
        grab_window(root, "normal_monitoring.png")
        root.after(600, step_reset)

    # ------------------------------------------------------------------
    # 3. Suspicious activity alert (harmless ransomware simulation)
    # ------------------------------------------------------------------
    def step_reset():
        app.reset_button.invoke()  # real button click
        root.after(1200, step_simulate)

    def step_simulate():
        app.simulate_button.invoke()  # real button click
        root.after(200, wait_for_simulation)

    def wait_for_simulation():
        if app.simulation_running:
            root.after(100, wait_for_simulation)
        else:
            # Wait until the main loop has processed the last queued events.
            root.after(700, step_capture_alert)

    def step_capture_alert():
        grab_window(root, "suspicious_alert.png")
        root.after(500, step_open_folder)

    # ------------------------------------------------------------------
    # 4. Real Windows Explorer opened by the "Open Test Folder" button
    # ------------------------------------------------------------------
    def step_open_folder():
        # Let the real Explorer window come to the front for its screenshot.
        root.attributes("-topmost", False)
        app.open_button.invoke()  # real button click -> opens Windows Explorer
        root.after(400, wait_for_explorer)

    def wait_for_explorer():
        hwnd = find_explorer_window("test_files")
        if hwnd is None and state["explorer_tries"] < 25:
            state["explorer_tries"] += 1
            root.after(300, wait_for_explorer)
            return
        if hwnd is None:
            print("WARNING: the Explorer window was not found; skipping its screenshot.")
            root.after(200, step_finish)
            return
        state["explorer_hwnd"] = hwnd
        try:
            grab_explorer_window(hwnd, "real_explorer_after_simulation.png")
        except Exception as error:
            print("WARNING: could not capture the Explorer window:", error)
        root.after(900, step_finish)

    def step_finish():
        # Closing the dashboard also deletes the test_files folder.
        app.on_close()

    root.after(1200, step_dashboard)
    root.mainloop()


if __name__ == "__main__":
    run_capture()
