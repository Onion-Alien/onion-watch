"""Saving a big picture (a 4K cut took 7 s on one PC) or reading it to watch for it never
holds the window up, and nothing is lost to a failed save or to closing meanwhile."""
import os
import threading
import time

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QMessageBox

import test_ui
from conftest import process_events
from onionwatch.core.settings import Config
from onionwatch.engine.screenwatch import Trigger
from onionwatch.ui.triggers import pictures, triggerspanel
from test_card_layout import new_card
from test_ui import as_qimage, banner

fake_screen, tab = test_ui.fake_screen, test_ui.tab

SLOW_S = 0.8


@pytest.fixture
def slow_save(monkeypatch):
    """Every PNG takes SLOW_S to write, wherever it's saved from. PNG alone: `on`."""
    real, state = QImage.save, {"on": True, "fail": False, "saves": 0}

    def save(self, *a):
        if state["on"]:
            state["saves"] += 1
            time.sleep(SLOW_S)
            if state["fail"]:
                real(self, *a)          # a full disk: something was written, not all
                return False
        return real(self, *a)
    monkeypatch.setattr(pictures.QImage, "save", save)
    return state


@pytest.fixture
def stops(qapp):
    """The longest the window went without answering, in seconds, since the last stops()."""
    state = {"last": time.perf_counter(), "worst": 0.0}

    def tick():
        now = time.perf_counter()
        state["worst"] = max(state["worst"], now - state["last"])
        state["last"] = now
    timer = QTimer()
    timer.timeout.connect(tick)
    timer.start(5)

    def worst():
        tick()
        got, state["worst"] = state["worst"], 0.0
        return got
    yield worst
    timer.stop()


def _new(tab, _row, _file):
    assert tab._new(as_qimage(banner()), "Big") is not None


def _file_on_card(tab, row, file):
    tab._add_dropped_files(row, [file])
    assert len(row.t.images) == 2


def _swap(tab, row, file):
    old = row.t.images[0]
    assert tab._add_pictures(row.t, [pictures.picture_file(file)], at=0) == 1
    assert len(row.t.images) == 1 and row.t.images[0] != old


def _duplicate(tab, row, _file):
    tab._duplicate(row)
    assert len(tab.triggers) == 2 and len(tab.triggers[1].images) == 1


def _pack(tab, _row, file):
    with open(file, "rb") as f:
        assert tab.packctl.add_pack([(Trigger(id="x", name="P"), [f.read()], [])]) == 1
    assert len(tab.triggers[1].images) == 1


@pytest.mark.parametrize("add", [_new, _file_on_card, _swap, _duplicate, _pack])
def test_the_window_answers_while_a_picture_is_saved(tab, qapp, tmp_path, slow_save, stops, add):
    slow_save["on"] = False
    row = new_card(tab)
    file = str(tmp_path / "mine.png")
    as_qimage(banner()[:, ::-1]).save(file)
    slow_save["on"] = True
    qapp.processEvents()
    stops()
    before = time.perf_counter()
    add(tab, row, file)
    assert slow_save["saves"] == 1 and time.perf_counter() - before >= SLOW_S
    assert stops() < SLOW_S / 2
    for t in tab.triggers:                      # there, whole, and said so in the settings
        assert all(not QImage(p).isNull() for p in t.images)
    assert [len(r["images"]) for r in tab.host.screen["triggers"]] \
        == [len(t.images) for t in tab.triggers]
    assert not list(tab.pictures.glob("*.saving"))


def test_a_slow_save_that_fails_leaves_the_old_picture_and_says_so(tab, monkeypatch, slow_save):
    slow_save["on"] = False
    row = new_card(tab)
    old = list(row.t.images)
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: said.append(a[1:]))
    slow_save.update(on=True, fail=True)
    assert tab._add_pictures(row.t, [as_qimage(banner()[:, ::-1])], at=0) == 0
    assert row.t.images == old and not QImage(old[0]).isNull()
    assert len(said) == 1 and "couldn't save the picture" in said[0][1]
    assert tab._new(as_qimage(banner()), "None") is None and len(tab.triggers) == 1
    assert [p.name for p in tab.pictures.iterdir()] == [f"{row.t.id}.png"]


