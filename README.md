# Ransomware Behavior Detection Simulator

**A beginner-friendly college mini-project that demonstrates behaviour-based ransomware detection — safely.**

The application watches one dedicated folder (`test_files/`). It counts how many file modifications happen inside a rolling 5-second window and raises a **suspicious activity alert** as soon as **10 or more modifications** occur within those 5 seconds. A built-in **Simulate Ransomware** button creates harmless "ransomware-like" activity on about 50 dummy text files so you can watch the detector react — without encrypting anything or touching any real files.

A fresh `test_files/` folder with five harmless dummy files is created automatically when the app starts, the **Open Test Folder** button opens that real folder in Windows File Explorer so you can watch the files change, and the folder is deleted automatically when the app closes.

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-22D3EE?style=flat-square&labelColor=0B1220)
![Tests 35 passed](https://img.shields.io/badge/tests-35%20passed-22C55E?style=flat-square&labelColor=0B1220)
![Platform Windows](https://img.shields.io/badge/platform-Windows-3B82F6?style=flat-square&labelColor=0B1220)
![Release v1.1.0](https://img.shields.io/badge/release-v1.1.0-F59E0B?style=flat-square&labelColor=0B1220)

![Suspicious activity alert in the running application](screenshots/suspicious_alert.png)

---

## Table of Contents

1. [What Is This Project?](#1-what-is-this-project)
2. [The Detection Rule (Read This First)](#2-the-detection-rule-read-this-first)
3. [Screenshots From the Running Application](#3-screenshots-from-the-running-application)
4. [Features](#4-features)
5. [Project Structure](#5-project-structure)
6. [Requirements](#6-requirements)
7. [Installation and Running](#7-installation-and-running)
8. [How to Demonstrate It in Two Minutes](#8-how-to-demonstrate-it-in-two-minutes)
9. [How Each Python File Works](#9-how-each-python-file-works)
10. [Architecture and Flowchart](#10-architecture-and-flowchart)
11. [The Harmless Ransomware Simulation](#11-the-harmless-ransomware-simulation)
12. [Activity Logs (JSON)](#12-activity-logs-json)
13. [Testing](#13-testing)
14. [PowerPoint Presentation](#14-powerpoint-presentation)
15. [Building the Windows Executable](#15-building-the-windows-executable)
16. [How to Explain This Project in a Viva](#16-how-to-explain-this-project-in-a-viva)
17. [Likely Viva Questions and Simple Answers](#17-likely-viva-questions-and-simple-answers)
18. [Advantages and Limitations](#18-advantages-and-limitations)
19. [References](#19-references)

---

## 1. What Is This Project?

Ransomware is malicious software that usually **encrypts many files very quickly** and then demands a ransom. Traditional antivirus software often looks for *signatures* (known patterns of known malware). **Behaviour-based detection** takes a different approach: it watches *what happens* to files.

This project demonstrates one small, transparent behaviour rule:

> **If 10 or more file modifications happen within 5 seconds, raise a suspicious activity alert.**

The project has four small parts:

| Part | File | Job |
|---|---|---|
| Dashboard | `main.py` | One dark-themed Tkinter window with buttons, counters, live log and alerts |
| Monitor | `monitor.py` | Uses **Watchdog** to report created, modified, deleted and renamed files |
| Detector | `detector.py` | Counts modification events in a **rolling 5-second window** and raises an alert at 10 |
| Simulator | `simulator.py` | Creates harmless "ransomware-like" activity in the test folder |

Everything is plain Python. There is no machine learning, no database, no cloud service and no network access.

> **Important:** this is a **teaching demonstration**, not a real antivirus product. The "10 modifications in 5 seconds" rule is a simple example rule — not a universal ransomware detection standard. Legitimate software such as backup tools, cloud sync clients or installers can also modify many files quickly and would trigger the same alert.

---

## 2. The Detection Rule (Read This First)

```
10 or more "Modified" events within a rolling 5-second window  ==>  SUSPICIOUS ACTIVITY ALERT
```

The rule lives in `detector.py` as two constants:

```python
ALERT_THRESHOLD = 10   # number of modifications needed to raise an alert
WINDOW_SECONDS = 5.0   # length of the rolling time window, in seconds
```

### What counts as a modification?

Watchdog reports four event types: **Created**, **Modified**, **Deleted** and **Renamed**.

* All four types are shown in the live log and saved to the JSON log.
* **Only `Modified` events count towards the detection rule.**

### How the rolling 5-second window works

The detector keeps a list of timestamps (a `deque`) — one timestamp for every `Modified` event. Every time a new modification arrives, it does three things:

1. **Add** the new timestamp to the right end of the list.
2. **Remove** every timestamp from the left end that is older than 5 seconds.
3. **Count** how many timestamps are left. That is "the number of modifications in the last 5 seconds".

Because old timestamps fall out of the window automatically, the window *rolls* forward with time. No timer is needed to reset a counter.

**Worked example:**

| Time | What happened | Timestamps left in the window | Count | Result |
|---|---|---|---|---|
| 10:00:00.0 | `notes.txt` modified | 00.0 | 1 | Normal |
| 10:00:00.5 | `todo.txt` modified | 00.0, 00.5 | 2 | Normal |
| 10:00:01.0 | `diary.txt` modified | 00.0 … 01.0 | 3 | Normal |
| 10:00:02.0 | `document_10.txt` modified | 10 timestamps | **10** | **Alert raised** |
| 10:00:02.1 | `document_11.txt` modified | 11 timestamps | 11 | Same alert, busiest count updated to 11 |
| 10:00:07.5 | no new events | *(none — all older than 5 s)* | 0 | Status back to **NORMAL**, detector re-armed |

### Normal activity example

A student edits three or four files over half a minute. Each edit produces one or two `Modified` events, so the window count stays around 2–5. That is below 10, so the dashboard shows **NORMAL** and no alert is raised.

### Suspicious activity example

Clicking **Simulate Ransomware** creates 50 dummy text files, overwrites each of them twice and renames 10 of them, all within about two seconds. In our test runs this produced roughly **270–300 `Modified` events** inside the 5-second window. The alert explains:

> "Suspicious activity detected because 268 file modifications occurred within 5 seconds. This is significantly higher than the configured threshold of 10 modifications. Ransomware often changes many files in a short time, but legitimate software (backups, sync tools, installers) can do this too - so this is a basic demonstration, not a complete antivirus."

### One alert per burst

An alert is raised **once per burst**, not once for every event. When the 10th modification arrives, the alert starts. As more modifications follow, the detector remembers the busiest count of the window (`peak_count`) and updates the alert message (for example from 10 to 268). After the burst, when fewer than 10 modifications are left inside the 5-second window, the detector **re-arms** itself, the security status returns to **NORMAL**, and the next burst can raise a fresh alert.

---

## 3. Screenshots From the Running Application

All screenshots below are genuine captures of the real application and the real Windows File Explorer window, taken with `screenshots/capture_screenshots.py` (see [Section 13](#13-testing)).

### 3.1 Main dashboard (idle)

![Main dashboard](screenshots/main_dashboard.png)

*The dashboard just after launch: a fresh `test_files/` folder with five dummy files was created automatically, monitoring status is STOPPED, counters are at zero, the activity log is empty, and the banner explains what to do first (and that the folder is deleted again on close). The five buttons are Start Monitoring, Stop Monitoring, Simulate Ransomware, Reset Test Folder and Open Test Folder.*

### 3.2 Normal file monitoring

![Normal file monitoring](screenshots/normal_monitoring.png)

*A few ordinary edits in the test folder (`notes.txt`, `todo.txt`, `diary.txt` edited and `meeting_notes.txt` created). Four `Modified` events were counted in the window, which is below the threshold of 10, so the security status stays **NORMAL** and no alert is raised.*

### 3.3 Suspicious activity alert

![Suspicious activity alert](screenshots/suspicious_alert.png)

*After clicking **Simulate Ransomware**: 268 modifications were counted in the 5-second window (328 events in the log), the security status turned **SUSPICIOUS**, the red alert banner explains why the alert was raised, and the log shows the rapid `Modified` and `Renamed` events.*

### 3.4 The real test folder opened with "Open Test Folder"

![Real test_files folder in Windows File Explorer](screenshots/real_explorer_after_simulation.png)

*The real Windows File Explorer window opened by the **Open Test Folder** button after the simulation. The `test_files` folder next to the app contains the five baseline dummy files, 40 remaining `document_XX.txt` files and 10 files renamed to `.locked` — 55 items in total. While the simulation is running, this is the same folder that Watchdog watches and the simulator writes to. When the app closes, the whole `test_files` folder is deleted automatically.*

---

## 4. Features

* **Single dashboard** — no menus, no settings screens, no clutter.
* **Automatic test folder** — `test_files/` is created fresh with five harmless dummy files every time the app starts, and deleted automatically when the app closes.
* **Open Test Folder** — opens the real `test_files/` folder in Windows File Explorer so you can watch the dummy files appear, change and turn into `.locked` files while the simulation runs.
* **Start / Stop monitoring** — Watchdog watches only the dedicated `test_files/` folder.
* **Live file activity log** — shows time, event type and filename for created, modified, deleted and renamed files (newest first, colour-coded).
* **Detection rule card** — shows the rule and a live progress bar of how many modifications are currently inside the 5-second window.
* **Counters** — total file modification events and total suspicious events (alerts).
* **Current security status** — `NOT MONITORING`, `NORMAL` or `SUSPICIOUS`.
* **Clear alert messages** — every alert explains *why* it happened, with the count, the window and the threshold.
* **Simulate Ransomware** — harmless, repeatable simulation on about 50 dummy text files.
* **Reset Test Folder** — restores the test folder and clears the demo state.
* **JSON logs** — every monitoring session is saved to `logs/activity_YYYY-MM-DD_HH-MM-SS.json`.
* **Windows executable** — a single-file, console-free `RansomwareSimulator.exe` built with PyInstaller.

---

## 5. Project Structure

```
RansomwareSimulator/
├── main.py                      # Tkinter dashboard (the only GUI file)
├── monitor.py                   # Watchdog wrapper: reports file events
├── detector.py                  # The detection rule: rolling 5-second window
├── simulator.py                 # Harmless ransomware simulation + safety checks
├── requirements.txt             # Python packages used by the project
├── README.md                    # This file
├── .gitignore
├── assets/
│   └── icon.ico                 # Icon used for the Windows executable
├── test_files/                  # Created on launch with dummy files, deleted on close (not in Git)
├── logs/                        # JSON activity logs created while the app runs
├── screenshots/
│   ├── main_dashboard.png       # Genuine screenshot: idle dashboard
│   ├── normal_monitoring.png    # Genuine screenshot: normal activity
│   ├── suspicious_alert.png     # Genuine screenshot: suspicious activity alert
│   ├── real_explorer_after_simulation.png  # Genuine screenshot: test_files in Windows Explorer
│   └── capture_screenshots.py   # Helper that captured the screenshots from the real app
├── presentation/
│   ├── Ransomware_Behavior_Detection_Simulator.pptx   # 12-slide presentation
│   └── build_presentation.py    # Script that builds the presentation with python-pptx
├── tests/
│   ├── conftest.py
│   ├── test_detector.py         # Tests for the detection rule
│   ├── test_simulator.py        # Tests for the simulation, safety checks and folder cleanup
│   ├── test_monitor.py          # Tests for Watchdog monitoring (temporary folder)
│   ├── test_integration.py      # End-to-end test without the GUI
│   └── gui_smoke_test.py        # Optional manual test that drives the real window
└── .github/
    └── workflows/
        └── build-windows.yml    # GitHub Actions: rebuilds the .exe on a Windows runner
```

`test_files/` is **not stored in Git at all**: it exists only while the app is running. On launch the app creates it next to `main.py` (or next to `RansomwareSimulator.exe`), fills it with the dummy files, and on close it deletes the whole folder again. The JSON session logs in `logs/` are kept. Runtime files (`test_files/`, `logs/*.json`, `build/`, `dist/`, `*.spec`) are excluded from Git by `.gitignore`. The built `RansomwareSimulator.exe` is attached to the GitHub Release instead.

---

## 6. Requirements

* **Python 3.11 or newer** (tested with Python 3.15.3 on Windows)
* **Tkinter** — comes bundled with the official Python installer for Windows (it is part of the standard library)
* Packages from `requirements.txt`:

| Package | Used for |
|---|---|
| `watchdog` | Watching the test folder for real file system events (needed to run the app) |
| `pytest` | Running the automated tests |
| `pyinstaller` | Building `RansomwareSimulator.exe` |
| `python-pptx` | Rebuilding the PowerPoint presentation (optional) |
| `pillow` | Re-capturing the screenshots (optional) |

---

## 7. Installation and Running

### Option A — Run the Windows executable (easiest)

1. Download [`RansomwareSimulator.exe`](https://github.com/Max6079/ransomware-behavior-detection-simulator/releases/download/v1.1.0/RansomwareSimulator.exe) from the [**v1.1.0 Release**](https://github.com/Max6079/ransomware-behavior-detection-simulator/releases/tag/v1.1.0).
2. Put the `.exe` in its own writable folder (for example `Desktop\RansomwareSimulator\`).
3. Double-click it. No Python installation is needed.

The executable creates `test_files/` and `logs/` **next to itself**, so keep it in a folder where you have write permission. `test_files/` is created fresh on launch and deleted again when you close the window; the JSON logs in `logs/` are kept.

### Option B — Run from source code

```bash
# 1. Get the code
git clone https://github.com/Max6079/ransomware-behavior-detection-simulator.git
cd ransomware-behavior-detection-simulator

# 2. (Recommended) create a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

# 3. Install the packages
pip install -r requirements.txt

# 4. Start the application
python main.py
```

> When you run `python main.py`, a fresh `test_files/` folder with five dummy files is created next to `main.py` and deleted again when you close the window (the JSON logs in `logs/` stay).
>
> Tkinter is included with the standard python.org installer on Windows. On some Linux distributions you may need to install it separately, for example `sudo apt install python3-tk`.

### Option C — Run the automated tests

```bash
python -m pytest -v
```

---

## 8. How to Demonstrate It in Two Minutes

1. **Start the app.** The dashboard opens with monitoring status **STOPPED** and the security status **NOT MONITORING**. A fresh `test_files/` folder with five harmless dummy files (`welcome.txt`, `notes.txt`, `todo.txt`, `budget.txt`, `diary.txt`) has been created automatically next to the app (or next to `main.py`).
2. **Click `▶ Start Monitoring`.** The header pill changes to **● MONITORING**, the security status turns **NORMAL**, and a new JSON log file is created in `logs/`.
3. **Click `📂 Open Test Folder`.** The real `test_files/` folder opens in Windows File Explorer. Edit `notes.txt` there (add a line and save). The edit appears in the live log as `Modified`; the counter increases, but the status stays **NORMAL** because fewer than 10 modifications happened in 5 seconds.
4. **Click `⚡ Simulate Ransomware`.** The app creates 50 dummy `document_XX.txt` files, overwrites them twice and renames 10 of them to `.locked`. Watch the modification counter and the window bar shoot past 10 — and look at the open Explorer window: the folder fills with 55 files, including the 10 `.locked` files (press `F5` in Explorer if the view has not refreshed by itself).
5. **Show the alert.** The banner turns red: *"Suspicious activity detected because N file modifications occurred within 5 seconds…"*, the security status becomes **SUSPICIOUS**, and the suspicious events counter shows **1**.
6. **Wait about 5 seconds.** The rolling window empties, the status returns to **NORMAL** and the detector re-arms — but the last alert message stays visible so you can still read it.
7. **Click `⚡ Simulate Ransomware` again.** Each simulation starts with a clean detection window, so the suspicious events counter becomes **2**. The demo is repeatable.
8. **Click `↺ Reset Test Folder`.** All generated files are removed, the five baseline dummy files are recreated, and counters, alerts and the activity log are cleared.
9. **Click `■ Stop Monitoring`.** Monitoring stops and the session log is saved in `logs/`.
10. **Close the app.** The `test_files/` folder is deleted automatically (even if a simulation is still running), while the JSON session logs remain in `logs/`. Start the app again and you get a fresh `test_files/` folder with the five dummy files.

You can also open the JSON log file shown in the footer to show the recorded events and alerts.

---

## 9. How Each Python File Works

### 9.1 `detector.py` — the detection rule (no GUI, no files)

This is the most important file for the viva. It contains one small class, `ModificationDetector`.

```python
ALERT_THRESHOLD = 10   # number of modifications needed to raise an alert
WINDOW_SECONDS = 5.0   # length of the rolling time window, in seconds


class ModificationDetector:
    def __init__(self, threshold=ALERT_THRESHOLD, window_seconds=WINDOW_SECONDS):
        self.threshold = threshold
        self.window_seconds = window_seconds
        self.modification_times = deque()  # timestamps inside the window
        self.alert_active = False          # True while a burst is being alerted
        self.peak_count = 0                # busiest window count of this burst

    def record_modification(self, event_time=None):
        if event_time is None:
            event_time = time.time()

        # 1. Add the new event to the window.
        self.modification_times.append(event_time)

        # 2. Throw away events that are older than the window.
        self._remove_old_events(event_time)
        window_count = len(self.modification_times)

        # 3. Not enough modifications -> no alert, and the detector re-arms.
        if window_count < self.threshold:
            self.alert_active = False
            self.peak_count = 0
            return False, window_count

        # 4. Threshold reached: remember the busiest count of this burst.
        if window_count > self.peak_count:
            self.peak_count = window_count

        # 5. Raise an alert only when the burst has not been alerted yet.
        if not self.alert_active:
            self.alert_active = True
            return True, window_count

        return False, window_count
```

| Method | What it does |
|---|---|
| `record_modification(event_time)` | Adds one `Modified` event, removes expired timestamps, returns `(alert_triggered, window_count)` |
| `current_count(now)` | Returns how many modifications are inside the window right now and re-arms the detector when the count drops below the threshold. The dashboard calls this every 100 ms, so expired timestamps are removed even when no new event arrives. |
| `_remove_old_events(now)` | Removes timestamps older than `now - window_seconds` from the left end of the deque |
| `reset()` | Forgets all events and alerts (used by Start Monitoring, Reset and the start of each simulation) |

Why a `deque`? Because we only ever add to the right end and remove from the left end, and a deque does both quickly. The timestamps are in time order, so we only have to check the left end.

### 9.2 `monitor.py` — watching the folder with Watchdog

`monitor.py` wraps the Watchdog library in two small classes and one helper function.

* `describe_event(event)` converts a raw Watchdog event into a simple `(event_type, file_name)` pair:
  * `created` → `Created`
  * `modified` → `Modified`
  * `deleted` → `Deleted`
  * `moved` → `Renamed` (shown as `old_name -> new_name`)
  * Folder events and noisy events such as `opened` / `closed` are ignored (`None, None`).
* `FolderEventHandler` is a Watchdog `FileSystemEventHandler`. Its `on_any_event` method calls `describe_event()` and forwards the result to a callback function together with the current time.
* `FolderMonitor` starts and stops the Watchdog `Observer`:

```python
self.observer = Observer()
# recursive=False -> only the dedicated test folder is watched,
# never its sub-folders or any other folder on the computer.
self.observer.schedule(handler, self.folder_path, recursive=False)
self.observer.start()
```

**Important:** Watchdog calls the event handler on a **background thread**. Tkinter widgets must only be changed from the main thread, so the callback in `main.py` does not touch the GUI — it only puts the event into a `queue.Queue`. The main thread reads that queue every 100 ms.

### 9.3 `simulator.py` — harmless "ransomware-like" activity

`simulator.py` never touches anything outside the test folder. Every path is built with `safe_path()`:

```python
def safe_path(folder, file_name):
    folder = os.path.abspath(folder)
    target = os.path.abspath(os.path.join(folder, file_name))
    if os.path.commonpath([folder, target]) != folder or target == folder:
        raise ValueError("Refusing to touch a file outside the test folder: " + target)
    return target
```

| Function | What it does |
|---|---|
| `safe_path(folder, file_name)` | Returns `folder/file_name` only if the result is inside `folder`; otherwise raises `ValueError` |
| `check_test_folder(folder)` | Refuses to work unless the folder is literally named `test_files` (extra safety net before a reset or simulation) |
| `create_baseline_files(folder)` | Creates five harmless dummy files (`welcome.txt`, `notes.txt`, `todo.txt`, `budget.txt`, `diary.txt`) if they do not exist |
| `list_files(folder)` | Returns the sorted names of files directly inside the folder |
| `reset_test_folder(folder)` | Deletes every file directly inside `test_files/` (sub-folders are left alone) and recreates the baseline files. Called on every launch, so each demo starts with a fresh folder of five dummy files |
| `remove_test_folder(folder, attempts=5, delay=0.1)` | Deletes the whole `test_files/` folder when the app closes. Only a folder literally named `test_files` is accepted; a missing folder counts as success; deletion is retried briefly on Windows in case a file is still locked |
| `simulate_ransomware(folder, should_stop=None, step_delay=0.01)` | Runs one harmless simulation and returns what it did |

**Folder lifecycle:** `SimulatorApp.__init__()` calls `reset_test_folder(self.test_folder)` on launch, so `test_files/` is always created fresh with the five baseline dummy files (leftovers from an interrupted earlier run are removed too). When the window closes, `on_close()` stops a running simulation, waits for its worker thread, stops the Watchdog monitor, saves the JSON log and calls `remove_test_folder(self.test_folder)` to delete the folder completely. As an extra safety net, `main()` also calls `cleanup_leftovers()` in a `finally` block, so the folder is removed even if the program is stopped with `Ctrl+C` or an error. The JSON logs in `logs/` are kept.

`simulate_ransomware()` performs four steps:

1. Removes leftover simulator files (`document_*.txt`, `document_*.locked`) from an earlier run.
2. Creates 50 dummy text files: `document_01.txt` … `document_50.txt`.
3. Overwrites each file's contents twice, quickly (100 plain-text writes).
4. Renames the first 10 files to `document_01.locked` … `document_10.locked`.

The default `step_delay` is 0.01 seconds after each file operation, so the whole simulation takes about 2–3 seconds and the activity is clearly visible in the log. Tests pass `step_delay=0` to run instantly. `should_stop` lets the user stop a running simulation by clicking Stop Monitoring.

### 9.4 `main.py` — the Tkinter dashboard

`main.py` is the only file that knows about the GUI. Its main class is `SimulatorApp`.

| Part | Responsibility |
|---|---|
| `_setup_window()` | Sets the title, sizes the window for the current display scaling and centres it in the desktop work area |
| `_setup_styles()` | Configures the ttk `clam` theme: dark buttons, table, scrollbar and progress bar |
| `_build_layout()` | Builds the single dashboard: header, buttons, four statistic cards, alert banner, live log table and footer |
| `_poll_queue()` | Runs every 100 ms on the main thread: handles queued events, updates the window meter and returns the status to NORMAL when the burst calms down |
| `_handle_file_event()` | Logs every event; for `Modified` events it updates the counter, calls `detector.record_modification()` and shows or updates the alert |
| `on_start()`, `on_stop()`, `on_simulate()`, `on_reset()`, `on_open_folder()` | The five button actions. `on_open_folder()` opens the real `test_files/` folder with `open_folder_in_file_manager()` (on Windows `os.startfile()` opens Windows File Explorer); if the folder was removed outside the app, it is recreated with the five dummy files first |
| `on_close()`, `cleanup_leftovers()` | Stop a running simulation and wait for it, stop the monitor, save the JSON log and delete `test_files/`. `main()` calls `cleanup_leftovers()` in a `finally` block so the folder is also removed after `Ctrl+C` or an error |
| `_start_new_log_file()`, `_save_log()` | Create and save the JSON log of the current session |

On startup, `SimulatorApp.__init__()` creates a fresh `test_files/` folder with the five dummy files via `reset_test_folder()`. The **Open Test Folder** button stays enabled while monitoring or simulating, so the folder can be watched in Explorer at any time.

**How a file event travels through the app:**

1. A file changes in `test_files/`.
2. Watchdog's background thread calls `on_file_event(event_type, file_name, time_stamp)` in `main.py`, which only does `self.event_queue.put(("file_event", (...)))`.
3. Every 100 ms, `_poll_queue()` takes the message out of the queue (on the main thread).
4. `_handle_file_event()` adds the event to the log table and to the JSON log.
5. If the event is `Modified`, the counter increases and the timestamp is passed to `detector.record_modification()`.
6. If the detector reports an alert, the suspicious events counter increases and the red banner appears. While the burst continues, the banner text is updated with the busiest count.
7. In every poll, `detector.current_count(time.time())` removes expired timestamps. When fewer than 10 modifications remain in the window, the security status returns to `NORMAL` and the detector is ready for the next burst.

**Threads:** the simulation runs on its own worker thread (`threading.Thread`) so the window stays responsive while files are being created. The simulation thread never touches widgets either — it reports progress through the same queue (`simulation_finished`, `simulation_error`).

**DPI awareness:** `enable_dpi_awareness()` asks Windows to draw the window sharply on scaled displays (125 %, 150 %, …). `get_work_area()` finds the desktop area without the taskbar so the window is centred and fully visible.

**Running as an .exe:** `get_base_folder()` returns the folder of `main.py` when running from source, and the folder containing `RansomwareSimulator.exe` when running as a frozen PyInstaller executable. That is why `test_files/` and `logs/` are always created next to the executable — and why `test_files/` is deleted again from that folder when the window closes.

---

## 10. Architecture and Flowchart

### 10.1 Architecture diagram

```
+---------------------------------------------------------------------------------+
|                                     main.py                                     |
|        Tkinter dashboard   |   queue.Queue (thread hand-off)   |   JSON log     |
+----------------+--------------------------+--------------------------+----------+
                 |                          ^                          |
     starts      |                          |  file events             |  calls for each
     simulator   |                          |  (polled every 100 ms)   |  Modified event
                 v                          |                          v
      +--------------------+       +--------------------+       +--------------------+
      |    simulator.py    |       |     monitor.py     |       |    detector.py     |
      |  harmless dummy    |       |  Watchdog observer |       |  rolling 5-second  |
      |  text activity     |       |  (background)      |       |  window; 10+ =     |
      +---------+----------+       +---------+----------+       |  alert + peak      |
                |                            |                  +--------------------+
                | writes / renames           | watches (recursive=False)
                v                            v
      +---------------------------------------------------------------------------------+
      |                         test_files/   (dedicated folder)                        |
      +---------------------------------------------------------------------------------+
```

**How to read the diagram:**

* `simulator.py` and `monitor.py` both work on `test_files/` — the simulator writes harmless files, the monitor watches them.
* `monitor.py` sends file events to `main.py` through a thread-safe queue.
* `main.py` passes the timestamp of every `Modified` event to `detector.py` and asks it, several times per second, how full the window is.
* When `detector.py` reports an alert, `main.py` shows the red banner and saves everything to the JSON log in `logs/`.
* `detector.py` never touches files, and the simulator never decides whether something is suspicious — each file has one clear job.
* `test_files/` itself is created fresh with five dummy files when the app starts, opened in Windows Explorer by the **Open Test Folder** button, and deleted when the app closes (the JSON logs in `logs/` stay).

### 10.2 Flowchart of the detection process

```mermaid
flowchart TD
    A([Start]) --> B{Monitoring on?}
    B -- No --> C[Show hint: click Start Monitoring] --> B
    B -- Yes --> D[File event arrives from Watchdog]
    D --> E[Add event to the live log and JSON log]
    E --> F{Event type = Modified?}
    F -- No --> E
    F -- Yes --> G[Increase file modification counter]
    G --> H[Add timestamp to the rolling window]
    H --> I[Remove timestamps older than 5 seconds]
    I --> J{Count in window >= 10?}
    J -- No --> K[Security status: NORMAL, no alert]
    J -- Yes --> L{Alert already active for this burst?}
    L -- No --> M[Increase suspicious events counter and create alert]
    L -- Yes --> N[Update alert with the busiest count so far]
    M --> N
    N --> O[Red alert banner + SUSPICIOUS status]
    O --> P{Window drops below 10?}
    P -- No --> O
    P -- Yes --> Q[Re-arm detector, status NORMAL, last alert stays visible]
    Q --> D
    K --> D
```

Plain-text version of the same flow:

```
Start -> Monitoring on? --No--> show hint
                 |Yes
                 v
        File event from Watchdog -> add to log
                 |
          Modified event? --No--> back to waiting for events
                 |Yes
                 v
        Add timestamp, remove timestamps older than 5 s
                 |
          Count >= 10? --No--> status NORMAL
                 |Yes
                 v
        First event of the burst? --> count a suspicious event, raise alert
                 |
                 v
        Show red banner (count, window, threshold) + status SUSPICIOUS
                 |
                 v
        Window drops below 10 -> re-arm detector, status NORMAL
```

---

## 11. The Harmless Ransomware Simulation

When you click **Simulate Ransomware** while monitoring is running:

| Step | What the simulator does | Watchdog events you will see |
|---|---|---|
| 1 | Removes leftover `document_*` files from an earlier run | `Deleted` (only on repeated runs) |
| 2 | Creates 50 dummy files `document_01.txt` … `document_50.txt` | `Created` and `Modified` |
| 3 | Overwrites each file's text twice (100 writes) | many `Modified` events |
| 4 | Renames 10 files to `document_01.locked` … `document_10.locked` | `Renamed` (and a `Modified` event from Windows) |

### Why it is safe

* **No encryption.** The only change is plain text: a line such as `document_07.txt - overwritten by the harmless simulator, pass 1`.
* **No personal folders.** Every path is created with `safe_path()` inside the dedicated `test_files/` folder. Paths containing `..` or pointing to other drives are refused.
* **Only its own files.** The simulator only creates, modifies and renames files whose names start with `document_`.
* **Reset guard.** `reset_test_folder()` refuses to run on a folder that is not literally named `test_files`.
* **Temporary folder.** `test_files/` is created fresh when the app starts and the whole folder is deleted when the app closes, so no dummy files are left behind. `remove_test_folder()` also refuses any folder not literally named `test_files`.
* **No network, no system changes.** Opening the folder in Explorer only displays it; nothing outside `test_files/` is modified.

### Why a simulation produced about 280 modifications from 100 writes

Watchdog reports **raw file system events**. On Windows, saving a file with `open(path, "w")` typically produces two `Modified` notifications (one when the file is opened/truncated and one when the data is written/closed). Renaming a file also produces `Modified` events on the new name. So the numbers on the dashboard are **events reported by Watchdog**, not the number of distinct files. This is explained in the alert text and in the JSON log. In the screenshot above the simulation produced **268** `Modified` events in the 5-second window.

### Repeatability

Each simulation starts by resetting the detector's window (and removing its own leftover files), so you can click **Simulate Ransomware** again immediately, even if the previous burst is still inside the 5-second window. Every click raises exactly one new suspicious event.

---

## 12. Activity Logs (JSON)

Every time monitoring starts, a new file is created in `logs/`:

```
logs/activity_2026-12-21_16-40-26.json
```

The file is updated while the session runs and is saved again when monitoring stops or the window closes. Example (taken from a real session; long event list shortened):

```json
{
  "session_started": "2026-12-21 16:40:26",
  "session_ended": "2026-12-21 16:40:42",
  "detection_rule": {
    "alert_threshold_modifications": 10,
    "window_seconds": 5.0
  },
  "events": [
    { "time": "16:40:39", "event": "Created",  "file": "document_01.txt" },
    { "time": "16:40:39", "event": "Modified", "file": "document_01.txt" },
    { "time": "16:40:39", "event": "Modified", "file": "document_01.txt" },
    { "time": "16:40:40", "event": "Renamed",  "file": "document_01.txt -> document_01.locked" }
  ],
  "alerts": [
    {
      "time": "16:40:40",
      "count_at_trigger": 10,
      "modifications_in_window": 280,
      "threshold": 10,
      "window_seconds": 5.0,
      "message": "Suspicious activity detected because 280 file modifications occurred within 5 seconds. This is significantly higher than the configured threshold of 10 modifications. ..."
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `session_started`, `session_ended` | When monitoring started and stopped |
| `detection_rule` | The rule that was active during the session |
| `events` | Every event shown in the live log: time, event type and file name |
| `alerts` | One entry per suspicious burst: time, count when the alert started (`count_at_trigger` = 10), the busiest count of the window (`modifications_in_window`), the threshold, the window length and the full message |

---

## 13. Testing

### 13.1 Automated tests (pytest)

```bash
python -m pytest -v
```

| Test file | Tests | What is checked |
|---|---|---|
| `tests/test_detector.py` | 11 | 9 modifications do not alert; 10 within 5 s do alert; old events expire; an event exactly 5 s old is still inside the window; a slow trickle never alerts; a 40-event burst raises one alert with peak 40; the detector re-arms after the window calms down; `current_count()` decays over time; `reset()` clears everything; rule parameters can be changed |
| `tests/test_simulator.py` | 19 | Baseline files are created and never overwritten; the simulation creates 50 files, performs 100 writes and renames 10 files; files outside the test folder are untouched; repeated simulations give the same result; early stop works; reset removes generated files and restores the baseline; sub-folders are left alone; `safe_path()` refuses `..`, absolute paths outside the folder and the folder itself; reset and simulation refuse folders not named `test_files`; `remove_test_folder()` deletes the whole folder including sub-folders, ignores a missing folder and refuses any other folder name |
| `tests/test_monitor.py` | 3 | Real Watchdog monitoring reports Created, Modified, Renamed and Deleted events; directories and sub-folders are ignored; start/stop work, can be called twice safely, and events after stopping are not reported |
| `tests/test_integration.py` | 2 | End-to-end (no GUI): the real simulator + real Watchdog monitor + real detector raise exactly one alert, and normal edits never raise an alert |

**Actual result of the last test run (Python 3.15.3, Windows, pytest 9.2.0):**

```text
platform win32 -- Python 3.15.3, pytest-9.2.0, pluggy-1.7.0
collected 35 items

tests/test_detector.py .......... (11 tests)  all PASSED
tests/test_integration.py .. (2 tests)        all PASSED
tests/test_monitor.py ... (3 tests)           all PASSED
tests/test_simulator.py ................... (19 tests)  all PASSED

============================= 35 passed in 7.47s ==============================
```

(Summary of the real verbose run — every test printed `PASSED`; the final line is copied exactly.)

### 13.2 GUI smoke test (drives the real window)

`tests/gui_smoke_test.py` opens the real dashboard, clicks the real buttons and checks the complete behaviour. It needs a desktop session.

```bash
python tests/gui_smoke_test.py
```

Scenarios covered: automatic creation of `test_files/` with the five dummy files on launch, initial state, clicking Simulate before Start, Reset while stopped, Open Test Folder opening the real folder (and recreating it if it went missing), Start Monitoring, normal edits below the threshold, first simulation, immediate second simulation, the 5-second calm-down back to NORMAL, Reset while monitoring, simulation after reset, Stop Monitoring (including `session_ended` in the JSON log), ignoring changes while stopped, restarting with a fresh log, closing the window (folder deleted, logs kept), and closing the window while a simulation is still running (folder still deleted).

**Actual result:** `TOTAL: 89 checks, 89 passed, 0 failed`.

### 13.3 Screenshot capture

`screenshots/capture_screenshots.py` launches the real application, performs the normal edits, clicks the real buttons (Start Monitoring, Reset Test Folder, Simulate Ransomware, Open Test Folder), and saves four PNG files with Pillow's `ImageGrab`: `main_dashboard.png`, `normal_monitoring.png`, `suspicious_alert.png` and `real_explorer_after_simulation.png` (the real Windows File Explorer window opened by the **Open Test Folder** button). The images in [Section 3](#3-screenshots-from-the-running-application) were produced by this script — no mockups or placeholders.

```bash
python screenshots/capture_screenshots.py
```

### 13.4 Windows executable test

The built `dist/RansomwareSimulator.exe` was copied to an empty folder and launched. Using simulated mouse clicks on the real window, the test confirmed **17 checks**: the window appears, `test_files/` and `logs/` are created next to the `.exe` with the five baseline files, clicking **Open Test Folder** opens the real Windows File Explorer window on `test_files` (both before and after the simulation), Start Monitoring creates a JSON log, Simulate Ransomware produces 55 files and one alert (peak 273 modifications and 333 events in the recorded run), Stop Monitoring writes `session_ended`, closing the window exits cleanly with code 0 and deletes `test_files/`, while the `logs/` folder with the JSON log is kept.

---

## 14. PowerPoint Presentation

A 12-slide, dark-themed presentation is included:

```
presentation/Ransomware_Behavior_Detection_Simulator.pptx
```

| Slide | Content |
|---|---|
| 1 | Project title, group details (editable fields), dashboard screenshot |
| 2 | Topic overview and importance |
| 3 | Problem identification |
| 4 | Aim and objectives |
| 5 | Existing methods and their limitations |
| 6 | Proposed solution (fresh test folder on launch, deleted on close, Open Test Folder) |
| 7 | Technologies and libraries |
| 8 | Architecture and flowchart |
| 9 | Actual application screenshots and sample output |
| 10 | Advantages and limitations (including the automatic test-folder cleanup) |
| 11 | Summary, learning outcomes and references |
| 12 | Thank You |

**Editable fields:** on slide 1 (and a short line on slide 12) the group number, student names, roll numbers, course and guide are blank lines — simply click the text box and type your details.

The presentation is generated by `presentation/build_presentation.py` using `python-pptx`, so you can rebuild it after editing the script:

```bash
pip install python-pptx
python presentation/build_presentation.py
```

---

## 15. Building the Windows Executable

### On a Windows PC

```bash
pip install -r requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name RansomwareSimulator --icon assets/icon.ico main.py
```

* `--onefile` puts Python, the code and Watchdog into a single `.exe`.
* `--windowed` hides the console window.
* `--icon assets/icon.ico` sets the executable icon.
* The result is `dist/RansomwareSimulator.exe` (about 12.6 MB).

The executable creates a fresh `test_files/` folder and `logs/` next to itself at runtime, so it should be placed in a writable folder. When the window is closed, `test_files/` is deleted again; the JSON logs in `logs/` stay.

### On GitHub (Windows runner)

The workflow `.github/workflows/build-windows.yml` runs on every push to `main`, on version tags and on manual dispatch. It installs the dependencies, runs the tests, builds `RansomwareSimulator.exe` on a `windows-latest` runner and uploads it as a downloadable artifact.

### Release

The built executable (13,225,452 bytes, SHA-256 `26F8C5AEC02AF8D72D196EBC787A731BCC0494B3CFE0BA61819B6E46FECC67EF`) is attached to the **[v1.1.0 GitHub Release](https://github.com/Max6079/ransomware-behavior-detection-simulator/releases/tag/v1.1.0)**:

* Release page: <https://github.com/Max6079/ransomware-behavior-detection-simulator/releases/tag/v1.1.0>
* Direct download: <https://github.com/Max6079/ransomware-behavior-detection-simulator/releases/download/v1.1.0/RansomwareSimulator.exe>
* Repository: <https://github.com/Max6079/ransomware-behavior-detection-simulator>

> `v1.0.0` was the first release. `v1.1.0` adds the automatic `test_files/` lifecycle (fresh dummy folder on launch, deleted on close) and the **Open Test Folder** button that opens the real folder in Windows File Explorer.

---

## 16. How to Explain This Project in a Viva

### The 60-second explanation

> "Ransomware typically modifies many files very quickly. My project demonstrates behaviour-based detection: instead of looking for a known virus signature, it watches *what happens* in a dedicated folder. When the app starts it creates a fresh `test_files/` folder with five harmless dummy files, and it deletes that folder again when the app closes. `monitor.py` uses the Watchdog library to report every created, modified, deleted and renamed file. `main.py` receives those events through a thread-safe queue and passes the timestamp of every `Modified` event to `detector.py`. The detector keeps a rolling 5-second window of timestamps: it adds the new timestamp, removes anything older than 5 seconds, and counts what is left. If the count reaches 10, it raises an alert. The dashboard then shows a red banner explaining exactly why the alert happened, for example '268 file modifications occurred within 5 seconds, which is above the threshold of 10'. To demonstrate it safely, `simulator.py` creates 50 dummy text files, overwrites them twice and renames 10 of them to `.locked` — all in plain text, only inside `test_files/`. The Open Test Folder button opens that real folder in Windows Explorer so you can watch the files change. After 5 calm seconds the window empties and the detector re-arms. It is a teaching demonstration, not a complete antivirus, because legitimate software can also modify many files quickly."

### If the examiner asks you to show the core logic

Open `detector.py` and point to `record_modification()`:

1. `self.modification_times.append(event_time)` — add the new event.
2. `self._remove_old_events(event_time)` — drop everything older than 5 seconds.
3. `window_count = len(self.modification_times)` — count the events in the window.
4. `if window_count >= self.threshold:` — alert once per burst and remember the peak.

### If the examiner asks you to change the rule

Change the two constants at the top of `detector.py`:

```python
ALERT_THRESHOLD = 10   # try 5 or 20
WINDOW_SECONDS = 5.0   # try 3.0 or 10.0
```

The dashboard reads these values, so the rule card, the progress bar, the alert text and the JSON log update automatically. The tests in `tests/test_detector.py` check the default rule, so update them if you change the defaults.

### If the examiner asks about the test folder

Explain the three moments in the folder's life:

1. **On launch:** `SimulatorApp.__init__()` calls `reset_test_folder(self.test_folder)`. This creates `test_files/` next to `main.py` (or next to the `.exe`) and writes five harmless dummy text files. Any leftover files from an interrupted earlier run are removed, so every demo starts from the same clean state.
2. **While running:** the simulator writes only inside this folder, Watchdog watches only this folder, and **Open Test Folder** calls `open_folder_in_file_manager()`, which uses `os.startfile()` on Windows to open the real folder in File Explorer. If the folder was deleted outside the app, it is recreated first. The button stays enabled during monitoring and simulation, so the examiner can watch the files appear and turn into `.locked` files live.
3. **On close:** `on_close()` sets the stop flag for the simulation, waits for the worker thread with `join(timeout=5)`, stops the Watchdog monitor, saves the JSON log, and then calls `remove_test_folder()`. That function checks the folder is literally named `test_files`, deletes it with `shutil.rmtree()` and retries briefly on Windows in case a file is still locked. `main()` also calls `cleanup_leftovers()` in a `finally` block, so the folder is removed even if the app is stopped with `Ctrl+C`. The JSON logs in `logs/` are kept; the dummy files are not.

### Points that make your explanation strong

* **Why a rolling window and not a fixed 5-second bucket?** A fixed bucket has boundary problems (events at 4.9 s and 5.1 s fall into different buckets). A rolling window always describes the last 5 seconds, so a burst can never "hide" at a boundary.
* **Why only `Modified` events?** The rule is about file modifications. Creations, deletions and renames are still logged and shown so you can see the full picture, and the simulator's renames show typical ransomware behaviour, but they do not inflate the modification count.
* **Why a queue?** Watchdog and the simulator run on background threads; Tkinter must only be updated from the main thread. A `queue.Queue` is the thread-safe bridge. The main thread polls it every 100 ms with `root.after()`.
* **Why is the simulation harmless?** Only plain text is written; every path goes through `safe_path()` which refuses anything outside `test_files/`; only files starting with `document_` are touched; reset and folder removal refuse folders not named `test_files`; the test folder is created fresh on launch and deleted on close; nothing is encrypted and no network or system settings are used.
* **What are the limitations?** One fixed rule, counts events rather than unique files, cannot tell which program made the changes, cannot block anything, and would also alert on legitimate bulk changes such as backups or installers.

---

## 17. Likely Viva Questions and Simple Answers

**Q1. What is ransomware?**
It is malicious software that blocks access to files or a computer, usually by encrypting files, and demands a payment (ransom) to unlock them.

**Q2. What is behaviour-based detection?**
It is detection based on *what* a program or a user does — for example modifying many files in a short time — instead of matching known code patterns (signatures).

**Q3. Why did you choose the rule "10 modifications in 5 seconds"?**
It is a simple demonstration threshold. Normal editing produces only a few modifications, while a bulk modification burst clearly crosses 10 within 5 seconds. It is easy to understand, easy to test and not a universal standard.

**Q4. How does the rolling window work?**
The detector stores a timestamp for every `Modified` event. For each new event it adds the timestamp, removes timestamps older than 5 seconds from the front of the deque, and the remaining length is the count inside the window.

**Q5. Why is a rolling window better than a fixed counter that resets every 5 seconds?**
With fixed buckets, events just before and just after a boundary land in different buckets and a real burst could be missed. A rolling window always looks at exactly the last 5 seconds.

**Q6. What does the Watchdog library do?**
It uses the operating system's file watching features to report file system events (created, modified, deleted, moved) for a folder, on a background thread.

**Q7. Why do you use a `queue.Queue`?**
Watchdog and the simulation run on background threads, while Tkinter widgets may only be changed from the main thread. The queue safely carries events from those threads to the main thread, which reads it every 100 ms.

**Q8. Which events count towards the threshold?**
Only `Modified` events. Created, deleted and renamed events are logged and displayed, but the rule counts modifications only.

**Q9. Your simulation writes 100 times, but the counter shows about 280. Why?**
Watchdog reports raw file system events. On Windows, one save can produce two `Modified` notifications (for example when the file is opened/truncated and when it is written/closed), and renaming also causes `Modified` events. The counter therefore counts events, not unique files.

**Q10. What happens after the burst ends?**
As time passes, timestamps leave the 5-second window. When fewer than 10 modifications remain, the detector re-arms and the security status returns to `NORMAL`. The last alert message stays visible so the user can still read it.

**Q11. Why does the second simulation work immediately even though the first burst was less than 5 seconds ago?**
Each simulation resets the detection window when it starts, so every run is independent and repeatable. The suspicious events counter keeps increasing (1, 2, 3, …).

**Q12. How do you make sure the simulator never touches real files?**
All file paths go through `safe_path()`, which checks that the target is inside `test_files/` and refuses anything else. The simulator only creates or changes files whose names start with `document_`. `reset_test_folder()` and `remove_test_folder()` refuse to run on any folder that is not named `test_files`. Only plain text is written, and the folder is created fresh on launch and deleted on close.

**Q13. What does "renaming to `.locked`" demonstrate?**
Real ransomware often appends an extension to encrypted files. Renaming ten files shows that the monitor detects and logs rename events too, without doing anything harmful.

**Q14. What is stored in the JSON log?**
The session start and end time, the detection rule, every event (time, event type, file) and every alert (time, count at trigger, busiest count in the window, threshold, window length and the full message).

**Q15. Is this a complete antivirus?**
No. It is a small educational demonstration. It uses one fixed rule, cannot identify the responsible program, cannot block or undo changes, and legitimate software such as backup tools, sync clients or installers would trigger the same alert.

**Q16. How would you improve it in the future?**
For example: configurable threshold and window from the interface, monitoring several folders recursively, recording which process changed a file, checking file entropy (encrypted data looks random), using decoy/canary files, sending desktop notifications, and computing a modification rate per second.

**Q17. How is the Windows executable built?**
With PyInstaller: `pyinstaller --onefile --windowed --name RansomwareSimulator --icon assets/icon.ico main.py`. It bundles Python, the code and Watchdog into one `.exe` and hides the console window. A GitHub Actions workflow with a Windows runner can rebuild it automatically.

**Q18. Where are `test_files/` and `logs/` created when the `.exe` runs, and what happens to them when it closes?**
Both are created next to the executable. `get_base_folder()` returns the `.exe` folder when the app is frozen and the source folder when it runs as a script. On launch `test_files/` is created fresh with five dummy files; when the window closes, `on_close()` stops the simulation and monitor, waits for the worker thread, saves the JSON log and deletes the whole `test_files/` folder. The `logs/` folder and its JSON files are kept.

**Q19. Why did you use the ttk `clam` theme?**
Tkinter's default Windows theme does not allow custom colours on buttons and tables. The `clam` theme lets the app use the dark cybersecurity colours consistently.

**Q20. What happens if you click Simulate Ransomware before Start Monitoring?**
The simulator does not run. The banner tells the user to click Start Monitoring first, because the monitor must be running to detect the changes.

**Q21. What is the difference between a signature-based and a behaviour-based approach?**
Signature-based detection compares files with a database of known malware patterns, so it can miss new or modified malware. Behaviour-based detection watches actions, such as a burst of file modifications, which can be noticed even when the malware itself is unknown.

**Q22. How did you test the project?**
With 35 automated pytest tests (detector, simulator safety and folder cleanup, real Watchdog monitoring, end-to-end flow), an 89-check GUI smoke test that drives the real window (including folder creation on launch, the Open Test Folder button and folder deletion on close), and a 17-check test of the built `.exe` using real mouse clicks, which also verified that the real Windows Explorer window opens and that `test_files/` is deleted when the app closes.

**Q23. How does the "Open Test Folder" button work?**
`on_open_folder()` calls `open_folder_in_file_manager(self.test_folder)`. On Windows this uses `os.startfile(folder)`, which opens the real `test_files/` folder in Windows File Explorer; other systems use `open` (macOS) or `xdg-open` (Linux). If the folder was removed outside the app, it is recreated with the five dummy files first. The button stays enabled during monitoring and simulation, so the files can be watched changing live.

**Q24. Why delete the test folder on close instead of leaving it?**
It keeps the computer clean (no leftover dummy `.txt` and `.locked` files), guarantees that every launch starts from the same five baseline files, and avoids stale files from an interrupted run. Only the JSON logs in `logs/`, which are useful evidence for the viva, are kept.

---

## 18. Advantages and Limitations

### Advantages

* **Simple and transparent** — the whole detection logic is one small class in `detector.py`.
* **Safe** — harmless plain-text simulation; no encryption; only the dedicated test folder is used.
* **Real events** — uses actual Watchdog file system events, not simulated numbers.
* **Explainable alerts** — every alert states the count, the window and the threshold, and reminds the user that legitimate software can behave similarly.
* **Complete small workflow** — live log, counters, status, JSON logs, reset and repeatable simulation in one window.
* **Automatic cleanup** — a fresh `test_files/` folder is created on launch and deleted on close, so no dummy files are left behind.
* **Visible and real** — **Open Test Folder** opens the actual folder in Windows Explorer, so the files and their `.locked` versions can be watched while the simulation runs.
* **Portable** — runs from source or as a single Windows `.exe`.
* **Tested** — 35 automated tests plus GUI and executable checks.

### Limitations

* The rule (10 modifications in 5 seconds) is fixed in code and is a demonstration rule, not a detection standard.
* It counts events, not unique files; one save can produce several events.
* Legitimate bulk changes (backup, cloud sync, installer, extracting an archive) would also trigger an alert.
* It cannot tell *which program* modified the files.
* It monitors one folder, non-recursively, and only while the app is running.
* It does not block, quarantine or recover anything.
* It is not a replacement for antivirus or endpoint detection software.

---

## 19. References

1. Python Software Foundation — *The Python Tutorial* and *Python Standard Library* (tkinter, json, queue, threading, collections): <https://docs.python.org/3/>
2. Watchdog — *Python API Documentation* (file system event monitoring): <https://python-watchdog.readthedocs.io/>
3. Python Software Foundation — *tkinter — Python interface to Tcl/Tk* and *ttk*: <https://docs.python.org/3/library/tkinter.html>
4. PyInstaller — *PyInstaller Manual*: <https://pyinstaller.org/en/stable/>
5. python-pptx — *python-pptx Documentation*: <https://python-pptx.readthedocs.io/>
6. MITRE ATT&CK — *Data Encrypted for Impact (T1486)*: <https://attack.mitre.org/techniques/T1486/>
7. CISA — *StopRansomware Guide*: <https://www.cisa.gov/stopransomware>
8. pytest — *pytest Documentation*: <https://docs.pytest.org/>

---

*Built as a college mini-project to show, step by step, how a simple behaviour-based ransomware detector works.*
