"""
capture_screenshots.py
----------------------
Captures the three README screenshots from the REAL running application.

It starts the dashboard, clicks the real buttons (Start Monitoring,
Reset Test Folder, Simulate Ransomware), performs a few normal file edits
in the test folder, and saves a screenshot of the application window with
Pillow's ImageGrab.  Nothing is mocked or drawn by hand.

Usage (from the project folder, on Windows):

    pip install pillow
    python screenshots/capture_screenshots.py

The script needs an interactive desktop session because it grabs the
actual window from the screen.
"""

import os
import sys
import time

from PIL import ImageGrab

SCREENSHOTS_FOLDER = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCREENSHOTS_FOLDER)
sys.path.insert(0, PROJECT_ROOT)

import tkinter as tk  # noqa: E402  (imported after sys.path is prepared)

import main  # noqa: E402
from simulator import reset_test_folder  # noqa: E402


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


def run_capture():
    main.enable_dpi_awareness()
    root = tk.Tk()
    app = main.SimulatorApp(root)

    # Make sure the window is visible and in front of other windows.
    root.lift()
    root.attributes("-topmost", True)
    root.focus_force()

    # Make every run start from the same clean state.
    reset_test_folder(app.test_folder)
    time.sleep(0.4)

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
        root.after(600, step_finish)

    def step_finish():
        app.on_close()

    root.after(1200, step_dashboard)
    root.mainloop()


if __name__ == "__main__":
    run_capture()
