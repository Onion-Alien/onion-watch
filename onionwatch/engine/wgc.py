"""Windows Graphics Capture of one window: the copy PrintWindow can't make.

PrintWindow asks the window's program to draw itself, and some games can't: a
DirectX 12, Vulkan or flip-model window often comes out black. Windows Graphics
Capture (Windows 10 1903 on) takes the window's picture from the desktop compositor
instead, the way Discord's screen share, the Xbox Game Bar and OBS's *Window*
Capture do. Like PrintWindow it only looks: nothing is loaded into the game, its
memory isn't read and no input is sent, so it's no different to the game (or its
anti-cheat) from someone sharing their screen.

It sees the window while other windows cover it, but not while it's minimized
(Windows stops drawing it then: no capture can see it).

Watching stays invisible: the capture only starts where the yellow "being recorded"
border Windows draws around a captured window can be turned off (Windows 11;
`quiet`). On Windows 10 it can't, and PrintWindow stays the only way.

Everything here is plain ctypes over the WinRT / COM interfaces (no winrt package:
the Onion Board module only ships the standard library, numpy and PySide6). The
interfaces are only ever called by vtable slot, as screenwatch's DupGrabber does.
One capture lives on the thread that made it.
"""
from __future__ import annotations

import ctypes
import logging
import sys
from ctypes import wintypes

import numpy as np

from onionwatch.engine.screenwatch import _COM, _MAPPED, _TEXTURE2D_DESC, _guid, _hr

log = logging.getLogger(__name__)

# interface ids, not keys (gitleaks:allow marks one it took for a key)
# (windows.graphics.capture.interop.h, windows.graphics.capture.idl,
# windows.graphics.directx.direct3d11.interop.h)
IID_IGraphicsCaptureItemInterop = "3628e81b-3cac-4c60-b7f4-23ce0e0c3356"
IID_IGraphicsCaptureItem = "79c3f95b-31f7-4ec2-a464-632ef5d30760"
IID_IFramePoolStatics2 = "589b103f-6bbc-5df5-a991-02e28b3b66d5"
IID_IGraphicsCaptureSession2 = "2c39ae40-7d2e-5044-804e-8b6799d4cf9e"
IID_IGraphicsCaptureSession3 = "f2cdd966-22ae-5ea1-9596-3a289344c3be"
IID_IClosable = "30d5a829-7fa4-4026-83bb-d75bae4ea99e"
IID_IDirect3DDevice = "a37624ab-8d5f-4650-9d3e-9eae3d9bc670"
IID_IDirect3DDxgiInterfaceAccess = "a9b3d012-3df2-4ee3-b8d1-8695f457d3c1"  # gitleaks:allow
IID_IDXGIDevice = "54ec77fa-1377-44e6-8c32-88fd5f44c84c"
IID_ID3D11Texture2D = "6f15aaf2-d208-4e89-9ab4-489535d34f9c"

ITEM_CLASS = "Windows.Graphics.Capture.GraphicsCaptureItem"
POOL_CLASS = "Windows.Graphics.Capture.Direct3D11CaptureFramePool"
PIXEL_BGRA8 = 87                # DirectXPixelFormat.B8G8R8A8UIntNormalized
BUFFERS = 2                     # frames the pool holds: one being read, one coming
DWMWA_EXTENDED_FRAME_BOUNDS = 9

# vtable slots: IUnknown 0-2, IInspectable 3-5, then the interface's own
INTEROP_CREATE_FOR_WINDOW = 3
ITEM_GET_SIZE = 7
STATICS2_CREATE_FREE_THREADED = 6
POOL_TRY_GET_NEXT, POOL_CREATE_SESSION = 7, 10
SESSION_START = 6
SESSION2_PUT_CURSOR, SESSION3_GET_BORDER, SESSION3_PUT_BORDER = 7, 6, 7
CLOSABLE_CLOSE = 6
FRAME_GET_SURFACE, FRAME_GET_CONTENT_SIZE = 6, 8
ACCESS_GET_INTERFACE = 3
DEVICE_CREATE_TEXTURE2D = 5
TEX_GET_DESC = 10
CTX_MAP, CTX_UNMAP, CTX_COPY_RESOURCE = 14, 15, 47
USAGE_STAGING, CPU_ACCESS_READ, MAP_READ = 3, 0x20000, 1
D3D11_CREATE_DEVICE_BGRA_SUPPORT = 0x20     # Windows Graphics Capture needs it
D3D_DRIVER_TYPE_HARDWARE = 1


class _SizeInt32(ctypes.Structure):
    _fields_ = [("Width", ctypes.c_int32), ("Height", ctypes.c_int32)]


_api = None
# the border couldn't be turned off once (Windows 10): it can't be on this PC, so no
# capture is set up again (each try costs ~0.1 s)
_loud = False


