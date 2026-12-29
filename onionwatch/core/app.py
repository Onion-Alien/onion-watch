"""Application entry point: logging, single instance, the window."""
from __future__ import annotations

import os

# numpy's and scipy's maths library (OpenBLAS) start a thread for every processor as
# they load, and set memory aside for each: on a 16-thread PC ~30 idle threads and ~1 GB,
# for matrix maths the app never does (its FFTs and filters don't use it). It reads
# this once, so it's set before anything loads numpy. Inside Onion Board, the board
# sets it.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import ctypes  # noqa: E402
import logging  # noqa: E402
import logging.handlers  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402

from PySide6.QtWidgets import QApplication  # noqa: E402

from onionwatch import __version__  # noqa: E402
from onionwatch.core import settings  # noqa: E402
from onionwatch.core.singleinstance import (claim_single_instance, listen_for_second_launch)  # noqa: E402

log = logging.getLogger(__name__)

LOG_NAME = "onionwatch.log"
TRAY_ARG = "--tray"      # start hidden in the tray
RESTART_ARG = "--restart"   # started by Restart now: the old copy is still closing
RESTART_WAIT_S = 15.0


def restart() -> bool:
    """Start Onion Watch again once this copy has quit (Settings' Restart now, after
    the language changed). True if the new copy was started."""
    from PySide6.QtCore import QProcess
    frozen = getattr(sys, "frozen", False)
    args = [a for a in sys.argv[1:] if a not in (TRAY_ARG, RESTART_ARG)]
    if not frozen:      # pythonw.exe main.py
        args.insert(0, os.path.abspath(sys.argv[0]))
    ok = QProcess.startDetached(sys.executable, [*args, RESTART_ARG])
    ok = ok[0] if isinstance(ok, tuple) else bool(ok)
    log.info("restarting: %s", "started" if ok else "couldn't start the new copy")
    return ok


def setup_logging() -> None:
    """All logging to %APPDATA%\\OnionWatch\\onionwatch.log (3 x 1 MB): the app runs
    under pythonw.exe, where nothing else would ever see an error.
    ONIONWATCH_DEBUG=1 logs at DEBUG level."""
    settings.APP_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if os.environ.get("ONIONWATCH_DEBUG") else logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
    h = logging.handlers.RotatingFileHandler(settings.APP_DIR / LOG_NAME, maxBytes=1_000_000,
                                             backupCount=2, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(threadName)s "
                                     "%(name)s: %(message)s"))
    root.addHandler(h)
    if sys.stderr is not None:
        root.addHandler(logging.StreamHandler(sys.stderr))

    def hook(t, e, tb):
        log.critical("unhandled exception", exc_info=(t, e, tb))
        _count_error(t, tb)
    sys.excepthook = hook

    def thread_hook(a):
        if a.exc_type is SystemExit:
            return
        log.critical("unhandled exception in thread %s",
                     getattr(a.thread, "name", "?"), exc_info=(a.exc_type, a.exc_value,
                                                             a.exc_traceback))
        _count_error(a.exc_type, a.exc_traceback)
    threading.excepthook = thread_hook


def _count_error(etype, tb) -> None:
    """An error the app didn't expect, for the anonymous usage count (its type and
    where in our code only: onionwatch.core.usage.error_event)."""
    try:
        from onionwatch.core import usage
        usage.note(usage.error_event(etype, tb))
    except Exception:  # noqa: BLE001 - never a second error out of the first
        pass


