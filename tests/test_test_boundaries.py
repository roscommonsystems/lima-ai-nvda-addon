"""Exercise real narration lifecycle logic with only its external timer boundary replaced."""

from types import SimpleNamespace
import urllib.request

import pytest
import webnarration


def test_stop_cancels_the_scheduled_callback(manual_timers):
	narrator = webnarration.WebNarrator(None, None, lambda: "token", lambda text: None)
	narrator.start()
	pending = manual_timers[-1]
	assert pending.started
	narrator.stop()
	assert pending.cancelled, "stopping must cancel the pending narration callback"
	assert not narrator.is_active


def test_a_callback_already_queued_when_stopped_does_not_capture_or_reschedule(manual_timers):
	captured = []
	capture = SimpleNamespace(foreground_window_title=lambda: captured.append(True))
	narrator = webnarration.WebNarrator(capture, None, lambda: "token", lambda text: None)
	narrator.start()
	pending = manual_timers[-1]
	narrator.stop()
	# A cancellation can race a timer callback already queued by the real scheduler.
	pending.callback()
	assert captured == [], "stopped narration must not touch the user's screen"
	assert len(manual_timers) == 1, "a late callback must not restart the worker"


def test_a_normal_tick_checks_the_browser_and_schedules_the_next_tick(manual_timers):
	checked = []
	capture = SimpleNamespace(
		foreground_window_title=lambda: "Notepad",
		is_browser_title=lambda title: checked.append(title) or False,
	)
	narrator = webnarration.WebNarrator(capture, None, lambda: "token", lambda text: None)
	narrator.start()
	manual_timers[0].callback()
	assert checked == ["Notepad"]
	assert len(manual_timers) == 2
	assert manual_timers[1].started
	narrator.stop()


def test_unsubstituted_http_fails_at_the_test_boundary():
	with pytest.raises(AssertionError, match="HTTP.*forbidden"):
		urllib.request.urlopen("https://unit-test.invalid/")
