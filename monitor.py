"""
monitor.py
----------
Watches ONE folder with the Watchdog library and reports file events.

Watchdog runs its observer on a background thread.  Our event handler is
called on that thread, so it must not touch Tkinter widgets directly.
Instead it forwards every event to a callback function.  In main.py that
callback puts the event into a thread-safe queue, and the GUI thread reads
the queue every 100 milliseconds.

Four kinds of file events are reported:
    Created, Modified, Deleted and Renamed (Watchdog calls it "moved").
"""

import os
import time

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


def describe_event(event):
    """Convert a Watchdog event into (event_type, file_name).

    Returns (None, None) for events we do not want to show, such as
    directory changes or "opened" / "closed" notifications.
    """
    # We only care about files, not folders.
    if event.is_directory:
        return None, None

    if event.event_type == "created":
        return "Created", os.path.basename(event.src_path)

    if event.event_type == "modified":
        return "Modified", os.path.basename(event.src_path)

    if event.event_type == "deleted":
        return "Deleted", os.path.basename(event.src_path)

    if event.event_type == "moved":
        # A rename is reported as "moved": old path -> new path.
        old_name = os.path.basename(event.src_path)
        new_name = os.path.basename(event.dest_path)
        return "Renamed", old_name + " -> " + new_name

    return None, None


class FolderEventHandler(FileSystemEventHandler):
    """Turns raw Watchdog events into simple callback calls."""

    def __init__(self, on_file_event):
        super().__init__()
        self.on_file_event = on_file_event

    def on_any_event(self, event):
        # Watchdog calls this method for every event type (created,
        # modified, deleted, moved, opened, closed, ...).
        event_type, file_name = describe_event(event)
        if event_type is not None:
            self.on_file_event(event_type, file_name, time.time())


class FolderMonitor:
    """Starts and stops a Watchdog observer for a single folder."""

    def __init__(self, folder_path, on_file_event):
        self.folder_path = os.path.abspath(folder_path)
        self.on_file_event = on_file_event
        self.observer = None
        self.is_running = False

    def start(self):
        """Start watching the folder. Does nothing if already running."""
        if self.is_running:
            return

        os.makedirs(self.folder_path, exist_ok=True)
        handler = FolderEventHandler(self.on_file_event)

        self.observer = Observer()
        # recursive=False -> only the dedicated test folder is watched,
        # never its sub-folders or any other folder on the computer.
        self.observer.schedule(handler, self.folder_path, recursive=False)
        self.observer.start()
        self.is_running = True

    def stop(self):
        """Stop watching the folder. Does nothing if already stopped."""
        if not self.is_running:
            return

        self.observer.stop()
        self.observer.join(timeout=2)  # wait for the background thread to end
        self.observer = None
        self.is_running = False
