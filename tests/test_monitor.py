"""Tests for the Watchdog wrapper in monitor.py (uses a temporary folder)."""

import os
import time

from monitor import FolderMonitor


def wait_until(condition, timeout=4.0):
    """Poll until condition() is True or the timeout runs out."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def test_monitor_reports_create_modify_rename_and_delete(tmp_path):
    folder = tmp_path / "test_files"
    folder.mkdir()
    events = []

    def collect(event_type, file_name, time_stamp):
        events.append((event_type, file_name))

    monitor = FolderMonitor(str(folder), collect)
    monitor.start()
    try:
        time.sleep(0.3)  # give Watchdog a moment to start its observer thread

        # Create a file (Windows also reports a "Modified" event right away).
        target = folder / "note.txt"
        target.write_text("hello", encoding="utf-8")
        assert wait_until(lambda: ("Created", "note.txt") in events)
        assert wait_until(lambda: ("Modified", "note.txt") in events)
        time.sleep(0.3)

        # Modify the file.
        events.clear()
        with open(target, "a", encoding="utf-8") as file:
            file.write(" more text")
        assert wait_until(lambda: ("Modified", "note.txt") in events)
        time.sleep(0.3)

        # Rename the file.
        events.clear()
        os.rename(target, folder / "renamed.txt")
        assert wait_until(lambda: ("Renamed", "note.txt -> renamed.txt") in events)
        time.sleep(0.3)

        # Delete the file.
        events.clear()
        os.remove(folder / "renamed.txt")
        assert wait_until(lambda: ("Deleted", "renamed.txt") in events)
    finally:
        monitor.stop()


def test_monitor_ignores_directories(tmp_path):
    folder = tmp_path / "test_files"
    folder.mkdir()
    events = []
    monitor = FolderMonitor(str(folder), lambda *args: events.append(args))
    monitor.start()
    try:
        time.sleep(0.3)
        (folder / "a_subfolder").mkdir()
        (folder / "a_subfolder" / "inside.txt").write_text("ignored", encoding="utf-8")
        time.sleep(0.5)
        assert events == []  # no events for folders or for files in sub-folders
    finally:
        monitor.stop()


def test_monitor_start_and_stop(tmp_path):
    folder = tmp_path / "test_files"
    events = []
    monitor = FolderMonitor(str(folder), lambda *args: events.append(args))

    assert monitor.is_running is False
    monitor.start()
    assert monitor.is_running is True
    monitor.start()  # calling start twice is harmless
    assert monitor.is_running is True

    monitor.stop()
    assert monitor.is_running is False
    monitor.stop()  # calling stop twice is harmless

    # After stopping, new file changes must not be reported.
    (folder / "after_stop.txt").write_text("nobody is watching", encoding="utf-8")
    time.sleep(0.5)
    assert events == []

    # Starting again works.
    monitor.start()
    try:
        (folder / "after_restart.txt").write_text("seen again", encoding="utf-8")
        assert wait_until(lambda: any(name == "after_restart.txt" for _, name, _ in events))
    finally:
        monitor.stop()
