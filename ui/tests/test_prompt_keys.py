"""The keys of the prompt dialog (opensnitch/dialogs/prompt/keys.py).

The pop-up can open while the user types in a different window. Only a
chord with Ctrl answers it; all other keys beep. Before, Space clicked the
focused Allow button, Return allowed and Escape dropped.
"""
from unittest.mock import patch

import pytest
from PyQt6 import QtCore
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QKeyEvent
from PyQt6.QtTest import QTest

import opensnitch.proto as proto
proto.import_()
from opensnitch.config import Config
from opensnitch.dialogs.prompt import constants, keys
from opensnitch.dialogs.prompt.dialog import PromptDialog

from tests.test_prompt_sandbox import _con

CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
NONE = Qt.KeyboardModifier.NoModifier
KEYPAD = Qt.KeyboardModifier.KeypadModifier


class TestAction:
    @pytest.mark.parametrize("key", [
        Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter,
        Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_A, Qt.Key.Key_Y,
    ])
    def test_a_key_without_ctrl_beeps(self, key):
        assert keys.action(key, NONE) == keys.BEEP
        assert keys.action(key, SHIFT) == keys.BEEP

    def test_ctrl_return_allows(self):
        assert keys.action(Qt.Key.Key_Return, CTRL) == keys.ALLOW
        assert keys.action(Qt.Key.Key_Return, CTRL | SHIFT) == keys.ALLOW
        assert keys.action(Qt.Key.Key_Enter, CTRL | KEYPAD) == keys.ALLOW

    def test_ctrl_escape_denies(self):
        assert keys.action(Qt.Key.Key_Escape, CTRL) == keys.DENY
        assert keys.action(Qt.Key.Key_Escape, CTRL | SHIFT) == keys.DENY

    def test_other_modifiers_beep(self):
        alt = Qt.KeyboardModifier.AltModifier
        meta = Qt.KeyboardModifier.MetaModifier
        assert keys.action(Qt.Key.Key_Return, CTRL | alt) == keys.BEEP
        assert keys.action(Qt.Key.Key_Return, CTRL | meta) == keys.BEEP

    def test_ctrl_chords(self):
        assert keys.action(Qt.Key.Key_Tab, CTRL) == keys.NEXT_DURATION
        assert keys.action(Qt.Key.Key_C, CTRL) == keys.PASS
        assert keys.action(Qt.Key.Key_Space, CTRL) == keys.BEEP
        assert keys.action(Qt.Key.Key_A, CTRL) == keys.BEEP

    @pytest.mark.parametrize("key", [
        Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta,
    ])
    def test_a_modifier_alone_is_silent(self, key):
        assert keys.action(key, NONE) == keys.NOTHING


class TestOnceMode:
    # The modifiers of the event of a modifier key can tell the state
    # before the event (X11) or after it (Wayland).
    def test_press_shift_with_ctrl_down(self):
        assert keys.once_mode(Qt.Key.Key_Shift, CTRL, True)
        assert keys.once_mode(Qt.Key.Key_Shift, CTRL | SHIFT, True)

    def test_press_ctrl_with_shift_down(self):
        assert keys.once_mode(Qt.Key.Key_Control, SHIFT, True)

    def test_ctrl_alone_is_not_once(self):
        assert not keys.once_mode(Qt.Key.Key_Control, NONE, True)
        assert not keys.once_mode(Qt.Key.Key_Control, CTRL, True)

    def test_release_of_one_ends_it(self):
        assert not keys.once_mode(Qt.Key.Key_Shift, CTRL | SHIFT, False)
        assert not keys.once_mode(Qt.Key.Key_Control, CTRL | SHIFT, False)


