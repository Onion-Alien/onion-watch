"""later(ms, widget, fn): run `fn` once after `ms`, unless `widget` is gone by then.

Instead of `QTimer.singleShot(0, widget, lambda: …)`: when the widget is freed before
a 0 ms single shot runs, Qt drops the call but PySide never lets go of the lambda, and
everything it holds (a whole Triggers tab, inside Onion Board after the add-on is
removed) stays in memory for good. Here the timer is the widget's child: it goes with
the widget, and the lambda with it."""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, Qt, QTimer


class _Later(QTimer):
    def __init__(self, ms: int, owner: QObject, fn: Callable[[], object]):
        super().__init__(owner)
        self.setSingleShot(True)
        if ms < 2000:   # as QTimer.singleShot picks it: short waits to the millisecond
            self.setTimerType(Qt.TimerType.PreciseTimer)
        self._fn: Callable[[], object] | None = fn
        self.timeout.connect(self._run)
        self.start(max(0, int(ms)))

    def _run(self):
        fn, self._fn = self._fn, None
        self.deleteLater()
        if fn is not None:
            fn()


def later(ms: int, owner: QObject, fn: Callable[[], object]) -> None:
    """Call `fn()` in `ms` milliseconds, or never if `owner` is freed (or its timers
    stopped) first."""
    _Later(ms, owner, fn)