def test_a_picture_of_one_colour_is_refused_and_the_good_ones_are_kept(tab, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: said.append(a[1:]))
    flat = QImage(64, 64, QImage.Format_ARGB32)
    flat.fill(0xFF336699)
    t = tab._new([flat, as_qimage(banner())], "Two")
    assert t is not None and len(t.images) == 1 and len(said) == 1


def test_quitting_while_a_picture_is_saved_keeps_it(qapp, app_dir, fake_screen, slow_save):
    """Quit in the tray menu gets through while the page waits (it isn't a click in the
    window): it waits for the picture, then quits, and the trigger is in the settings."""
    from onionwatch.ui.window.mainwindow import MainWindow
    win = MainWindow(Config())
    try:
        QTimer.singleShot(int(SLOW_S * 400), win.quit)
        t = win.triggers._new(as_qimage(banner()), "Late")
        assert t is not None and not getattr(win, "_shut", False)
        assert process_events(qapp, lambda: getattr(win, "_shut", False))
        kept = Config.load(app_dir).screen["triggers"]
        assert [r["id"] for r in kept] == [t.id]
        assert not QImage(kept[0]["images"][0]).isNull()
    finally:
        win.quit()


def test_what_is_read_of_a_new_picture_is_read_off_the_windows_thread(tab, monkeypatch):
    """Its thumbnail and what it's matched with: most of a second for a 4K picture."""
    from onionwatch.ui.triggers import viewer
    where = []

    def noting(fn):
        def run(*a):
            where.append((fn.__name__, threading.current_thread() is threading.main_thread()))
            return fn(*a)
        return run
    monkeypatch.setattr(viewer, "read_image", noting(viewer.read_image))
    monkeypatch.setattr(triggerspanel, "read_loaded", noting(triggerspanel.read_loaded))
    tab.set_watching(True)
    t = tab._new(as_qimage(banner()), "Watched")
    assert sorted(where) == [("read_image", False), ("read_loaded", False)]
    assert tab._gray[t.images[0]][1] is not None


def test_a_picture_is_kept_pixel_for_pixel_with_its_notes(qapp, tmp_path):
    img = as_qimage(banner()).convertToFormat(QImage.Format_ARGB32)
    img.setPixel(3, 3, 0x40102030)                  # see-through, colours and all
    pictures.set_cut_size(img, (3840, 2160))
    pictures.set_web(img)
    kept = QImage(pictures.save_picture(img, "p", tmp_path))
    assert kept.convertToFormat(QImage.Format_ARGB32) == img
    assert pictures.cut_size(kept) == (3840, 2160) and pictures.is_web(kept)


# ---------------------------------------------------------------- starting to watch

READ_S = 0.3


@pytest.fixture
def slow_read(monkeypatch):
    """Each picture takes READ_S to read for matching (a 4K one: 0.75 s on a slower PC)."""
    real, seen = pictures.read_loaded, []

    def read(path):
        seen.append(path)
        time.sleep(READ_S)
        return real(path)
    monkeypatch.setattr(triggerspanel, "read_loaded", read)
    return seen


def _three(tab):
    for i in range(3):
        tab._new(as_qimage(banner()[:, ::-1] if i else banner()), f"T{i}")
    return list(tab.triggers)


def _watched(tab):
    return set(tab.watcher._items)


def test_the_window_answers_while_watching_starts(tab, qapp, slow_read, stops):
    ts = _three(tab)
    qapp.processEvents()
    stops()
    tab.set_watching(True)
    assert len(slow_read) == 3 and stops() < READ_S * 1.5       # not three in a row
    assert _watched(tab) == {t.id for t in ts} and tab.watcher.running
    # all of it is remembered: nothing's read again, and no thread's started for it
    with pytest.MonkeyPatch.context() as m:
        m.setattr(triggerspanel, "answering", lambda *_a: pytest.fail("nothing to read"))
        tab._store()
        tab.set_watching(False)
        tab.set_watching(True)
    assert len(slow_read) == 3 and _watched(tab) == {t.id for t in ts}