class TestDialog:
    """Key events sent to the focused Allow button of a visible pop-up."""

    @pytest.fixture(autouse=True)
    def setup(self, qapp):
        d = PromptDialog(appicon=QIcon())
        d._con = _con()
        d._local = True
        d._peer = "unix:/tmp/osui.sock"
        d._hostname = "localhost"
        d.stackedWidget.setCurrentIndex(constants.PAGE_MAIN)
        d.reset_widgets()
        d._render_connection(d._con)
        self.sent = []

        def send_rule():
            self.sent.append((d._default_action, d.durationCombo.currentIndex()))
            d.hide()

        d._send_rule = send_rule
        with patch("opensnitch.dialogs.prompt.dialog.beep") as beep:
            self.beep = beep
            d.show()
            d.allowButton.setFocus()
            self.dialog = d
            yield
        d.hide()
        d.deleteLater()

    def _duration(self):
        # Not 0 (once): the tests must see a change to once.
        self.dialog.durationCombo.setCurrentIndex(3)
        return 3

    @pytest.mark.parametrize("key", [
        Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_J,
    ])
    def test_a_key_without_ctrl_beeps_and_does_not_answer(self, key):
        QTest.keyClick(self.dialog.allowButton, key)
        assert self.sent == []
        assert self.dialog.isVisible()
        assert self.beep.call_count == 1

    def test_autorepeat_beeps_once(self):
        b = self.dialog.allowButton
        QTest.keyPress(b, Qt.Key.Key_J)
        repeat = QKeyEvent(QtCore.QEvent.Type.KeyPress, Qt.Key.Key_J, NONE, "j", True)
        QtCore.QCoreApplication.sendEvent(b, repeat)
        assert self.beep.call_count == 1
        assert self.sent == []

    def test_ctrl_return_allows_for_the_selected_duration(self):
        duration = self._duration()
        QTest.keyClick(self.dialog.allowButton, Qt.Key.Key_Return, CTRL)
        assert self.sent == [(Config.ACTION_ALLOW_IDX, duration)]
        assert self.beep.call_count == 0

    def test_ctrl_shift_return_allows_once(self):
        duration = self._duration()
        QTest.keyClick(self.dialog.allowButton, Qt.Key.Key_Return, CTRL | SHIFT)
        assert self.sent == [(Config.ACTION_ALLOW_IDX, 0)]
        # The pop-up hides before the release of Ctrl and Shift.
        assert not self.dialog._ctrl_once_engaged
        assert self.dialog.durationCombo.currentIndex() == duration
        assert self.dialog.whatCombo.isEnabled()

    def test_ctrl_escape_drops(self):
        duration = self._duration()
        QTest.keyClick(self.dialog.allowButton, Qt.Key.Key_Escape, CTRL)
        assert len(self.sent) == 1
        assert self.sent[0][0] != Config.ACTION_ALLOW_IDX
        assert self.sent[0][1] == duration

    def test_ctrl_tab_selects_the_next_duration(self):
        duration = self._duration()
        QTest.keyClick(self.dialog.allowButton, Qt.Key.Key_Tab, CTRL)
        assert self.dialog.durationCombo.currentIndex() == duration + 1
        assert self.sent == []
        assert self.beep.call_count == 0

    def test_ctrl_and_shift_down_show_the_once_mode(self):
        duration = self._duration()
        b = self.dialog.allowButton
        QTest.keyPress(b, Qt.Key.Key_Control)
        assert not self.dialog._ctrl_once_engaged
        QTest.keyPress(b, Qt.Key.Key_Shift, CTRL)
        assert self.dialog._ctrl_once_engaged
        assert self.dialog.durationCombo.currentIndex() == 0
        QTest.keyRelease(b, Qt.Key.Key_Shift, CTRL | SHIFT)
        assert not self.dialog._ctrl_once_engaged
        assert self.dialog.durationCombo.currentIndex() == duration
        QTest.keyRelease(b, Qt.Key.Key_Control, CTRL)
        assert self.beep.call_count == 0

    def test_the_filter_stops_when_the_pop_up_hides(self):
        self.dialog.hide()
        QTest.keyClick(self.dialog.allowButton, Qt.Key.Key_Space)
        assert self.beep.call_count == 0
