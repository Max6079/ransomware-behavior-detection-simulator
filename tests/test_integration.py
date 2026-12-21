"""End-to-end test without the GUI: simulator + Watchdog monitor + detector."""

import threading
import time

from detector import ModificationDetector
from monitor import FolderMonitor
from simulator import create_baseline_files, list_files, simulate_ransomware


def wait_until(condition, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def test_harmless_simulation_triggers_an_alert_end_to_end(tmp_path):
    folder = tmp_path / "test_files"
    create_baseline_files(str(folder))

    detector = ModificationDetector()  # the real rule: 10 modifications in 5 seconds
    lock = threading.Lock()
    alerts = []
    modified_events = []

    def on_file_event(event_type, file_name, time_stamp):
        # Watchdog calls this on its own thread.
        if event_type != "Modified":
            return
        with lock:
            modified_events.append(file_name)
            triggered, count = detector.record_modification(time_stamp)
            if triggered:
                alerts.append(count)

    monitor = FolderMonitor(str(folder), on_file_event)
    monitor.start()
    try:
        time.sleep(0.3)  # let the observer thread start
        result = simulate_ransomware(str(folder), step_delay=0.005)

        # The simulation itself finished successfully...
        assert result == {"created": 50, "modified": 100, "renamed": 10, "stopped_early": False}

        # ...and Watchdog delivered plenty of Modified events.
        assert wait_until(lambda: len(modified_events) >= 50, timeout=5.0)
        time.sleep(0.3)  # allow the last queued events to arrive

        with lock:
            # Exactly one alert was raised for this burst, and the window
            # reached at least the threshold (in practice far more).
            assert len(alerts) == 1
            assert alerts[0] == 10
            assert detector.peak_count >= 50
            assert detector.alert_active is True

        # The folder contains the expected harmless result.
        names = list_files(str(folder))
        assert len(names) == 55
        assert "document_01.locked" in names
    finally:
        monitor.stop()


def test_normal_activity_does_not_trigger_an_alert(tmp_path):
    folder = tmp_path / "test_files"
    create_baseline_files(str(folder))

    detector = ModificationDetector()
    alerts = []

    def on_file_event(event_type, file_name, time_stamp):
        if event_type == "Modified":
            triggered, _ = detector.record_modification(time_stamp)
            if triggered:
                alerts.append(file_name)

    monitor = FolderMonitor(str(folder), on_file_event)
    monitor.start()
    try:
        time.sleep(0.3)
        # A student editing a few files normally: 3 small edits.
        for name in ("notes.txt", "todo.txt", "diary.txt"):
            with open(folder / name, "a", encoding="utf-8") as file:
                file.write("one normal line of text\n")
            time.sleep(0.4)

        time.sleep(0.5)
        assert alerts == []
        assert detector.alert_active is False
        assert 1 <= len(detector.modification_times) < detector.threshold
    finally:
        monitor.stop()
