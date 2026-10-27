"""Collapsible settings in a single outer scroll area, with local search."""
from PySide6 import QtCore,QtWidgets as Q
from .localization import tr


class SettingsSection(Q.QWidget):
    def __init__(self,title,expanded=False):
        super().__init__();self.caption=title
        layout=Q.QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(4)
        self.header=Q.QToolButton();self.header.setText(title);self.header.setCheckable(True)
        self.header.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.header.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed)
        self.body=Q.QWidget();self.form=Q.QFormLayout(self.body)
        self.form.setRowWrapPolicy(Q.QFormLayout.WrapAllRows);self.form.setSpacing(8)
        layout.addWidget(self.header);layout.addWidget(self.body)
        self.header.toggled.connect(self.set_expanded);self.header.setChecked(expanded);self.set_expanded(expanded)

    def set_expanded(self,expanded):
        self.header.setChecked(expanded);self.header.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.body.setVisible(expanded)

    def matches(self,query):
        text=[self.caption,tr(self.caption)]
        for widget in self.findChildren(Q.QWidget):
            if isinstance(widget,(Q.QLabel,Q.QAbstractButton)):text.extend((widget.text(),tr(widget.text())))
            text.append(widget.property('help_description') or '')
        return all(word in ' '.join(text).casefold() for word in query.casefold().split())