def test_a_picture_changed_on_disk_is_read_again(tab):
    t = _three(tab)[0]
    tab.set_watching(True)
    before = tab._gray[t.images[0]][1]
    as_qimage(banner()[::-1]).save(t.images[0])
    os.utime(t.images[0], (1, 1))
    tab._store()
    assert tab._gray[t.images[0]][0] == 1 and tab._gray[t.images[0]][1] is not before


def test_stopped_while_the_pictures_are_read_stays_stopped(tab, slow_read):
    """Watching's tick in the tray menu gets through meanwhile."""
    _three(tab)
    told = []
    tab.active_changed.connect(told.append)
    QTimer.singleShot(int(READ_S * 1000), lambda: tab.set_watching(False))
    tab.set_watching(True)
    assert len(slow_read) == 3
    assert not tab.is_active() and not tab.watcher.running and not tab.poll.isActive()
    assert tab.host.screen["on"] is False and told == [False]


def test_stopped_and_started_again_meanwhile_watches_all(tab, slow_read):
    ts = _three(tab)

    def again():
        tab.set_watching(False)
        tab.set_watching(True)
    QTimer.singleShot(int(READ_S * 1000), again)
    tab.set_watching(True)
    assert tab.is_active() and tab.watcher.running and tab.poll.isActive()
    assert _watched(tab) == {t.id for t in ts} and tab.host.screen["on"] is True


def test_what_changed_while_the_pictures_were_read_is_what_is_watched(tab, slow_read):
    gone, off, stays = _three(tab)

    def change():
        tab.triggers.remove(gone)
        off.enabled = False
        stays.threshold = 0.61
        tab._store()
    QTimer.singleShot(int(READ_S * 1000), change)
    tab.set_watching(True)
    assert _watched(tab) == {stays.id}
    assert tab.watcher._items[stays.id].threshold == stays.number


def test_closed_while_the_pictures_are_read_does_not_start(tab, slow_read):
    _three(tab)
    QTimer.singleShot(int(READ_S * 1000), tab.shutdown)
    tab.set_watching(True)
    assert not tab.watcher.running and not tab.poll.isActive()


def test_opening_with_watching_on_reads_them_once_the_window_is_made(
        qapp, app_dir, fake_screen, slow_read, stops):
    from onionwatch.ui.window.mainwindow import MainWindow
    win = MainWindow(Config())
    _three(win.triggers)
    win.triggers.set_watching(True)
    win.quit()
    slow_read.clear()
    win = MainWindow(Config.load(app_dir))
    try:
        tab = win.triggers
        assert tab.is_active() and not slow_read        # not in the middle of making it
        stops()
        assert process_events(qapp, lambda: len(_watched(tab)) == 3)
        assert len(slow_read) == 3 and stops() < READ_S * 1.5 and tab.watcher.running
    finally:
        win.quit()


def test_half_saved_pictures_are_cleared_out_but_not_one_being_saved(tmp_path):
    old = time.time() - 3600
    left = ["0123456789ab.saving", "0123456789ab-c0ffee.saving"]
    keep = ["0123456789ab.png", "notes.saving", "0123456789ab.saving.png"]
    for name in [*left, *keep]:
        (tmp_path / name).write_bytes(b"x")
        os.utime(tmp_path / name, (old, old))
    (tmp_path / "ba9876543210.saving").write_bytes(b"x")        # another copy, right now
    pictures.sweep_unfinished(tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {*keep, "ba9876543210.saving"}
    pictures.sweep_unfinished(tmp_path / "none")                # no pictures yet


def test_opening_clears_out_a_half_saved_picture(qapp, app_dir, fake_screen):
    from onionwatch.ui.window.mainwindow import MainWindow
    folder = app_dir / "triggers"
    folder.mkdir()
    (folder / "0123456789ab.saving").write_bytes(b"x")
    os.utime(folder / "0123456789ab.saving", (1, 1))
    win = MainWindow(Config())
    try:
        assert win.triggers.pictures == folder and not list(folder.iterdir())
    finally:
        win.quit()
