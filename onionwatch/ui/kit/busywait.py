"""answering(widget, work): run something slow (saving a big picture) on a thread and
wait for it here, while the window keeps painting and Windows keeps getting answers.

The caller stays as simple as with a plain call, and nothing can change under it:
clicks, keys and the window's X wait until the work is done, as they did when it held
the window up. Quitting from the tray menu isn't input, so that is held back as well
and done right after: what's being saved is never lost to it."""
from __future__ import annotations

import threading
from collections.abc import Callable

from PySide6.QtCore import QEvent, QEventLoop, QObject, Qt, QTimer
from PySide6.QtWidgets import QApplication, QWidget

from onionwatch.ui.kit.later import later

QUICK_S = 0.05      # most work is done by then: no wait cursor, no events in between
POLL_MS = 10        # how often it looks whether the work is done


class _HoldClose(QObject):
    """Keeps a window from closing, and remembers that it was asked to."""
    held = False

    def eventFilter(self, _obj, ev):
        if ev.type() != QEvent.Type.Close:
            return False
        ev.ignore()
        self.held = True
        return True


def answering[T](widget: QWidget, work: Callable[[], T]) -> T:
    """What `work()` returns (or raises), run on a thread; `widget`'s window keeps
    painting meanwhile. `work` mustn't touch widgets or QPixmaps."""
    got: list[T] = []
    failed: list[BaseException] = []
    done = threading.Event()

    def run():
        try:
            got.append(work())
        except BaseException as e:  # noqa: BLE001 - raised again below, for the caller
            failed.append(e)
        finally:
            done.set()

    # not a daemon: a quit waits for it, so a picture is never left half written
    thread = threading.Thread(target=run, name="onionwatch-busy")
    thread.start()
    if not done.wait(QUICK_S):
        _keep_painting(widget.window(), done)
    thread.join()
    if failed:
        raise failed[0]
    return got[0]


def _keep_painting(win: QWidget, done: threading.Event):
    hold = _HoldClose()
    win.installEventFilter(hold)
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: loop.quit() if done.is_set() else None)
    timer.start(POLL_MS)
    try:
        loop.exec(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    finally:
        timer.stop()
        QApplication.restoreOverrideCursor()
        win.removeEventFilter(hold)
    if hold.held:
        later(0, win, win.close)
