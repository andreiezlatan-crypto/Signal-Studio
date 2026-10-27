"""Per-plot presentation preferences. Never delete or recompute measurements."""
from dataclasses import dataclass
import math
import numbers
from PySide6 import QtWidgets as Q,QtCore


def unavailable(value):
    if value is None:return True
    if isinstance(value,numbers.Real):return not math.isfinite(value)
    return isinstance(value,str) and value.strip().upper().startswith('N/A')


@dataclass
class TablePreferences:
    hide_na:bool=True
    selected_keys:list[str] | None=None

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict):return cls()
        keys=data.get('selected_keys')
        if keys is not None and (not isinstance(keys,list) or not all(isinstance(k,str) for k in keys)):keys=None
        return cls(hide_na=bool(data.get('hide_na',True)),selected_keys=keys.copy() if keys is not None else None)

    def accepts(self,key,value):
        return (self.selected_keys is None or key in self.selected_keys) and (not self.hide_na or not unavailable(value))


class MeasurementTable(Q.QTableWidget):
    """Wrap long labels and fit row heights when fonts or panel sizes change."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.setWordWrap(True)
        self._fit_timer=QtCore.QTimer(self);self._fit_timer.setSingleShot(True);self._fit_timer.timeout.connect(self.fit_contents)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'_fit_timer'):self._fit_timer.start(0)

    def fit_contents(self):
        if self.columnCount()<2:return
        width=max(self.sizeHintForColumn(0),self.horizontalHeader().sectionSizeHint(0))+12
        limit=max(90,int(self.viewport().width()*.65))
        target=min(width,limit)
        if self.columnWidth(0)!=target:self.setColumnWidth(0,target)
        self.resizeRowsToContents()


def style_table(widget,pixels):
    """Explicit pixel sizing remains independent of the global UI scale."""
    widget.setProperty('studio_fixed_font_px',pixels)
    font=Q.QApplication.font()
    if pixels:font.setPixelSize(pixels)
    if widget.font()!=font:widget.setFont(font)
    if pixels:
        css=f'QTableWidget,QTreeWidget,QHeaderView,QHeaderView::section {{font-size:{pixels}px;}}'
    else:css=''
    if widget.styleSheet()!=css:widget.setStyleSheet(css)
    if isinstance(widget,Q.QTableWidget):
        height=max(23,round((pixels or font.pixelSize() or 12)*1.8))
        if widget.verticalHeader().defaultSectionSize()!=height:widget.verticalHeader().setDefaultSectionSize(height)
