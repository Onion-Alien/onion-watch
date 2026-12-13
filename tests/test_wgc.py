"""Games PrintWindow only sees black (DirectX 12, Vulkan, flip-model windows) are
copied with Windows Graphics Capture instead, the compositor's own copy of the
window. No real window is read: PrintWindow, the capture and the windows are
stand-ins."""
import time

import numpy as np
import pytest

from onionwatch.engine import wgc, windows
from test_fullscreen import GAME, SIZE, FakeBitmap, FakeUser32


class FakeCapture:
    """wgc.WgcCapture's stand-in: the window as the compositor sees it
    (state["seen"], a grey level), a new frame whenever state["drawn"] counts up."""

    def __init__(self, state, hwnd):
        if state["wgc_fails"]:
            raise OSError("the window can't be captured")
        self.state, self.hwnd = state, hwnd
        self.frames = 0
        self._drawn = -1
        self.buf = None
        self.closed = False
        state["wgc_opened"] += 1

    def frame(self):
        st = self.state
        if st["wgc_breaks"]:
            raise OSError("TryGetNextFrame failed")
        if st["drawn"] != self._drawn:
            self._drawn = st["drawn"]
            self.frames += 1
            w, h = st["size"]
            self.buf = np.full((h, w, 4), st["seen"], np.uint8)
        return self.buf

    def close(self):
        self.closed = True
        self.state["wgc_closed"] += 1


@pytest.fixture
def black_game(monkeypatch):
    """A windowed game (hwnd 5) PrintWindow only sees black, that Windows Graphics
    Capture sees as grey 160, not in front."""
    state = {"front": 77, "minimized": False, "printed": 0, "window": 0, "size": SIZE,
             "seen": 160, "drawn": 0, "wgc_fails": False, "wgc_breaks": False,
             "wgc_opened": 0, "wgc_closed": 0}
    u = FakeUser32(state)
    monkeypatch.setattr(windows, "_win", lambda: (u, None, None, None))
    monkeypatch.setattr(windows, "_Bitmap", FakeBitmap)
    monkeypatch.setattr(windows, "client_size", lambda _h: state["size"])
    monkeypatch.setattr(windows, "WGC_FIRST_S", 0.05)
    caps = []

    def open_capture(hwnd):
        caps.append(FakeCapture(state, hwnd))
        return caps[-1]
    monkeypatch.setattr(wgc, "WgcCapture", open_capture)

    def grabber():
        g = windows.WindowGrabber(GAME, 160, 90, info=windows.WindowInfo(
            5, "Game", "game.exe", 1, 0, *SIZE))
        g._front = lambda: state["front"]
        g._fills_screen = lambda _h: None
        g._alone = lambda _h, _m: False
        g._open_wgc = open_capture
        return g
    return state, grabber, caps


def level(gray):
    return round(float(gray.mean()) * 255)


def test_a_game_printwindow_sees_black_is_copied_with_graphics_capture(black_game):
    state, make, caps = black_game
    g = make()
    got = g.grab()
    assert got is not None and level(got) == 160 and g.via_wgc
    assert state["printed"] == 1 and g.cpu_elsewhere == 0.0
    assert g.full is not None and g.full.shape == (SIZE[1], SIZE[0], 4)
    assert g.raw is not None and not g.dark
    # from then on it isn't printed any more, and an unchanged window isn't sampled again
    state["drawn"] += 1
    state["seen"] = 90
    assert level(g.grab()) == 90
    assert g.grab() is g.last and state["printed"] == 1
    g.close()
    assert caps[0].closed and g._wgc is None


def test_a_window_printwindow_sees_is_never_captured_the_other_way(black_game):
    state, make, _caps = black_game
    state["window"] = 120               # PrintWindow sees it fine
    g = make()
    g.grab()                            # the first copy is checked (see WindowGrabber)
    assert level(g.grab()) == 120
    assert not g.via_wgc and state["wgc_opened"] == 0


