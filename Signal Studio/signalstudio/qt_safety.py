"""Small Qt compatibility guards for the plotting widgets.

Qt/Matplotlib cursor updates are visual only.  On some macOS + Qt builds a
+cursor update arriving while a window is being torn down can pass an invalid
+CoreGraphics color-space pointer to ``CGImageCreate`` and terminate Python
+inside Qt.  The native macOS cursor is preferable to a hard crash, so the
plot canvas simply ignores those cosmetic cursor requests on macOS.
"""
import sys

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg


class SafeFigureCanvasQTAgg(FigureCanvasQTAgg):
    """Figure canvas with a macOS guard for Qt cursor conversion."""

    def setCursor(self, cursor):  # noqa: N802 - Qt API spelling
        if sys.platform == "darwin":
            return
        return super().setCursor(cursor)
