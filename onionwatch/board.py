"""Onion Watch inside Onion Board: the add-on module's entry point (module.json's
"entry"). Onion Board loads the `onionwatch` package from the module's folder,
imports this and calls create(host) with itself as the host (onionwatch.host.Host).
What comes back is the whole Triggers tab: Triggers / Log pages with the alarm
bar over them and the Playing now bar under them (ui.pages).

The board has no tray icon or settings window of Onion Watch's own: sounds are
the board's, played through the board (into the mic / cable mix), and the
settings stay in the board's config. A Settings tab beside Triggers / Log has what
Onion Watch is, its Watching settings and the board's *Remove Onion Watch…*
(ui.boardsettings). A ringing trigger shows the red bar at the
top of the tab and flashes the taskbar button; Stop all on the board stops it too.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QMenu, QPushButton, QVBoxLayout, QWidget

from onionwatch import __version__, i18n
from onionwatch.ui.kit import kit, theme
from onionwatch.core import usage
from onionwatch.host import API_VERSION, missing
from onionwatch.i18n import _


class IncompatibleHost(RuntimeError):
    """The host is too old for this Onion Watch (or isn't a host at all)."""


def check(host) -> None:
    """Refuse a host this version can't run in, with a message for the user."""
    lacks = missing(host)
    if lacks:
        raise IncompatibleHost(_("it isn't a triggers host (it has no {names})",
                                names=", ".join(lacks)))
    v = getattr(host, "api_version", 0)
    if not isinstance(v, int) or v < API_VERSION:
        raise IncompatibleHost(_("this Onion Watch ({version}) needs a newer {host}: update it "
                                "first", version=__version__,
                                host=getattr(host, "name", "host")))


def create(host, parent=None) -> BoardPanel:
    """The Triggers tab. A board that passes `parent` (the page it goes on) gets it made
    there: moving a finished tab of a thousand widgets into the window restyles every
    one of them again, a good part of the time it took to open."""
    # the board's language (its optional host.language(); Windows' on an older board),
    # set before the page's modules load: some of their text is made as they do
    i18n.follow_host(host)
    app = QApplication.instance()
    if app is not None:
        i18n.translate_qt_buttons(app)
    check(host)
    # Hoot is drawn with the board's style kit when it has one at least as new as ours
    # (its optional host.kit()), so he wears the same outfit as Bun
    kit.use_host(host)
    return BoardPanel(host, parent)


class BoardPanel(QWidget):
    """The Triggers tab as Onion Board shows it. The board calls sounds_changed(),
    retheme(), cancel_pending(), stop_ringing() and shutdown() on it, and follows
    active_changed for the tab's live dot."""
    active_changed = Signal(bool)

    version = __version__
    api_version = API_VERSION

    def __init__(self, host, parent=None):
        super().__init__(parent)
        from onionwatch.ui.triggers.alarmbar import AlarmBar
        from onionwatch.ui.triggers.pages import TriggerPages
        from onionwatch.ui.triggers.triggerspanel import TriggersTab
        self.host = host
        theme.follow_host(host)
        # the board owns the app's direction; on a board that hasn't mirrored the app (an
        # older one, the tab following Windows' Arabic) only this tab is mirrored
        app = QApplication.instance()
        if i18n.is_rtl() and (app is None or app.layoutDirection() != Qt.RightToLeft):
            self.setLayoutDirection(Qt.RightToLeft)
        v = QVBoxLayout(self)
        # no top margin: the owl lines up with the board's onion (ui.pages.LOGO_BOX)
        v.setContentsMargins(0, 0, 0, 0)   # the owl level with the board's onion (pages)
        v.setSpacing(8)
        # the features used go to the board's own anonymous count (its optional
        # count(): an older board has none, and then nothing is counted at all)
        usage.forward_to(getattr(host, "count", None))
        # made inside this tab, and the pages too, not moved in when done (see create)
        self.panel = TriggersTab(host, self)
        # the board adds "Remove Onion Watch…" to btn_more's menu: a menu of its own,
        # never shown, that the Settings tab turns into its Remove button
        self.btn_more = QPushButton(self)
        self.btn_more.setMenu(QMenu(self.btn_more))
        self.btn_more.hide()
        self.alarm = AlarmBar(self.panel)
        self.pages = TriggerPages(self.panel, top=[self.alarm], parent=self, logo=True,
                                  settings_menu=self.btn_more.menu())
        self.panel.pages = self.pages
        v.addWidget(self.pages, 1)
        self.panel.active_changed.connect(self.active_changed)
        self.panel.active_changed.connect(self._count_setup)
        self.panel.fired.connect(self._on_fired)
        self._count_setup(True)

    def _count_setup(self, on: bool):
        """The features the triggers are set up with (usage.SET_UP), for the board's
        count: now, and each time watching starts."""
        if on:
            for key in usage.setup_features(self.host.screen):
                usage.used(key)

    def _on_fired(self, t):
        self.host.notify(t.name, self.panel.alert_text(t))
        win = self.window()
        if win is not None:
            QApplication.alert(win, 0 if t.ring else 3000)   # flash the taskbar button

    # ------------------------------------------------------------------ for the host
    def is_active(self) -> bool:
        return self.panel.is_active()

    def sounds_changed(self):
        self.panel.sounds_changed()

    def retheme(self):
        theme.follow_host(self.host)
        self.panel.retheme()
        self.pages.retheme()

    def cancel_pending(self):
        """Stop all on the board: sounds still waiting out a trigger's wait are
        dropped, and ringing stops."""
        self.panel.cancel_pending()
        self.panel.stop_ringing()

    def stop_ringing(self):
        self.alarm.stop()

    def fit_parts(self) -> dict[str, QWidget]:
        return self.panel.fit_parts()

    def shutdown(self):
        """Let go of everything the tab started, so the board can free it (and, once the
        add-on is removed, this copy of the add-on): the watcher's thread, every timer,
        the count forwarded to the board, the Qt buttons' translator. Nothing of the tab
        is called back afterwards."""
        self.panel.stop_ringing()
        self.panel.shutdown()
        for timer in self.findChildren(QTimer):
            timer.stop()
        usage.forward_to(None)
        i18n.release_qt_buttons()
