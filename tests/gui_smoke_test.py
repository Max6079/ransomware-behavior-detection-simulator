"""
gui_smoke_test.py
-----------------
Optional manual test: drives the REAL dashboard window and checks every
required behaviour (automatic test-folder creation, start, stop, reset,
normal edits, simulation, repeated simulation, window calm-down, the JSON
log, the "Open Test Folder" button and deletion of the folder on close).
It needs a desktop session because it opens the Tkinter window.

Run from the project folder:

    python tests/gui_smoke_test.py

(pytest does not run this file automatically because its name does not
start with "test_".)
"""

import json
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import tkinter as tk  # noqa: E402

import main  # noqa: E402
from simulator import BASELINE_FILE_NAMES, list_files, remove_test_folder  # noqa: E402

results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    mark = "PASS" if condition else "FAIL"
    print("[" + mark + "] " + name + ("  (" + detail + ")" if detail else ""))


def pump(root, seconds):
    """Keep the Tk event loop running for the given number of seconds."""
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def pump_until(root, condition, timeout):
    """Keep the Tk event loop running until condition() becomes True."""
    end = time.time() + timeout
    while time.time() < end:
        root.update()
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def main_test():
    main.enable_dpi_awareness()

    # Start with no test folder, so we can verify that the application
    # creates it (with its dummy files) automatically on launch.
    project_test_folder = os.path.join(PROJECT_ROOT, "test_files")
    remove_test_folder(project_test_folder)
    check("launch: test folder absent before the app starts",
          not os.path.exists(project_test_folder))

    root = tk.Tk()
    app = main.SimulatorApp(root)
    root.update()
    pump(root, 0.5)

    check("launch: test folder created automatically", os.path.isdir(app.test_folder), app.test_folder)
    check("launch: folder has the 5 baseline dummy files",
          list_files(app.test_folder) == sorted(BASELINE_FILE_NAMES), str(list_files(app.test_folder)))
    with open(os.path.join(app.test_folder, "welcome.txt"), encoding="utf-8") as file:
        welcome_text = file.read()
    check("launch: dummy files contain harmless text", "harmless dummy file" in welcome_text)

    # --- 1. Initial state -------------------------------------------------
    check("initial: not monitoring", app.monitoring is False)
    check("initial: status NOT MONITORING", app.security_status == "NOT MONITORING")
    check("initial: start enabled", str(app.start_button["state"]) == "normal")
    check("initial: stop disabled", str(app.stop_button["state"]) == "disabled")
    check("initial: counters are zero", app.modified_count == 0 and app.suspicious_count == 0)
    check("initial: open folder button enabled", str(app.open_button["state"]) == "normal")
    check("initial: open folder button label", "Open Test Folder" in app.open_button["text"],
          app.open_button["text"])

    # --- 2. Simulate while monitoring is stopped --------------------------
    app.simulate_button.invoke()
    pump(root, 0.3)
    check("simulate while stopped: shows hint",
          app.banner_title["text"] == "Monitoring is stopped", app.banner_title["text"])
    check("simulate while stopped: no alert counted", app.suspicious_count == 0)

    # --- 3. Reset test folder while stopped -------------------------------
    app.reset_button.invoke()
    pump(root, 1.0)
    check("reset: folder has 5 baseline files", list_files(app.test_folder) == sorted(BASELINE_FILE_NAMES),
          str(list_files(app.test_folder)))
    check("reset: banner confirms reset", app.banner_title["text"] == "Test folder reset",
          app.banner_title["text"])
    check("reset: placeholder visible again", app.log_placeholder.winfo_ismapped() == 1)
    check("reset: buttons enabled again", str(app.reset_button["state"]) == "normal")

    # --- 3b. Open Test Folder opens the real folder -----------------------
    opened = []
    original_open = main.open_folder_in_file_manager
    main.open_folder_in_file_manager = lambda folder: opened.append(folder)
    try:
        app.open_button.invoke()
        pump(root, 0.2)
        check("open folder: opens the real test folder", opened == [app.test_folder], str(opened))

        # If the folder was removed outside the app, the button recreates it.
        remove_test_folder(app.test_folder)
        check("open folder: folder removed for the test", not os.path.exists(app.test_folder))
        app.open_button.invoke()
        pump(root, 0.2)
        check("open folder: missing folder recreated", os.path.isdir(app.test_folder))
        check("open folder: recreated folder has 5 dummy files",
              list_files(app.test_folder) == sorted(BASELINE_FILE_NAMES),
              str(list_files(app.test_folder)))
        check("open folder: opened the recreated folder", opened[-1] == app.test_folder, str(opened))
    finally:
        main.open_folder_in_file_manager = original_open

    # --- 4. Start monitoring ----------------------------------------------
    app.start_button.invoke()
    pump(root, 0.5)
    check("start: monitoring flag", app.monitoring is True)
    check("start: status NORMAL", app.security_status == "NORMAL")
    check("start: header pill MONITORING", "MONITORING" in app.header_pill["text"])
    check("start: log file created", app.log_file_path is not None and os.path.isfile(app.log_file_path))
    check("start: start disabled / stop enabled",
          str(app.start_button["state"]) == "disabled" and str(app.stop_button["state"]) == "normal")
    first_log_file = app.log_file_path

    # --- 5. Normal file modifications (below threshold) -------------------
    for name in ("notes.txt", "todo.txt", "diary.txt"):
        with open(os.path.join(app.test_folder, name), "a", encoding="utf-8") as file:
            file.write("normal edit during smoke test\n")
        pump(root, 0.35)
    pump(root, 0.5)
    check("normal edits: modifications counted", 1 <= app.modified_count < 10, str(app.modified_count))
    check("normal edits: no suspicious event", app.suspicious_count == 0)
    check("normal edits: status stays NORMAL", app.security_status == "NORMAL")
    check("normal edits: window meter below threshold", app.detector.current_count() < 10,
          str(app.detector.current_count()))
    check("normal edits: log rows shown", len(app.log_tree.get_children()) > 0,
          str(len(app.log_tree.get_children())))
    check("normal edits: banner still 'Monitoring started'", app.banner_title["text"] == "Monitoring started",
          app.banner_title["text"])

    # --- 6. First simulation (rapid modifications) ------------------------
    app.simulate_button.invoke()
    pump(root, 0.2)
    check("simulate: running flag set", app.simulation_running is True)
    check("simulate: simulate button disabled while running",
          str(app.simulate_button["state"]) == "disabled")
    check("simulate: open folder button stays enabled while running",
          str(app.open_button["state"]) == "normal")
    finished = pump_until(root, lambda: not app.simulation_running, 20)
    check("simulate: finished", finished)
    pump(root, 0.6)
    first_peak = app.detector.peak_count
    check("simulate #1: suspicious event counted", app.suspicious_count == 1, str(app.suspicious_count))
    check("simulate #1: status SUSPICIOUS", app.security_status == "SUSPICIOUS")
    check("simulate #1: alert banner shown", "Suspicious activity detected" in app.banner_title["text"],
          app.banner_title["text"])
    check("simulate #1: banner explains the count",
          "because " + str(first_peak) + " file modifications occurred within 5 seconds"
          in app.banner_message["text"], app.banner_message["text"][:90])
    check("simulate #1: peak at least 50", first_peak >= 50, str(first_peak))
    check("simulate #1: folder has 55 files", len(list_files(app.test_folder)) == 55,
          str(len(list_files(app.test_folder))))
    check("simulate #1: buttons enabled again",
          str(app.simulate_button["state"]) == "normal" and str(app.reset_button["state"]) == "normal")

    # JSON log contents
    with open(first_log_file, encoding="utf-8") as file:
        log_data = json.load(file)
    check("json log: valid and has events", len(log_data["events"]) > 50, str(len(log_data["events"])))
    check("json log: one alert recorded", len(log_data["alerts"]) == 1, str(len(log_data["alerts"])))
    check("json log: alert peak matches detector",
          log_data["alerts"][0]["modifications_in_window"] == first_peak,
          str(log_data["alerts"][0]["modifications_in_window"]) + " vs " + str(first_peak))
    check("json log: alert count_at_trigger is 10", log_data["alerts"][0]["count_at_trigger"] == 10,
          str(log_data["alerts"][0]["count_at_trigger"]))
    check("json log: rule stored", log_data["detection_rule"] == {
        "alert_threshold_modifications": 10, "window_seconds": 5.0})

    # --- 7. Second simulation immediately (repeatability) -----------------
    app.simulate_button.invoke()
    pump(root, 0.2)
    finished = pump_until(root, lambda: not app.simulation_running, 20)
    pump(root, 0.6)
    second_peak = app.detector.peak_count
    check("simulate #2: finished", finished)
    check("simulate #2: suspicious events = 2", app.suspicious_count == 2, str(app.suspicious_count))
    check("simulate #2: status SUSPICIOUS", app.security_status == "SUSPICIOUS")
    check("simulate #2: folder still has 55 files", len(list_files(app.test_folder)) == 55,
          str(len(list_files(app.test_folder))))
    with open(first_log_file, encoding="utf-8") as file:
        log_data = json.load(file)
    check("simulate #2: json log has two alerts", len(log_data["alerts"]) == 2, str(len(log_data["alerts"])))
    check("simulate #2: second alert peak matches",
          log_data["alerts"][1]["modifications_in_window"] == second_peak,
          str(log_data["alerts"][1]["modifications_in_window"]) + " vs " + str(second_peak))

    # --- 8. Window calms down after 5 seconds -----------------------------
    calmed = pump_until(root, lambda: app.security_status == "NORMAL", 9)
    check("calm down: status returns to NORMAL", calmed, app.security_status)
    check("calm down: window meter below threshold", app.meter_value < app.detector.threshold,
          str(app.meter_value))
    check("calm down: suspicious events kept", app.suspicious_count == 2, str(app.suspicious_count))
    check("calm down: last alert message stays visible",
          "Suspicious activity detected" in app.banner_title["text"], app.banner_title["text"])
    check("calm down: detector re-armed", app.detector.alert_active is False)

    # --- 9. Reset while monitoring ----------------------------------------
    app.reset_button.invoke()
    pump(root, 1.0)
    check("reset while monitoring: folder restored",
          list_files(app.test_folder) == sorted(BASELINE_FILE_NAMES), str(list_files(app.test_folder)))
    check("reset while monitoring: counters cleared",
          app.modified_count == 0 and app.suspicious_count == 0,
          str(app.modified_count) + "/" + str(app.suspicious_count))
    check("reset while monitoring: log table cleared", len(app.log_tree.get_children()) == 0)
    check("reset while monitoring: status NORMAL", app.security_status == "NORMAL")
    check("reset while monitoring: still monitoring", app.monitoring is True)
    with open(first_log_file, encoding="utf-8") as file:
        log_data = json.load(file)
    check("reset while monitoring: json log cleared", log_data["events"] == [] and log_data["alerts"] == [])

    # --- 10. Simulation after reset works again ---------------------------
    app.simulate_button.invoke()
    pump_until(root, lambda: not app.simulation_running, 20)
    pump(root, 0.6)
    check("simulate #3 after reset: suspicious events = 1", app.suspicious_count == 1,
          str(app.suspicious_count))
    check("simulate #3 after reset: status SUSPICIOUS", app.security_status == "SUSPICIOUS")

    # --- 11. Stop monitoring while a burst is still in the window ---------
    app.stop_button.invoke()
    pump(root, 0.4)
    check("stop: monitoring flag cleared", app.monitoring is False)
    check("stop: status NOT MONITORING", app.security_status == "NOT MONITORING")
    check("stop: header pill STOPPED", "STOPPED" in app.header_pill["text"])
    check("stop: banner 'Monitoring stopped'", app.banner_title["text"] == "Monitoring stopped",
          app.banner_title["text"])
    check("stop: buttons start enabled / stop disabled",
          str(app.start_button["state"]) == "normal" and str(app.stop_button["state"]) == "disabled")
    check("stop: detector reset", app.detector.current_count() == 0 and app.detector.alert_active is False)
    with open(first_log_file, encoding="utf-8") as file:
        log_data = json.load(file)
    check("stop: json log has session_ended", log_data["session_ended"] is not None,
          str(log_data["session_ended"]))

    # --- 12. Files changed while stopped are not logged -------------------
    rows_before = len(app.log_tree.get_children())
    with open(os.path.join(app.test_folder, "welcome.txt"), "a", encoding="utf-8") as file:
        file.write("edited while monitoring was stopped\n")
    pump(root, 0.6)
    check("stopped: file changes are ignored", len(app.log_tree.get_children()) == rows_before,
          str(len(app.log_tree.get_children())) + " vs " + str(rows_before))

    # --- 13. Restart monitoring starts a fresh session --------------------
    app.start_button.invoke()
    pump(root, 0.5)
    check("restart: monitoring on again", app.monitoring is True)
    check("restart: counters reset", app.modified_count == 0 and app.suspicious_count == 0)
    check("restart: new log file", app.log_file_path != first_log_file,
          os.path.basename(first_log_file) + " -> " + os.path.basename(app.log_file_path))
    check("restart: status NORMAL", app.security_status == "NORMAL")

    # --- 14. Reset while stopped (clean up) -------------------------------
    app.stop_button.invoke()
    pump(root, 0.3)
    app.reset_button.invoke()
    pump(root, 1.0)
    check("final reset: folder restored", list_files(app.test_folder) == sorted(BASELINE_FILE_NAMES))
    check("final reset: status NOT MONITORING", app.security_status == "NOT MONITORING")
    check("final reset: placeholder visible", app.log_placeholder.winfo_ismapped() == 1)

    # --- 15. Closing the window saves the session end ---------------------
    app.on_close()
    check("close: test folder deleted", not os.path.exists(app.test_folder), app.test_folder)
    check("close: logs folder kept", os.path.isdir(app.logs_folder))

    # --- 16. Closing during a running simulation still cleans up ----------
    root2 = tk.Tk()
    app2 = main.SimulatorApp(root2)
    root2.update()
    check("second launch: folder recreated with 5 dummy files",
          list_files(app2.test_folder) == sorted(BASELINE_FILE_NAMES), str(list_files(app2.test_folder)))
    app2.start_button.invoke()
    pump(root2, 0.4)
    app2.simulate_button.invoke()
    pump(root2, 0.7)
    check("second launch: simulation is running before close", app2.simulation_running is True)
    app2.on_close()
    check("close during simulation: test folder deleted",
          not os.path.exists(app2.test_folder), app2.test_folder)
    check("close during simulation: logs folder kept", os.path.isdir(app2.logs_folder))

    failed = [name for name, ok, _ in results if not ok]
    print()
    print("TOTAL: " + str(len(results)) + " checks, " + str(len(results) - len(failed)) + " passed, "
          + str(len(failed)) + " failed")
    if failed:
        print("FAILED CHECKS:")
        for name in failed:
            print("  -", name)
        return 1
    print("ALL GUI SMOKE CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main_test())