def _rt():
    """combase / d3d11 / dwmapi / user32 with their argument types set once; None
    off Windows or where WinRT isn't there."""
    global _api
    if _api is not None:
        return _api or None
    if sys.platform != "win32":
        _api = False
        return None
    try:
        c = ctypes.WinDLL("combase")
        d3d = ctypes.WinDLL("d3d11")
        dwm = ctypes.WinDLL("dwmapi")
        u = ctypes.WinDLL("user32")
        c.RoInitialize.argtypes = [ctypes.c_int]
        c.WindowsCreateString.argtypes = [wintypes.LPCWSTR, ctypes.c_uint32, ctypes.c_void_p]
        c.WindowsDeleteString.argtypes = [ctypes.c_void_p]
        c.RoGetActivationFactory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        d3d.D3D11CreateDevice.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p,
            ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        d3d.CreateDirect3D11DeviceFromDXGIDevice.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p,
                                              wintypes.DWORD]
        u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        u.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    except (OSError, AttributeError):
        _api = False
        return None
    _api = (c, d3d, dwm, u)
    return _api


def supported() -> bool:
    """Windows Graphics Capture can be tried here (it may still refuse a window)."""
    return _rt() is not None


def _factory(c, cls: str, iid: str) -> _COM:
    """The activation factory of WinRT class `cls`, as interface `iid`."""
    h = ctypes.c_void_p()
    hr = c.WindowsCreateString(cls, len(cls), ctypes.byref(h))
    if hr < 0:
        raise OSError(f"WindowsCreateString failed (0x{_hr(hr):08X})")
    try:
        out = _COM()
        hr = c.RoGetActivationFactory(h, ctypes.byref(_guid(iid)), ctypes.byref(out.p))
        if hr < 0:
            raise OSError(f"{cls} isn't available (0x{_hr(hr):08X})")
        return out
    finally:
        c.WindowsDeleteString(h)


def client_box(hwnd: int, frame: tuple[int, int]) -> tuple[int, int, int, int] | None:
    """Where the client area is in a captured frame of size `frame` (w, h):
    (x, y, w, h). A window's capture is its whole visible frame (title bar and
    borders, no shadow), and Onion Watch looks at the client area only. None when it
    can't be told or doesn't fit."""
    api = _rt()
    if api is None:
        return None
    _c, _d3d, dwm, u = api
    bounds = wintypes.RECT()
    if dwm.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(bounds),
                                 ctypes.sizeof(bounds)) < 0:
        return None
    pt = wintypes.POINT(0, 0)
    cr = wintypes.RECT()
    if not u.ClientToScreen(hwnd, ctypes.byref(pt)) or not u.GetClientRect(hwnd, ctypes.byref(cr)):
        return None
    return fit_box((pt.x - bounds.left, pt.y - bounds.top, cr.right - cr.left,
                    cr.bottom - cr.top), frame)


def fit_box(box: tuple[int, int, int, int], frame: tuple[int, int]
            ) -> tuple[int, int, int, int] | None:
    """`box` (x, y, w, h) kept inside a frame of (w, h); None when nothing of it is."""
    x, y, w, h = box
    fw, fh = frame
    if x < 0:
        x, w = 0, w + x
    if y < 0:
        y, h = 0, h + y
    w, h = min(w, fw - x), min(h, fh - y)
    if w < 2 or h < 2:
        return None
    return x, y, w, h


def quiet(session) -> bool:
    """Turn off the yellow "being recorded" border Windows draws around a captured
    window (Windows 11 on) and the mouse pointer in the pictures. False when the
    border can't be turned off: the capture mustn't start then, watching stays
    invisible (Windows 10 has no way to turn it off)."""
    try:
        s = session.query(IID_IGraphicsCaptureSession2)
    except OSError:
        pass                            # older Windows: the pointer stays in, harmless
    else:
        try:
            s.call(SESSION2_PUT_CURSOR, False, argtypes=(ctypes.c_bool,))
        finally:
            s.release()
    try:
        s = session.query(IID_IGraphicsCaptureSession3)
    except OSError:
        return False
    try:
        hr = s.call(SESSION3_PUT_BORDER, False, argtypes=(ctypes.c_bool,))
        required = ctypes.c_bool(True)
        got = s.call(SESSION3_GET_BORDER, ctypes.byref(required), argtypes=(ctypes.c_void_p,))
    finally:
        s.release()
    return hr >= 0 and got >= 0 and not required.value


