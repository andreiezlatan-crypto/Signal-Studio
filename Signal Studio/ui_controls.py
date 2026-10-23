"""Consistent form sizing and protection against accidental wheel edits."""
from PySide6 import QtCore, QtWidgets as Q


class WheelGuard(QtCore.QObject):
    def eventFilter(self, widget, event):
        if event.type() == QtCore.QEvent.Wheel and isinstance(
                widget, (Q.QAbstractSpinBox, Q.QComboBox, Q.QSlider)):
            # Values are edited with clicks/keys. The wheel scrolls the surrounding form.
            parent = widget.parentWidget()
            while parent is not None:
                if isinstance(parent, Q.QAbstractScrollArea):
                    Q.QApplication.sendEvent(parent.viewport(), event)
                    break
                parent = parent.parentWidget()
            return True
        return super().eventFilter(widget, event)


def install_wheel_guard():
    app = Q.QApplication.instance()
    if not hasattr(app, "signal_wheel_guard"):
        app.signal_wheel_guard = WheelGuard(app)
        app.installEventFilter(app.signal_wheel_guard)


def readable_forms(widget):
    for form in widget.findChildren(Q.QFormLayout):
        form.setRowWrapPolicy(Q.QFormLayout.WrapAllRows)
        form.setFieldGrowthPolicy(Q.QFormLayout.AllNonFixedFieldsGrow)
        form.setVerticalSpacing(8)
    for label in widget.findChildren(Q.QLabel):
        label.setWordWrap(True)
    for combo in widget.findChildren(Q.QComboBox):
        combo.setMinimumContentsLength(16)
        combo.setSizeAdjustPolicy(Q.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        combo.setSizePolicy(Q.QSizePolicy.Expanding, Q.QSizePolicy.Fixed)
        combo.setToolTip(combo.currentText())
        combo.currentTextChanged.connect(lambda text,box=combo:box.setToolTip(
            text+("\n\n"+box.property("help_description")+"\n\nF1: deschide ajutorul." if box.property("help_description") else "")))
    for box in widget.findChildren(Q.QAbstractSpinBox):
        box.setMinimumHeight(32)
    for tabs in widget.findChildren(Q.QTabWidget):
        tabs.setUsesScrollButtons(True)
        tabs.setElideMode(QtCore.Qt.ElideNone)
