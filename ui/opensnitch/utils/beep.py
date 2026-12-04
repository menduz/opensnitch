"""The beep for a key that does nothing.

The package can set PLAYER and SOUND, for example paplay and bell.oga of
sound-theme-freedesktop. Without them, Qt gives its beep. Qt cannot beep on
Wayland, and XBell of Xwayland makes no sound.
"""

from PyQt6 import QtCore, QtWidgets

PLAYER = ""
SOUND = ""


def beep():
    if PLAYER != "" and SOUND != "":
        QtCore.QProcess.startDetached(PLAYER, [SOUND])
    else:
        QtWidgets.QApplication.beep()
