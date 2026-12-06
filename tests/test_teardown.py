"""The Triggers tab inside Onion Board lets go of everything once shut down: the board
removes and re-adds the add-on, and a tab still held by a timer, a thread or a callback
stays in memory, or is called after Qt has freed its widgets (that crashed the board:
a lambda on the Settings tab's scroll bar ran on a deleted bar). Stand-in board and
screens; nothing is shown or heard."""
import gc
import sys
import weakref

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtWidgets import QFileDialog, QWidget

from fakehost import FakeHost
from test_ui import FakeGrabber, W, H, as_qimage, banner, scene

from onionwatch import board, i18n
from onionwatch.engine import screenwatch as sw
from onionwatch.engine.screenwatch import Monitor
from onionwatch.ui.kit import theme
from onionwatch.ui.triggers.triggerspanel import TriggersTab


def test_a_scroll_bar_announcing_a_range_mid_teardown_is_ignored(qapp, tmp_path, monkeypatch):
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: errors.append(a))
    tab = board.create(FakeHost(tmp_path / "board"))
    try:
        for area, body in ((tab.pages.settings, tab.pages.settings.widget()),
                           (tab.panel.scroll, tab.panel.list)):
            shiboken6.delete(body)          # what Qt frees first as a tab goes
            area.verticalScrollBar().rangeChanged.emit(0, 50)
            area.verticalScrollBar().rangeChanged.emit(0, 0)
        assert errors == []
    finally:
        tab.shutdown()
        theme.set_current(theme.DEFAULT)


def test_a_shut_down_tab_is_freed_and_never_called_back(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(sw, "monitors", lambda: [Monitor(0, 0, W, H, True)])
    monkeypatch.setattr(sw, "open_grabber", FakeGrabber)
    monkeypatch.setattr(sw, "WORK_WIDTH", W)
    FakeGrabber.frames = [scene(1)]
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: errors.append(a))
    called = []
    monkeypatch.setattr(TriggersTab, "_sound_added", lambda self, tid, sid: called.append(sid))
    sound = tmp_path / "beep.wav"
    sound.write_bytes(b"")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(sound), ""))

    host = FakeHost(tmp_path / "board")
    page = QWidget()
    page.resize(900, 600)
    tab = board.create(host, parent=page)
    panel = tab.panel
    panel._new(as_qimage(banner()), "One")
    panel.set_watching(True)
    for _ in range(5):
        qapp.processEvents()
    assert panel.watcher._thread is not None                   # its thread is running
    # a sound picked on a card that the board is still adding when the tab goes
    panel._choose_sound_file(next(iter(panel.rows.values())))
    assert len(host.adding) == 1

    tab.shutdown()
    assert panel.watcher._thread is None                       # the watcher's thread ended
    assert not any(t.isActive() for t in tab.findChildren(QTimer))
    assert i18n._translator is None

    refs = [weakref.ref(o) for o in (tab, panel, tab.pages, tab.pages.settings)]
    tab.deleteLater()
    del tab, panel
    for _ in range(3):   # as the board's event loop would: Qt's own timers go too
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        qapp.processEvents()
    gc.collect()
    assert [r() for r in refs] == [None] * len(refs)          # nothing holds the tab

    host.finish_adding("s1")                                   # the board's late callback
    for _ in range(5):
        qapp.processEvents()
    assert called == [] and errors == []
    page.deleteLater()
    theme.set_current(theme.DEFAULT)
