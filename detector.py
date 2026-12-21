"""
detector.py
-----------
The detection rule of the project lives in this file.

Simple rule
~~~~~~~~~~~
If 10 or more file modification events happen within the last 5 seconds,
raise a suspicious activity alert.

How the rolling 5-second window works
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
We keep a deque (a list that we can add to and remove from quickly) of
timestamps - one timestamp for every "Modified" event.  Whenever a new
modification arrives we:

1. Add its timestamp to the right end of the deque.
2. Remove every timestamp from the left end that is older than 5 seconds.
3. Count how many timestamps are left.

That count is "the number of modifications in the last 5 seconds".
Because old timestamps fall out of the window automatically, the window
"rolls" forward with time.  No timer is needed to reset the counter.

Alert state
~~~~~~~~~~~
An alert is raised only once per burst, not once per event.  While the
burst continues, ``peak_count`` remembers the highest number of
modifications that were inside the window.  When the burst calms down
(fewer than ``threshold`` events left in the window) the detector
re-arms itself and can raise a fresh alert for the next burst.
"""

from collections import deque
import time

ALERT_THRESHOLD = 10   # number of modifications needed to raise an alert
WINDOW_SECONDS = 5.0   # length of the rolling time window, in seconds


class ModificationDetector:
    """Counts file modification events in a rolling time window."""

    def __init__(self, threshold=ALERT_THRESHOLD, window_seconds=WINDOW_SECONDS):
        self.threshold = threshold
        self.window_seconds = window_seconds
        self.modification_times = deque()  # timestamps inside the window
        self.alert_active = False          # True while a burst is being alerted
        self.peak_count = 0                # busiest window count of this burst

    def record_modification(self, event_time=None):
        """Record one file modification event.

        Returns (alert_triggered, window_count).
        ``alert_triggered`` is True only for the event that starts a new
        alert.  The following events of the same burst return False but
        still increase ``peak_count``.
        """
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

    def current_count(self, now=None):
        """Return how many modifications are inside the window right now.

        The dashboard calls this a few times per second, even when no new
        file event arrives, so that expired timestamps are removed in time
        and the status can return to NORMAL after a burst.
        """
        if now is None:
            now = time.time()

        self._remove_old_events(now)
        window_count = len(self.modification_times)

        # If the window has calmed down, the next burst may alert again.
        if window_count < self.threshold:
            self.alert_active = False
            self.peak_count = 0

        return window_count

    def _remove_old_events(self, now):
        """Remove timestamps that are older than the rolling window."""
        cutoff = now - self.window_seconds
        # The deque is sorted by time, so we only have to look at the left end.
        while self.modification_times and self.modification_times[0] < cutoff:
            self.modification_times.popleft()

    def reset(self):
        """Forget every recorded event and alert."""
        self.modification_times.clear()
        self.alert_active = False
        self.peak_count = 0
