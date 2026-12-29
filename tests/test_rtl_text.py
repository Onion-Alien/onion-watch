"""Arabic with names in Latin letters in it: a sentence that starts with one still reads
right to left (its full stop on the left), and a trigger's name sits on the right, beside
its picture. Qt takes both from the first letter. A name still reads its own way."""
import re
import unicodedata
from typing import Any

import pytest
import test_ui
from PySide6.QtGui import Qt, QTextDocument, QTextLayout
from PySide6.QtWidgets import QLabel
from test_ui import as_qimage, banner

from onionwatch import i18n
from onionwatch.i18n import _

fake_screen, tab = test_ui.fake_screen, test_ui.tab   # the same stand-ins
_A, _D = Qt.AlignmentFlag, Qt.LayoutDirection


@pytest.fixture
def arabic(qapp):
    assert i18n.set_language("ar") == "ar"
    qapp.setLayoutDirection(_D.RightToLeft)
    yield
    qapp.setLayoutDirection(_D.LeftToRight)
    i18n.set_language(i18n.ENGLISH)


def _x(text: str, at: int) -> float:
    """Where letter `at` of `text` starts, as Qt lays it out."""
    layout = QTextLayout(text)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(5000)
    layout.endLayout()
    x: Any = line.cursorToX(at)
    return x[0] if isinstance(x, tuple) else x


@pytest.mark.parametrize("name", ["Realm Online", "ضحك"])
def test_the_full_stop_is_at_the_left_end(arabic, name):
    text = _("{name} is minimized. Restore it, then try again.", name=name)
    assert text.endswith(".")
    assert _x(text, len(text) - 1) < min(_x(text, i) for i in range(len(text) - 1))
    at = text.index(name)       # the name itself: its own way
    xs = [_x(text, i) for i in range(at + 1, at + len(name))]
    assert xs == sorted(xs, reverse=name != "Realm Online")


def test_every_arabic_line_reads_right_to_left(qapp):
    wrong = []
    try:
        i18n.set_language("ar")
        for value in i18n._catalog.values():
            for text in [value] if isinstance(value, str) else value:
                shown = re.sub(r"\{[^{}]*\}", "X", text)   # (a name in Latin letters)
                if Qt.mightBeRichText(shown):
                    doc = QTextDocument()
                    doc.setHtml(shown)
                    shown = doc.toPlainText()
                for line in shown.split("\n"):
                    ways = [w for c in line
                            if (w := unicodedata.bidirectional(c)) in ("L", "R", "AL")]
                    if "AL" in ways and ways[0] == "L":
                        wrong.append(text)
    finally:
        i18n.set_language(i18n.ENGLISH)
    assert not wrong


def test_only_the_marks_are_new():
    shipped = i18n._read(i18n.LANG_DIR / "ar.json")
    try:
        for code in i18n.codes():
            i18n.set_language(code)
            if code not in i18n.RTL:
                assert not [k for k, v in i18n._catalog.items() if i18n.RLM in str(v)], code
                continue
            for key, value in i18n._catalog.items():
                both = zip([value], [shipped[key]]) if isinstance(value, str) else \
                    zip(value, shipped[key], strict=True)
                for now, was in both:
                    assert now.replace(i18n.RLM, "") == was.replace(i18n.RLM, "")
    finally:
        i18n.set_language(i18n.ENGLISH)


def test_a_cards_name_is_beside_its_picture(arabic, tab):
    tab._new(as_qimage(banner()), "Rare spawn!")
    name = list(tab.rows.values())[-1].name
    assert name.alignment() & _A.AlignRight and name.alignment() & _A.AlignAbsolute
    assert name.text() == "Rare spawn!"


@pytest.mark.parametrize("rtl", [False, True])
def test_a_label_sits_on_the_apps_side(qapp, rtl):
    from onionwatch.ui.kit.labelside import RtlStyle
    style = RtlStyle()
    qapp.setLayoutDirection(_D.RightToLeft if rtl else _D.LeftToRight)
    try:
        for kind, first in ((_A.AlignVCenter, True), (_A.AlignRight, False)):
            lab = QLabel("Rare spawn")
            lab.setAlignment(kind)
            lab.setStyleSheet("background: white; color: black")
            lab.resize(400, 40)
            for _again in range(2):
                style.polish(lab)
            img = lab.grab().toImage()
            back = img.pixel(0, 0)
            xs = [x for x in range(img.width()) for y in range(img.height())
                  if img.pixel(x, y) != back]
            assert xs and (min(xs) > 200) == (rtl == first)
        middle = QLabel("Rare spawn")
        middle.setAlignment(_A.AlignCenter)
        style.polish(middle)
        assert middle.alignment() == _A.AlignCenter
    finally:
        qapp.setLayoutDirection(_D.LeftToRight)