def selftest() -> int:
    """`OnionWatch.exe --selftest`: prove a build can load everything it ships,
    without a window, a device or a capture. Prints OK and returns 0."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    for mod in ("numpy", "scipy.fft", "sounddevice", "soundfile", "soxr", "ssl"):
        __import__(mod)
    _app = QApplication(sys.argv)   # noqa: F841 - kept alive while the imports run
    from onionwatch import i18n
    from onionwatch.ui.kit import theme
    from onionwatch.audio import sounds
    langs = [code for code, _name in i18n.available()]
    if len(langs) < 2:      # the catalogs didn't ship (onionwatch/lang)
        print(f"FAIL: no language files in {i18n.LANG_DIR}", file=sys.stderr)
        return 1
    for code in langs:      # each one can be read
        if i18n.set_language(code) != code:
            print(f"FAIL: the {code} language file can't be read", file=sys.stderr)
            return 1
    i18n.set_language(i18n.ENGLISH)
    from onionwatch.ui.window import mainwindow  # noqa: F401
    from onionwatch.ui.settings import settingsdialog  # noqa: F401
    from onionwatch.ui.triggers import snip, windowpicker  # noqa: F401
    theme.app_icon()
    sounds.Library([]).load(sounds.DEFAULT_SOUND)
    print(f"OK: Onion Watch {__version__} self-test passed")
    return 0


def set_usage_count(argv: list[str]) -> int:
    """`OnionWatch.exe --usage-count on|off [--heard-from <answer>]`: the installer's
    "Count me in" box (and its "Where did you hear about Onion Watch?" page), saved
    to config.json before the app's first start, so an unticked box means nothing is
    ever sent but one anonymous "opt-out/installer" (usage.opt_out: no ID) when it was
    on until now. Other settings are kept; no window. 0 once saved."""
    i = argv.index("--usage-count")
    on = argv[i + 1:i + 2] == ["on"]
    cfg = settings.Config.load()
    if not on and cfg.usage_count:   # on until now: one anonymous opt-out first
        try:
            from onionwatch.core import usage
            log.info("--usage-count off: opt-out %s",
                     "sent" if usage.opt_out("installer") else "not sent")
        except Exception:  # noqa: BLE001 - never in the installer's way
            log.warning("--usage-count off: opt-out failed", exc_info=True)
    cfg.usage_count = on
    if on and "--heard-from" in argv:
        j = argv.index("--heard-from")
        cfg.stats_heard = " ".join(argv[j + 1:j + 2])[:40]
    try:
        cfg.save()
    except OSError as e:
        print(f"FAIL: couldn't save the settings ({e})", file=sys.stderr)
        return 1
    log.info("--usage-count: %s", "on" if on else "off")
    print(f"OK: the anonymous usage count is {'on' if on else 'off'}")
    return 0


def uninstall_count() -> int:
    """`OnionWatch.exe --uninstall-count`: the uninstaller's one "uninstall/<version>"
    for the anonymous usage count, only if it's switched on and was ever sent. No
    window. Always 0: an uninstall never waits on, or fails for, this."""
    try:
        from onionwatch.core import usage
        cfg = settings.Config.load()
        if cfg.stats_id:   # never counted: switched off, or from before the count
            log.info("--uninstall-count: %s", "sent" if usage.send_now(
                cfg, usage.uninstall_event()) else "not sent")
    except Exception:  # noqa: BLE001 - never in the uninstaller's way
        log.warning("--uninstall-count failed", exc_info=True)
    return 0


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    setup_logging()
    if "--usage-count" in sys.argv:
        sys.exit(set_usage_count(sys.argv))
    if "--uninstall-count" in sys.argv:
        sys.exit(uninstall_count())
    log.info("Onion Watch %s starting", __version__)
    # the language first: text is made in it from here on, some of it as modules load
    from onionwatch import i18n
    i18n.startup(settings.APP_DIR)
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OnionWatch.App")
    except Exception:  # noqa: BLE001
        log.debug("SetCurrentProcessExplicitAppUserModelID failed", exc_info=True)
    app = QApplication(sys.argv)
    app.setApplicationName("Onion Watch")
    app.setQuitOnLastWindowClosed(False)     # the tray keeps it going
    if i18n.is_rtl():                        # Arabic: every window mirrored
        from PySide6.QtCore import Qt
        app.setLayoutDirection(Qt.RightToLeft)
    from onionwatch.ui.kit import theme
    i18n.use_fonts(theme.font_families())
    i18n.translate_qt_buttons(app)
    if not claim_single_instance(RESTART_WAIT_S if RESTART_ARG in sys.argv else 0.0):
        log.info("another Onion Watch is running; asked it to come to the front")
        sys.exit(0)
    from onionwatch.core import usage
    usage.note(usage.mark_running(settings.APP_DIR))   # the last run didn't close itself?
    holder = {}
    app.instance_server = listen_for_second_launch(app, lambda: holder.get("w"))
    from onionwatch.ui.window import splash
    if TRAY_ARG not in sys.argv:   # Hoot hops about while the window is built
        splash.show()
    if i18n.is_rtl():
        from onionwatch.ui.kit.labelside import RtlStyle
        app.setStyle(RtlStyle())
    else:
        app.setStyle("Fusion")
    from onionwatch.ui.kit import theme
    app.setWindowIcon(theme.app_icon())
    from onionwatch.ui.window.mainwindow import MainWindow
    try:
        w = holder["w"] = MainWindow()
    except BaseException:
        splash.close()
        raise
    app.aboutToQuit.connect(w.shutdown)
    # new versions (updates.py) and the anonymous count (usage.py): each at most once a
    # day, unless switched off, also for a copy left running for days
    from PySide6.QtCore import QTimer
    from onionwatch.core import updates
    updates.cleanup()   # installers from an earlier update
    QTimer.singleShot(30_000, w.check_updates)
    QTimer.singleShot(40_000, w.send_usage)
    recheck = QTimer(w)
    recheck.timeout.connect(w.check_updates)
    recheck.timeout.connect(w.send_usage)
    recheck.start(6 * 3600 * 1000)
    if TRAY_ARG not in sys.argv or app.instance_server.show_requested:
        w.show()
    splash.close()
    sys.exit(app.exec())
