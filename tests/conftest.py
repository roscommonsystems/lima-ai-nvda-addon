import os
from pathlib import Path
import sys
from types import SimpleNamespace
import urllib.request

import pytest

_LIMA_DIR = os.path.abspath(
	os.path.join(os.path.dirname(__file__), "..", "addon", "globalPlugins", "lima")
)
if _LIMA_DIR not in sys.path:
	sys.path.insert(0, _LIMA_DIR)


_NETWORK_GUARD = pytest.MonkeyPatch()


def _deny_http(*args, **kwargs):
	raise AssertionError("unit tests must inject an HTTP opener; real HTTP is forbidden")


def pytest_configure(config):
	# Install before test-module imports, not just in a happy-path fixture.
	_NETWORK_GUARD.setattr(urllib.request, "urlopen", _deny_http)


def pytest_unconfigure(config):
	_NETWORK_GUARD.undo()


@pytest.fixture(autouse=True)
def candidate_modules():
	# A green installed/deployed module is not evidence about this checkout.
	for name in ("announcements", "auth", "capture", "signup", "uielements", "usage", "vision", "webnarration"):
		module = sys.modules.get(name)
		if module is not None:
			assert Path(module.__file__).resolve().is_relative_to(Path(_LIMA_DIR)), name


@pytest.fixture(autouse=True)
def manual_timers(monkeypatch):
	"""Record scheduled/cancelled callbacks without creating daemon threads or sleeping."""
	import webnarration

	timers = []

	class Timer:
		def __init__(self, interval, callback):
			self.interval = interval
			self.callback = callback
			self.started = False
			self.cancelled = False
			timers.append(self)

		def start(self):
			self.started = True

		def cancel(self):
			self.cancelled = True

	# Substitute at this module's dependency boundary, not all of threading globally.
	monkeypatch.setattr(webnarration, "threading", SimpleNamespace(Timer=Timer))
	yield timers
	for timer in timers:
		timer.cancel()
