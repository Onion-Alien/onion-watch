"""Watching stays quiet: Windows.Graphics.Capture draws a yellow "being recorded"
border around what it copies, so it's only used in one place (engine/wgc.py, for
games PrintWindow sees black), and only where that border can be turned off
(Windows 11). Everything else copies with Desktop Duplication, GDI blits and
PrintWindow, which show nothing."""
import re
from pathlib import Path

import pytest

from onionwatch.engine import wgc
from onionwatch.engine.wgc import WgcCapture as RealCapture   # before conftest stands in for it

PKG = Path(__file__).resolve().parent.parent / "onionwatch"
ALLOWED = PKG / "engine" / "wgc.py"

# names only the border-drawing capture API (or a wrapper of it) would bring in
LOUD = re.compile(r"Graphics\.Capture|GraphicsCapture|winrt|windows_capture|"
                  r"IsBorderRequired|Direct3D11CaptureFramePool|CreateForMonitor",
                  re.IGNORECASE)


def test_only_the_quiet_window_capture_uses_the_border_drawing_api():
    found = [f"{p.relative_to(PKG.parent)}:{n}: {line.strip()}"
             for p in sorted(PKG.rglob("*.py")) if p != ALLOWED
             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
             if LOUD.search(line)]
    assert not found, "border-drawing capture API in use:\n" + "\n".join(found)


def test_the_capture_starts_only_after_the_border_is_turned_off():
    src = ALLOWED.read_text(encoding="utf-8")
    assert src.index("if not quiet(self.session)") < src.index("SESSION_START)")
    assert "CreateForMonitor" not in src        # windows only, never a whole screen


class FakeSession:
    """A capture session's stand-in: which of the optional interfaces it has, what
    put_IsBorderRequired answers and what the border setting reads back as."""

    def __init__(self, has2=True, has3=True, put_hr=0, sticks=True):
        self.has = {wgc.IID_IGraphicsCaptureSession2: has2, wgc.IID_IGraphicsCaptureSession3: has3}
        self.put_hr, self.sticks = put_hr, sticks
        self.calls = []

    def query(self, iid):
        if not self.has[iid]:
            raise OSError("QueryInterface failed (0x80004002)")
        return FakeInterface(self, iid)


class FakeInterface:
    def __init__(self, session, iid):
        self.session, self.iid = session, iid

    def call(self, slot, *args, argtypes=()):
        s = self.session
        s.calls.append((self.iid, slot, args))
        if self.iid == wgc.IID_IGraphicsCaptureSession3 and slot == wgc.SESSION3_PUT_BORDER:
            return s.put_hr
        if self.iid == wgc.IID_IGraphicsCaptureSession3 and slot == wgc.SESSION3_GET_BORDER:
            args[0]._obj.value = not (s.sticks and s.put_hr >= 0)
        return 0

    def release(self):
        pass


@pytest.mark.parametrize("session, ok", [
    (FakeSession(), True),                          # Windows 11
    (FakeSession(has2=False), True),                # no pointer setting: harmless
    (FakeSession(has3=False), False),               # Windows 10: the border can't go
    (FakeSession(put_hr=-2147024891), False),       # refused (access denied)
    (FakeSession(sticks=False), False),             # accepted, yet still required
])
def test_quiet_says_whether_the_border_is_off(session, ok):
    assert wgc.quiet(session) is ok
    puts = [c for c in session.calls if c[1] == wgc.SESSION3_PUT_BORDER
            and c[0] == wgc.IID_IGraphicsCaptureSession3]
    assert all(c[2] == (False,) for c in puts)


def test_once_the_border_could_not_be_turned_off_no_capture_is_set_up_again(monkeypatch):
    """Windows 10: the first try finds the border can't go; every later one stops
    before setting anything up (each would cost ~0.1 s of the watching thread)."""
    monkeypatch.setattr(wgc, "_rt", lambda: ("combase", "d3d11", "dwmapi", "user32"))
    monkeypatch.setattr(wgc, "_loud", True)
    with pytest.raises(OSError, match="border"):
        RealCapture(5)