class WgcCapture:
    """A running Windows Graphics Capture of one window. frame() gives the newest
    picture of its client area as (h, w, 4) BGRA uint8 (a buffer reused for every
    frame: copy what you keep), the same frame again while the window hasn't changed,
    or None before the first one. Raises OSError when it can't be set up (Windows 10,
    where the border would show; a window it refuses) or stops working."""

    def __init__(self, hwnd: int):
        api = _rt()
        if api is None:
            raise OSError("Windows Graphics Capture isn't available")
        if _loud:
            raise OSError("the yellow capture border can't be turned off here")
        self.hwnd = hwnd
        self.device, self.ctx, self.rt_device = _COM(), _COM(), _COM()
        self.item, self.pool, self.session, self.staging = _COM(), _COM(), _COM(), _COM()
        self._size = (0, 0)             # the frame pool's frame size
        self._staging_size = (0, 0)
        self.buf: np.ndarray | None = None  # the client area's pixels, reused
        self.frames = 0                 # frames taken so far
        try:
            self._open(api)
        except Exception:
            self.close()
            raise

    def _open(self, api):
        c, d3d, _dwm, _u = api
        self._combase = c
        c.RoInitialize(1)       # RO_INIT_MULTITHREADED; already set up on this thread is fine
        # not D3D11_CREATE_DEVICE_SINGLETHREADED like DupGrabber's: the free-threaded
        # frame pool uses the device from its own thread and refuses one without
        # locking (E_NOINTERFACE)
        hr = d3d.D3D11CreateDevice(None, D3D_DRIVER_TYPE_HARDWARE, None,
                                   D3D11_CREATE_DEVICE_BGRA_SUPPORT, None, 0, 7,
                                   ctypes.byref(self.device.p), None, ctypes.byref(self.ctx.p))
        if hr < 0:
            raise OSError(f"D3D11CreateDevice failed (0x{_hr(hr):08X})")
        dxgi = self.device.query(IID_IDXGIDevice)
        try:
            insp = _COM()
            hr = d3d.CreateDirect3D11DeviceFromDXGIDevice(dxgi.p, ctypes.byref(insp.p))
            if hr < 0:
                raise OSError(f"CreateDirect3D11DeviceFromDXGIDevice failed (0x{_hr(hr):08X})")
            try:
                self.rt_device = insp.query(IID_IDirect3DDevice)
            finally:
                insp.release()
        finally:
            dxgi.release()

        interop = _factory(c, ITEM_CLASS, IID_IGraphicsCaptureItemInterop)
        try:
            hr = interop.call(INTEROP_CREATE_FOR_WINDOW, wintypes.HWND(self.hwnd),
                              ctypes.byref(_guid(IID_IGraphicsCaptureItem)),
                              ctypes.byref(self.item.p),
                              argtypes=(wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p))
        finally:
            interop.release()
        if hr < 0:
            raise OSError(f"the window can't be captured (0x{_hr(hr):08X})")
        size = _SizeInt32()
        self.item.call(ITEM_GET_SIZE, ctypes.byref(size), argtypes=(ctypes.c_void_p,))
        self._size = (max(1, size.Width), max(1, size.Height))

        self._start(c)

    def _start(self, c):
        """A frame pool at the window's size and a capture session on it, started.
        The first frame comes soon after, whatever the window is doing."""
        statics = _factory(c, POOL_CLASS, IID_IFramePoolStatics2)
        try:
            hr = statics.call(STATICS2_CREATE_FREE_THREADED, self.rt_device.p, PIXEL_BGRA8,
                              BUFFERS, _SizeInt32(*self._size), ctypes.byref(self.pool.p),
                              argtypes=(ctypes.c_void_p, ctypes.c_int, ctypes.c_int32,
                                        _SizeInt32, ctypes.c_void_p))
        finally:
            statics.release()
        if hr < 0:
            raise OSError(f"CreateFreeThreaded failed (0x{_hr(hr):08X})")
        hr = self.pool.call(POOL_CREATE_SESSION, self.item.p, ctypes.byref(self.session.p),
                            argtypes=(ctypes.c_void_p, ctypes.c_void_p))
        if hr < 0:
            raise OSError(f"CreateCaptureSession failed (0x{_hr(hr):08X})")
        if not quiet(self.session):
            global _loud
            _loud = True
            raise OSError("the yellow capture border can't be turned off here (Windows 10)")
        hr = self.session.call(SESSION_START)
        if hr < 0:
            raise OSError(f"StartCapture failed (0x{_hr(hr):08X})")


    def frame(self) -> np.ndarray | None:
        """The newest picture of the client area (see the class)."""
        got = _COM()
        hr = self.pool.call(POOL_TRY_GET_NEXT, ctypes.byref(got.p), argtypes=(ctypes.c_void_p,))
        if hr < 0:
            raise OSError(f"TryGetNextFrame failed (0x{_hr(hr):08X})")
        if not got:
            return self.buf                 # nothing new since the last one
        try:
            size = _SizeInt32()
            got.call(FRAME_GET_CONTENT_SIZE, ctypes.byref(size), argtypes=(ctypes.c_void_p,))
            content = (int(size.Width), int(size.Height))
            self._copy(got)
        finally:
            got.release()
        if content != self._size and min(content) > 0:
            # the window was resized: this frame is cut to the old size. A new pool and
            # session at the new size (a frame pool's Recreate sends nothing new until
            # the window draws again, and a window that's standing still doesn't)
            self._size = content
            self._stop()
            self._start(self._combase)
            self.buf = None
            return None
        return self._read(content)

    def _copy(self, frame: _COM):
        """The frame's texture into the CPU-readable staging texture."""
        surface = _COM()
        hr = frame.call(FRAME_GET_SURFACE, ctypes.byref(surface.p), argtypes=(ctypes.c_void_p,))
        if hr < 0:
            raise OSError(f"get_Surface failed (0x{_hr(hr):08X})")
        try:
            access = surface.query(IID_IDirect3DDxgiInterfaceAccess)
        finally:
            surface.release()
        tex = _COM()
        try:
            hr = access.call(ACCESS_GET_INTERFACE, ctypes.byref(_guid(IID_ID3D11Texture2D)),
                             ctypes.byref(tex.p), argtypes=(ctypes.c_void_p, ctypes.c_void_p))
        finally:
            access.release()
        if hr < 0:
            raise OSError(f"GetInterface failed (0x{_hr(hr):08X})")
        try:
            td = _TEXTURE2D_DESC()
            tex.call(TEX_GET_DESC, ctypes.byref(td), restype=None,  # pyright: ignore[reportArgumentType]  # a void method: _COM.call takes None
                     argtypes=(ctypes.c_void_p,))
            if (td.Width, td.Height) != self._staging_size:
                self._make_staging(int(td.Width), int(td.Height))
            self.ctx.call(CTX_COPY_RESOURCE, self.staging.p, tex.p, restype=None,  # pyright: ignore[reportArgumentType]  # a void method: _COM.call takes None
                          argtypes=(ctypes.c_void_p, ctypes.c_void_p))
        finally:
            tex.release()
        self.frames += 1

    def _make_staging(self, w: int, h: int):
        self.staging.release()
        desc = _TEXTURE2D_DESC(w, h, 1, 1, PIXEL_BGRA8, 1, 0, USAGE_STAGING, 0, CPU_ACCESS_READ, 0)
        hr = self.device.call(DEVICE_CREATE_TEXTURE2D, ctypes.byref(desc), None,
                              ctypes.byref(self.staging.p),
                              argtypes=(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p))
        if hr < 0:
            raise OSError(f"CreateTexture2D failed (0x{_hr(hr):08X})")
        self._staging_size = (w, h)

    def _read(self, content: tuple[int, int]) -> np.ndarray | None:
        """The client area's pixels out of the staging texture into `buf`. The
        texture can be bigger than the window's picture (the pool's size from
        before a resize): only the `content` part of it is the window."""
        sw, sh = self._staging_size
        frame = (min(content[0], sw), min(content[1], sh))
        box = client_box(self.hwnd, frame)
        if box is None:
            return None
        x, y, w, h = box
        m = _MAPPED()
        hr = self.ctx.call(CTX_MAP, self.staging.p, 0, MAP_READ, 0, ctypes.byref(m),
                           argtypes=(ctypes.c_void_p, ctypes.c_uint, ctypes.c_int,
                                     ctypes.c_uint, ctypes.c_void_p))
        if hr < 0:
            raise OSError(f"Map failed (0x{_hr(hr):08X})")
        try:
            rows = (ctypes.c_uint8 * (sh * m.RowPitch)).from_address(m.pData)
            img = np.frombuffer(rows, np.uint8).reshape(sh, m.RowPitch)
            piece = img[y:y + h, x * 4:(x + w) * 4].reshape(h, w, 4)
            if self.buf is None or self.buf.shape != piece.shape:
                self.buf = np.empty(piece.shape, np.uint8)
            np.copyto(self.buf, piece)
        finally:
            self.ctx.call(CTX_UNMAP, self.staging.p, 0, restype=None,  # pyright: ignore[reportArgumentType]  # a void method: _COM.call takes None
                          argtypes=(ctypes.c_void_p, ctypes.c_uint))
        self.buf[..., 3] = 255
        return self.buf

    def _stop(self):
        """Close and let go of the session and its frame pool."""
        for c in (self.session, self.pool):
            if not c:
                continue
            try:
                closable = c.query(IID_IClosable)
                closable.call(CLOSABLE_CLOSE)
                closable.release()
            except OSError:
                log.debug("closing a window capture failed", exc_info=True)
            c.release()

    def close(self):
        """Stop capturing (the border goes away) and let go of everything."""
        self._stop()
        for c in (self.staging, self.item, self.rt_device, self.ctx, self.device):
            try:
                c.release()
            except OSError:
                log.debug("releasing a window capture object failed", exc_info=True)
