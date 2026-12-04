"""The keys of the pop-up.

The pop-up can open while the user types in a different window. Thus a key
that the user typed for that window must not answer the pop-up. Only a
chord with Ctrl answers it:

    Ctrl+Return        allow, for the selected duration
    Ctrl+Shift+Return  allow once
    Ctrl+Escape        the default action (drop or reject)
    Ctrl+Shift+Escape  the default action, once
    Ctrl+Tab           select the next duration
    Ctrl+C             copy the selected text

While Ctrl and Shift are down, the pop-up shows the "once" mode. A modifier
key alone does nothing. All other keys beep and do nothing: also Space and
Return on a button, and Tab.
"""

from PyQt6.QtCore import Qt

ALLOW = "allow"
DENY = "deny"
NEXT_DURATION = "next-duration"
# Qt does the usual operation of the key (copy).
PASS = "pass"
# A modifier key alone: no beep.
NOTHING = "nothing"
BEEP = "beep"

_MODIFIER_KEYS = frozenset((
    Qt.Key.Key_Control,
    Qt.Key.Key_Shift,
    Qt.Key.Key_Alt,
    Qt.Key.Key_AltGr,
    Qt.Key.Key_Meta,
    Qt.Key.Key_Super_L,
    Qt.Key.Key_Super_R,
    Qt.Key.Key_Hyper_L,
    Qt.Key.Key_Hyper_R,
    Qt.Key.Key_CapsLock,
    Qt.Key.Key_NumLock,
    Qt.Key.Key_ScrollLock,
))

_CTRL = Qt.KeyboardModifier.ControlModifier
_SHIFT = Qt.KeyboardModifier.ShiftModifier


def action(key, mods):
    """The action of a key press with the modifiers mods."""
    if key in _MODIFIER_KEYS:
        return NOTHING
    # The Enter key of the keypad has the keypad modifier.
    mods = mods & ~Qt.KeyboardModifier.KeypadModifier
    if mods == _CTRL or mods == _CTRL | _SHIFT:
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            return ALLOW
        if key == Qt.Key.Key_Escape:
            return DENY
    if mods == _CTRL:
        if key == Qt.Key.Key_Tab:
            return NEXT_DURATION
        if key == Qt.Key.Key_C:
            return PASS
    return BEEP


def once_mode(key, mods, pressed):
    """True when Ctrl and Shift are both down after this key event.

    For the event of a modifier key, mods can tell the state before the
    event (X11) or after it (Wayland). Thus the key of the event decides.
    """
    ctrl = bool(mods & _CTRL)
    shift = bool(mods & _SHIFT)
    if key == Qt.Key.Key_Control:
        ctrl = pressed
    elif key == Qt.Key.Key_Shift:
        shift = pressed
    return ctrl and shift
