"""Which side a label's words sit on when the app reads right to left (Arabic): the same
as Onion Board's soundboard/ui/kit/layout/labelside.py. Inside Onion Board, the board's own
does it for the add-on's labels too."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QProxyStyle, QWidget

_A = Qt.AlignmentFlag
_SET = _A.AlignAbsolute | _A.AlignHCenter | _A.AlignJustify


class RtlStyle(QProxyStyle):
    """Fusion for a right-to-left app: each label is put right as Qt styles it."""

    def __init__(self):
        super().__init__("Fusion")

    def polish(self, arg):
        super().polish(arg)
        if isinstance(arg, QWidget):
            keep_side(arg)


def keep_side(w: QWidget) -> None:
    """Qt puts a label's words on the side their own letters are read from, so in Arabic a
    trigger called "Rare spawn" sat on the left, away from its picture on the right. This
    puts label `w`'s on the app's side whatever they're written in; the words themselves
    are still read their own way. A second call changes nothing."""
    if isinstance(w, QLabel) and w.isRightToLeft() and not (at := w.alignment()) & _SET:
        side = _A.AlignLeft if at & _A.AlignRight else _A.AlignRight
        w.setAlignment((at & _A.AlignVertical_Mask) | side | _A.AlignAbsolute)
