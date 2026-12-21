"""Tests for the detection rule in detector.py (no GUI, no files needed)."""

from detector import ALERT_THRESHOLD, WINDOW_SECONDS, ModificationDetector


def test_default_rule_is_ten_modifications_in_five_seconds():
    detector = ModificationDetector()
    assert detector.threshold == 10
    assert detector.window_seconds == 5.0
    assert ALERT_THRESHOLD == 10
    assert WINDOW_SECONDS == 5.0


def test_nine_modifications_do_not_trigger_an_alert():
    detector = ModificationDetector()
    for number in range(9):
        triggered, count = detector.record_modification(100.0 + number * 0.1)

    assert triggered is False
    assert count == 9
    assert detector.alert_active is False
    assert detector.peak_count == 0


def test_ten_modifications_within_five_seconds_trigger_one_alert():
    detector = ModificationDetector()
    results = [detector.record_modification(100.0 + number * 0.1) for number in range(10)]

    triggered_list = [triggered for triggered, _ in results]
    assert triggered_list == [False] * 9 + [True]
    assert results[-1][1] == 10
    assert detector.alert_active is True
    assert detector.peak_count == 10


def test_old_events_leave_the_rolling_window():
    detector = ModificationDetector()

    # Nine events between t=100.0 and t=100.8
    for number in range(9):
        detector.record_modification(100.0 + number * 0.1)

    # At t=106.0 the cutoff is 101.0, so all nine old events have expired.
    triggered, count = detector.record_modification(106.0)

    assert triggered is False
    assert count == 1
    assert detector.alert_active is False


def test_an_event_exactly_five_seconds_old_is_still_inside_the_window():
    detector = ModificationDetector()
    for number in range(9):
        detector.record_modification(100.0 + number * 0.5)  # 100.0 ... 104.0

    # t=105.0 -> cutoff is 100.0. The event at exactly 100.0 is not older
    # than the window, so 9 old + 1 new = 10 events -> alert.
    triggered, count = detector.record_modification(105.0)

    assert triggered is True
    assert count == 10

    # A tiny moment later the oldest event has expired.
    assert detector.current_count(105.1) == 9


def test_slow_trickle_never_triggers_an_alert():
    detector = ModificationDetector()
    # One modification every 1.5 seconds: at most 4 fit inside 5 seconds.
    for number in range(20):
        triggered, count = detector.record_modification(200.0 + number * 1.5)
        assert triggered is False
        assert count <= 4


def test_burst_raises_only_one_alert_and_tracks_the_peak():
    detector = ModificationDetector()
    trigger_counts = []

    for number in range(40):
        triggered, count = detector.record_modification(300.0 + number * 0.01)
        if triggered:
            trigger_counts.append(count)

    assert trigger_counts == [10]      # only one alert for the whole burst
    assert detector.peak_count == 40   # the busiest moment is remembered
    assert detector.alert_active is True


def test_detector_rearms_after_the_window_calms_down():
    detector = ModificationDetector()
    for number in range(15):
        detector.record_modification(400.0 + number * 0.01)
    assert detector.alert_active is True

    # More than 5 seconds later the window is empty and the alert is over.
    assert detector.current_count(406.0) == 0
    assert detector.alert_active is False
    assert detector.peak_count == 0

    # A new burst raises a new alert.
    trigger_counts = []
    for number in range(12):
        triggered, count = detector.record_modification(420.0 + number * 0.01)
        if triggered:
            trigger_counts.append(count)
    assert trigger_counts == [10]
    assert detector.peak_count == 12


def test_current_count_decays_as_events_expire():
    detector = ModificationDetector()
    for moment in (50.0, 51.0, 52.0, 53.0):
        detector.record_modification(moment)

    assert detector.current_count(54.0) == 4    # cutoff 49.0 -> all four remain
    assert detector.current_count(55.5) == 3    # cutoff 50.5 -> 51, 52, 53
    assert detector.current_count(57.1) == 1    # cutoff 52.1 -> only 53
    assert detector.current_count(58.5) == 0    # cutoff 53.5 -> none


def test_reset_forgets_everything():
    detector = ModificationDetector()
    for number in range(20):
        detector.record_modification(500.0 + number * 0.01)
    assert detector.alert_active is True

    detector.reset()

    assert len(detector.modification_times) == 0
    assert detector.alert_active is False
    assert detector.peak_count == 0
    assert detector.current_count(500.1) == 0


def test_rule_parameters_can_be_changed():
    detector = ModificationDetector(threshold=3, window_seconds=1.0)
    first = detector.record_modification(10.0)
    second = detector.record_modification(10.4)
    third = detector.record_modification(10.9)

    assert first == (False, 1)
    assert second == (False, 2)
    assert third == (True, 3)
