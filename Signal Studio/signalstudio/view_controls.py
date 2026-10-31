"""One set of display widgets, shared by sidebar and expanded dialog."""
from PySide6 import QtCore, QtWidgets as Q
from .localization import LocalizedComboBox, install_localization, tr
from .settings_sections import SettingsSection


class DisplayPanel(Q.QWidget):
    def __init__(self, studio, pages):
        super().__init__(); self.studio = studio
        layout = Q.QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0)
        row = Q.QFormLayout(); layout.addLayout(row)
        self.channel = LocalizedComboBox(); row.addRow('Canal selectat', self.channel)
        self.channel.currentIndexChanged.connect(lambda i: studio.list.setCurrentRow(i) if i >= 0 else None)
        studio.list.currentRowChanged.connect(self.sync_channel)
        for signal in (studio.source_added, studio.source_removed, studio.source_renamed):
            signal.connect(self.sync_channel)
        self.sync_channel()
        self.tabs = Q.QTabWidget(); layout.addWidget(self.tabs)
        self.tabs.setUsesScrollButtons(True)
        for title, widget in pages:
            self.tabs.addTab(widget, title)
        self.tabs.currentChanged.connect(self.resize_to_page)
        note = Q.QLabel('Persistenta selecteaza doar intervalul desenat. Masuratorile raman pe captura intreaga. Clock-ul, PLL si UI se seteaza in Sincronizare.')
        note.setWordWrap(True); layout.addWidget(note)
        self.resize_to_page()

    def sync_channel(self, *_):
        blocker = QtCore.QSignalBlocker(self.channel)
        self.channel.clear(); self.channel.addItems([self.studio.channel_label(s) for s in self.studio.signals])
        self.channel.setCurrentIndex(self.studio.list.currentRow())
        del blocker

    def resize_to_page(self, *_):
        # The surrounding sidebar/dialog supplies the only vertical scroll area.
        for i in range(self.tabs.count()):
            self.tabs.widget(i).setSizePolicy(Q.QSizePolicy.Preferred,
                Q.QSizePolicy.Preferred if i == self.tabs.currentIndex() else Q.QSizePolicy.Ignored)
        self.tabs.updateGeometry(); self.updateGeometry()

    def select_matching_tab(self, query):
        words = query.casefold().split()
        for i in range(self.tabs.count()):
            page = self.tabs.widget(i); texts = [self.tabs.tabText(i), tr(self.tabs.tabText(i))]
            for widget in page.findChildren(Q.QWidget):
                if isinstance(widget, (Q.QLabel, Q.QAbstractButton)):
                    texts.extend((widget.text(), tr(widget.text())))
            if all(word in ' '.join(texts).casefold() for word in words):
                self.tabs.setCurrentIndex(i); return


def build_display_panel(studio, sidebar, channel_group):
    """Move existing controls instead of making an incomplete second copy."""
    view = studio.settings_sections.pop('Vizualizare')
    style = studio.settings_sections.pop('Aspect')
    for widget in (channel_group, view, style): sidebar.removeWidget(widget)
    form = channel_group.layout()
    clarity=Q.QWidget();clarity_form=Q.QFormLayout(clarity)
    def move(name,target,source=form):
        widget=getattr(studio,name);row=source.takeRow(widget)
        if row.labelItem is not None:target.addRow(row.labelItem.widget(),widget)
        else:target.addRow(widget)
    for name in ('clear_eye_64','preset_scope_note','channel_tone','channel_eye_heatmap'):move(name,clarity_form)
    studio.show_density_notice=Q.QCheckBox('Afiseaza nota despre estompare')
    studio.show_density_notice.setChecked(True);studio.show_density_notice.toggled.connect(studio.schedule)
    studio.show_density_notice.setToolTip('Arata sau ascunde textul Vizibilitate pe densitati modificata | masuratori complete, inclusiv la export.')
    clarity_form.insertRow(2,studio.show_density_notice)
    move('cmap',clarity_form,style.form)
    from .eye_density_controls import build_density_controls
    studio.eye_band_controls=build_density_controls(studio);clarity_form.addRow(studio.eye_band_controls)
    note=Q.QLabel('Unele tranzitii reale sunt rare. Culorile indica densitatea relativa, nu separa sigur semnalul de zgomot. Datele si masuratorile raman complete.')
    note.setWordWrap(True);clarity_form.addRow(note)
    move('channel_tone_preserve',clarity_form)
    contrast=SettingsSection('Contrast si expunere',expanded=False);clarity_form.addRow(contrast)
    for name in ('channel_tone_floor','channel_tone_gamma','channel_tone_exposure','channel_tone_preset'):move(name,contrast.form)
    persistence=SettingsSection('Persistenta temporala (waveform)',expanded=False);clarity_form.addRow(persistence)
    for name in ('clear_complete_eye','channel_persistence_ns','channel_persistence_position','channel_transition_view','full_capture'):move(name,persistence.form)
    for section in (view, style):
        section.set_expanded(True); section.header.hide()
    channel_group.setTitle('')
    studio.display_panel = DisplayPanel(studio, [('Claritate eye',clarity),('Canal si zgomot', channel_group),
        ('Axe si suprapunere', view), ('Redare si fonturi', style)])
    section = SettingsSection('Vizualizare', expanded=True)
    section.form.addRow(studio.display_panel)
    studio.display_section = section
    studio.settings_sections = {'Vizualizare': section, **studio.settings_sections}
    sidebar.insertWidget(3, section)


class ViewControlsDialog(Q.QDialog):
    def __init__(self, studio):
        super().__init__(studio); self.studio = studio; self._restored = False
        self.setWindowTitle('Vizualizare — toate setarile de afisare'); self.resize(740, 820)
        outer = Q.QVBoxLayout(self)
        reset = Q.QPushButton('Reset vizualizare'); reset.clicked.connect(studio.reset_display_settings); outer.addWidget(reset)
        self.search = Q.QLineEdit(); self.search.setPlaceholderText('Cauta setari: font, persistenta, scara...')
        self.search.setClearButtonEnabled(True); outer.addWidget(self.search)
        self.search.textChanged.connect(studio.display_panel.select_matching_tab)
        self.scroll = Q.QScrollArea(); self.scroll.setWidgetResizable(True)
        studio.display_section.form.removeWidget(studio.display_panel)
        self.scroll.setWidget(studio.display_panel); studio.display_panel.show(); outer.addWidget(self.scroll, 1)
        self.tabs = studio.display_panel.tabs; self.channel = studio.display_panel.channel
        self.controls = {name: value for name, value in vars(studio).items()
                        if isinstance(value, Q.QWidget) and studio.display_panel.isAncestorOf(value)}
        close = Q.QDialogButtonBox(Q.QDialogButtonBox.Close);close.button(Q.QDialogButtonBox.Close).setText('Inchide')
        close.rejected.connect(self.reject); outer.addWidget(close)
        install_localization().apply(self)

    def restore_panel(self):
        if self._restored: return
        panel = self.scroll.takeWidget()
        self.studio.display_section.form.addRow(panel); panel.show(); self._restored = True

    def done(self, result):
        self.restore_panel(); super().done(result)

    def closeEvent(self, event):
        self.restore_panel(); super().closeEvent(event)