def test_black_both_ways_stays_on_printwindow_and_tries_again_later(black_game, monkeypatch):
    state, make, caps = black_game
    state["seen"] = 0                   # a loading screen: black whichever way
    g = make()
    got = g.grab()
    assert got is not None and level(got) == 0 and not g.via_wgc
    assert caps[0].closed               # not kept running
    for _ in range(3):
        g.grab()
    assert state["wgc_opened"] == 1     # not set up again on every check (~0.1 s each)
    monkeypatch.setattr(windows, "WGC_RETRY_S", 0.0)
    g._wgc_next = 0.0
    state["seen"], state["drawn"] = 150, 1
    assert level(g.grab()) == 150 and g.via_wgc and state["wgc_opened"] == 2


def test_when_graphics_capture_cannot_start_printwindow_goes_on(black_game):
    state, make, _caps = black_game
    state["wgc_fails"] = True           # Windows older than 1903, say
    g = make()
    got = g.grab()
    assert got is not None and level(got) == 0 and not g.via_wgc
    assert g.grab() is not None and state["printed"] == 2


def test_when_graphics_capture_stops_working_printwindow_takes_over(black_game):
    state, make, caps = black_game
    g = make()
    assert level(g.grab()) == 160 and g.via_wgc
    state["wgc_breaks"] = True
    printed = state["printed"]
    got = g.grab()
    assert not g.via_wgc and caps[0].closed and state["printed"] == printed + 1
    assert got is not None and level(got) == 0


def test_restored_from_minimized_the_old_frame_is_not_given_out(black_game):
    """Like PrintWindow's first copy after a restore, the capture still holds the
    frame from before the window was minimized: a picture that went away meanwhile
    would fire. Only a frame drawn after the restore counts."""
    state, make, _caps = black_game
    g = make()
    assert level(g.grab()) == 160
    state["minimized"] = True
    assert g.grab() is None and g.minimized
    state["minimized"] = False
    assert g.grab() is None             # nothing drawn since: the old frame
    state["drawn"] += 1
    state["seen"] = 70
    assert level(g.grab()) == 70


def test_restored_and_standing_still_it_is_given_out_after_a_while(black_game, monkeypatch):
    state, make, _caps = black_game
    monkeypatch.setattr(windows, "WGC_STALE_S", 0.02)
    g = make()
    g.grab()
    state["minimized"] = True
    g.grab()
    state["minimized"] = False
    assert g.grab() is None
    time.sleep(0.03)
    assert level(g.grab()) == 160


def test_a_resized_window_waits_for_a_frame_at_its_new_size(black_game):
    state, make, _caps = black_game
    g = make()
    g.grab()
    state["size"] = (400, 240)
    assert g.grab() is None             # the bitmap is remade at the new size
    assert g.grab() is None             # the capture's frame is still the old size
    state["drawn"] += 1
    got = g.grab()
    assert got is not None and g.source == (400, 240) and level(got) == 160


def test_a_snapshot_printwindow_sees_black_comes_from_graphics_capture(black_game):
    state, _make, caps = black_game
    px = windows.snapshot(5)
    assert px is not None and int(px[0, 0, 0]) == 160 and caps[0].closed


def test_a_snapshot_black_both_ways_is_printwindow_s(black_game):
    state, _make, _caps = black_game
    state["seen"] = 0
    px = windows.snapshot(5)
    assert px is not None and int(px.max()) == 0


@pytest.mark.parametrize("box, frame, want", [
    ((8, 31, 100, 50), (116, 89), (8, 31, 100, 50)),     # inside the frame
    ((-2, 0, 100, 50), (100, 50), (0, 0, 98, 50)),       # cut on the left
    ((8, 31, 200, 80), (116, 89), (8, 31, 108, 58)),     # cut on the right and bottom
    ((120, 0, 10, 10), (116, 89), None),                 # outside
])
def test_the_client_area_is_kept_inside_the_frame(box, frame, want):
    assert wgc.fit_box(box, frame) == want


def test_frames_that_never_come_at_its_size_give_way_to_printwindow(black_game, monkeypatch):
    state, make, caps = black_game
    g = make()
    g.grab()
    monkeypatch.setattr(caps[0], "frame", lambda: np.zeros((10, 10, 4), np.uint8))
    for _ in range(windows.WGC_WRONG_SIZE):
        caps[0].frames += 1
        g.grab()
    assert not g.via_wgc and caps[0].closed
