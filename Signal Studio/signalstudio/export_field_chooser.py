"""Choose measurement rows without adding a nested scroll area to Export."""
from PySide6 import QtCore,QtWidgets as Q
from .characteristics_panel import GROUPS
from .localization import tr, install_localization


class MeasurementChooser(Q.QDialog):
    def __init__(self,selected,parent=None,*,groups=None,title='Caracteristici pentru export'):
        super().__init__(parent);self.setWindowTitle(title);self.resize(650,620)
        outer=Q.QVBoxLayout(self);search=Q.QLineEdit();search.setPlaceholderText('Cauta: jitter, RMS, eye height, amplitudine...');outer.addWidget(search)
        self.tree=Q.QTreeWidget();self.tree.setHeaderHidden(True);outer.addWidget(self.tree,1)
        for group,rows in (GROUPS if groups is None else groups).items():
            top=Q.QTreeWidgetItem(self.tree,[group]);top.setFlags(top.flags()|QtCore.Qt.ItemIsUserCheckable|QtCore.Qt.ItemIsAutoTristate)
            for key,label,description in rows:
                item=Q.QTreeWidgetItem(top,[label]);item.setData(0,QtCore.Qt.UserRole,key);item.setToolTip(0,description)
                item.setFlags(item.flags()|QtCore.Qt.ItemIsUserCheckable);item.setCheckState(0,QtCore.Qt.Checked if key in selected else QtCore.Qt.Unchecked)
            top.setExpanded(True)
        row=Q.QHBoxLayout();outer.addLayout(row)
        for label,checked in [('Selecteaza tot',True),('Deselecteaza tot',False)]:
            button=Q.QPushButton(label);row.addWidget(button);button.clicked.connect(lambda _,c=checked:self.select_all(c))
        search.textChanged.connect(self.filter)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Ok|Q.QDialogButtonBox.Cancel);outer.addWidget(buttons)
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);install_localization().apply(self)

    def select_all(self,checked):
        for i in range(self.tree.topLevelItemCount()):self.tree.topLevelItem(i).setCheckState(0,QtCore.Qt.Checked if checked else QtCore.Qt.Unchecked)

    def selected_keys(self):
        return [self.tree.topLevelItem(i).child(j).data(0,QtCore.Qt.UserRole)
                for i in range(self.tree.topLevelItemCount()) for j in range(self.tree.topLevelItem(i).childCount())
                if self.tree.topLevelItem(i).child(j).checkState(0)==QtCore.Qt.Checked]

    def filter(self,query):
        for i in range(self.tree.topLevelItemCount()):
            group=self.tree.topLevelItem(i);visible=False
            for j in range(group.childCount()):
                item=group.child(j);match=all(word in (item.text(0)+' '+tr(item.text(0))).casefold() for word in query.casefold().split())
                item.setHidden(not match);visible|=match
            group.setHidden(not visible)
