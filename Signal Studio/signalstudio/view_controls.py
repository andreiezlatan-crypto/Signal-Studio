"""One set of display widgets, shared by sidebar and expanded dialog."""
import sys
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .localization import LocalizedComboBox, install_localization, tr
from .settings_sections import SettingsSection


class AdaptiveStackedWidget(Q.QWidget):
    """Only the visible page participates in Qt's height-for-width layout."""
    currentChanged = QtCore.Signal(int)

    def __init__(self):
        super().__init__()
        self.pages = []
        self.index = -1
        layout = Q.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSizeConstraint(Q.QLayout.SetMinimumSize)
        layout.setAlignment(QtCore.Qt.AlignTop)

    def addWidget(self, page):
        self.pages.append(page)
        self.layout().addWidget(page)
        page.setVisible(False)
        if self.index < 0:
            self.setCurrentIndex(0)

    def count(self): return len(self.pages)
    def widget(self, index): return self.pages[index]
    def currentIndex(self): return self.index
    def currentWidget(self): return self.pages[self.index] if self.index >= 0 else None
    def indexOf(self, page): return self.pages.index(page) if page in self.pages else -1

    def setCurrentIndex(self, index):
        if index == self.index or not 0 <= index < len(self.pages): return
        for i, page in enumerate(self.pages): page.setVisible(i == index)
        self.index = index
        self.layout().invalidate()
        self.updateGeometry()
        self.currentChanged.emit(index)


class SettingsForm(Q.QVBoxLayout):
    """Vertical label/control rows, including nested height-for-width widgets."""
    def addRow(self, *items):
        for item in items:
            if isinstance(item, str): item = Q.QLabel(item)
            if isinstance(item, Q.QLayout): self.addLayout(item)
            else: self.addWidget(item)


class GroupHeader(Q.QPushButton):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setPen(self.palette().color(QtGui.QPalette.ButtonText))
        painter.drawText(self.rect().adjusted(self.width()-27, 0, -8, 0),
                         QtCore.Qt.AlignCenter, '−' if self.isChecked() else '+')


class SettingsGroup(Q.QFrame):
    """A content-sized group; collapsing it removes its body from the layout."""
    def __init__(self, title, expanded=False):
        super().__init__()
        self.caption = title
        self.setObjectName('settingsGroupCard')
        layout = Q.QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.setSizeConstraint(Q.QLayout.SetMinimumSize)
        self.header = GroupHeader(title)
        self.header.setObjectName('settingsGroupHeader')
        if sys.platform != 'darwin': self.header.setCursor(QtCore.Qt.PointingHandCursor)
        from .studio_theme import icon
        glyph = next((glyph for word, glyph in (
            ('Culoare', 'palette'), ('Axe', 'axes'), ('Frecvență', 'axes'),
            ('Markere', 'marker'), ('Zone', 'region'), ('Ghidaje', 'signal'),
            ('aliniere', 'pan'), ('clock', 'preferences'), ('Mască', 'region'),
            ('fonturi', 'table'), ('Densitate', 'eye'), ('eye', 'eye'),
            ('Persistență', 'signal'), ('Redare', 'signal')) if word in title), 'settings')
        self.header.setIcon(icon(glyph, size=16))
        self.header.setCheckable(True)
        self.header.setToolTip('Deschide / închide acest grup de setări')
        self.body = Q.QWidget()
        self.form = SettingsForm(self.body)
        self.form.setContentsMargins(12, 4, 12, 12)
        self.form.setSpacing(7)
        self.form.setSizeConstraint(Q.QLayout.SetMinimumSize)
        layout.addWidget(self.header)
        layout.addWidget(self.body)
        self.header.toggled.connect(self.set_expanded)
        self.set_expanded(expanded)

    def set_expanded(self, expanded):
        self.header.setChecked(expanded)
        self.body.setVisible(expanded)
        self.updateGeometry()

    def matches(self, query):
        texts = [self.caption, tr(self.caption)]
        for child in self.findChildren(Q.QWidget):
            if isinstance(child, (Q.QLabel, Q.QAbstractButton)):
                texts.extend((child.text(), tr(child.text())))
        return all(word in ' '.join(texts).casefold() for word in query.casefold().split())


class DisplayPanel(Q.QWidget):
    def __init__(self, studio, pages, groups):
        super().__init__(); self.studio = studio
        self.groups = groups
        self._selected_channel = None
        self._resize_timer=QtCore.QTimer(self);self._resize_timer.setSingleShot(True);self._resize_timer.setInterval(16);self._resize_timer.timeout.connect(self.resize_to_page)
        layout = Q.QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0)
        row = Q.QFormLayout(); layout.addLayout(row)
        self.channel = LocalizedComboBox(); row.addRow('Canal selectat', self.channel)
        self.channel.setPlaceholderText(tr('Niciun canal încărcat'))
        self.channel.currentIndexChanged.connect(lambda i: studio.list.setCurrentRow(i) if i >= 0 else None)
        studio.list.currentRowChanged.connect(self.sync_channel)
        for signal in (studio.source_added, studio.source_removed, studio.source_renamed):
            signal.connect(self.sync_channel)
        self.sync_channel()
        self.tab_titles=[title for title,_ in pages];self.nav_buttons=[]
        eyebrow=Q.QLabel('TIP DE ANALIZĂ');eyebrow.setObjectName('settingsEyebrow');layout.addWidget(eyebrow)
        nav=Q.QHBoxLayout();nav.setContentsMargins(0,0,0,6);nav.setSpacing(5);layout.addLayout(nav)
        self.tabs=AdaptiveStackedWidget();self.tabs.setSizePolicy(Q.QSizePolicy.Preferred,Q.QSizePolicy.Maximum);layout.addWidget(self.tabs,0,QtCore.Qt.AlignTop)
        for index,(title,widget) in enumerate(pages):
            widget.setSizePolicy(Q.QSizePolicy.Preferred,Q.QSizePolicy.Minimum)
            # Nested form rows must retain the height of their actual controls,
            # including stylesheet padding and wrapped labels.
            for child in [widget, *widget.findChildren(Q.QWidget)]:
                if child.layout() is not None:
                    child.setMinimumSize(0, 0)
                    child.setMaximumSize(16777215, 16777215)
                    child.layout().setSizeConstraint(Q.QLayout.SetMinimumSize)
            self.tabs.addWidget(widget)
            from .studio_theme import icon
            button=Q.QPushButton(('Semnal', 'Eye', 'S-param')[index]);button.setObjectName('settingsDomain');button.setIcon(icon(('signal', 'eye', 'network')[index],size=16));button.setCheckable(True);button.setAutoExclusive(True);button.setMinimumHeight(31);button.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed);button.setToolTip(f"Setări: {title}");button.setAccessibleName(title)
            if sys.platform != 'darwin': button.setCursor(QtCore.Qt.PointingHandCursor)
            button.clicked.connect(lambda checked=False,i=index:self.tabs.setCurrentIndex(i));self.nav_buttons.append(button);nav.addWidget(button,1)
        self.tabs.currentChanged.connect(self.populate_page)
        self.tabs.currentChanged.connect(self.schedule_resize);self.tabs.currentChanged.connect(self.update_nav)
        studio.mode.currentTextChanged.connect(self.select_channel_page)
        from .appearance import current_appearance
        if current_appearance() is not None:
            current_appearance().changed.connect(self.schedule_resize)
        self.populate_page(0)
        self.sync_channel()
        self.schedule_resize()
        self.update_nav(0)

    def sync_channel(self, *_):
        blocker = QtCore.QSignalBlocker(self.channel)
        self.channel.clear(); self.channel.addItems([self.studio.channel_label(s) for s in self.studio.signals])
        self.channel.setCurrentIndex(self.studio.list.currentRow())
        self.channel.setEnabled(bool(self.studio.signals))
        del blocker
        selected=self.studio.selected()
        has_signal=selected is not None
        if hasattr(self,'tabs'):self.tabs.setVisible(True)
        if hasattr(self.studio,'sparam_group'):
            self.studio.sparam_group.setEnabled(has_signal and selected.kind=='sparameter')
        if hasattr(self.studio,'settings_sidebar'):
            self.studio.settings_sidebar.adjustSize();self.studio.settings_sidebar.updateGeometry()
        for group, kinds in self.groups:
            if kinds == (2,): group.body.setEnabled(has_signal and selected.kind=='sparameter')
        channel = selected.channel if selected is not None else None
        if hasattr(self, 'tabs') and channel != self._selected_channel:
            self._selected_channel = channel
            self.select_channel_page()

    def select_channel_page(self, *_):
        selected = self.studio.selected()
        if selected is not None:
            index = 2 if selected.kind == 'sparameter' else (1 if self.studio.mode.currentText() == 'Eye diagram' else 0)
            self.tabs.setCurrentIndex(index)

    def populate_page(self, index):
        page = self.tabs.widget(index)
        query = self.studio.settings_search.text()
        for group, kinds in self.groups:
            if index in kinds:
                # Shared controls move intact, preserving signal connections,
                # per-channel values, and the single source of truth.
                page.layout().addWidget(group)
                group.setVisible(not query or group.matches(query))
        self.schedule_resize()

    def set_tab_enabled(self,index,enabled):
        if 0<=index<len(self.nav_buttons):self.nav_buttons[index].setEnabled(enabled)

    def changeEvent(self, event):
        super().changeEvent(event)
        if hasattr(self, 'tabs') and event.type() in (QtCore.QEvent.StyleChange, QtCore.QEvent.FontChange):
            self.schedule_resize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'tabs') and event.size().width() != event.oldSize().width():
            self.schedule_resize()

    def schedule_resize(self,*_):
        self._resize_timer.start()

    def update_nav(self,index):
        for i,button in enumerate(self.nav_buttons):button.setChecked(i==index)

    def resize_to_page(self, *_):
        page = self.tabs.currentWidget()
        if page is not None:
            for child in reversed([page, *page.findChildren(Q.QWidget)]):
                if isinstance(child, (Q.QAbstractSpinBox, Q.QComboBox, Q.QPushButton)):
                    child.ensurePolished()
                    child.setMinimumHeight(max(child.sizeHint().height(), child.minimumSizeHint().height()))
                if child.layout() is not None:
                    child.setMinimumHeight(0)
                    child.layout().invalidate()
                    child.layout().activate()
                    if child.isVisibleTo(page):
                        required = child.layout().totalHeightForWidth(child.width())
                        child.setMinimumHeight(max(child.layout().minimumSize().height(), required))
                    child.updateGeometry()
        self.tabs.layout().invalidate()
        self.tabs.updateGeometry()
        self.updateGeometry()

    def select_matching_tab(self, query):
        if not query: return
        indices = [self.tabs.currentIndex(), *range(self.tabs.count())]
        for index in indices:
            if any(index in kinds and group.matches(query) for group, kinds in self.groups):
                self.tabs.setCurrentIndex(index)
                return


def build_display_panel(studio, sidebar, channel_group):
    """Three domain pages, with the actual shared widgets reused on each."""
    old = studio.settings_sections
    view, style, timing, masks = [old[name] for name in ('Vizualizare', 'Aspect', 'Sincronizare', 'Masca')]
    sources = [channel_group.layout(), view.form, style.form, timing.form, masks.form, studio.sparam_group.layout()]
    for widget in (channel_group, view, style, timing, masks):
        sidebar.removeWidget(widget)
        widget.hide()
    groups = []

    def group(title, kinds, expanded=False):
        section = SettingsGroup(title, expanded)
        groups.append((section, kinds))
        return section.form

    def move(name, target):
        widget = getattr(studio, name)
        source = next((form for form in sources if form.indexOf(widget) >= 0), None)
        if source is None: raise ValueError(f'Setting row missing: {name}')
        row = source.takeRow(widget)
        if row.labelItem is not None: target.addRow(row.labelItem.widget(), widget)
        else: target.addRow(widget)

    def moves(names, target):
        for name in names: move(name, target)

    def drain(source, target):
        while source.rowCount():
            row = source.takeRow(0)
            field = row.fieldItem.widget() if row.fieldItem is not None else None
            if field is None: continue
            if row.labelItem is not None: target.addRow(row.labelItem.widget(), field)
            else: target.addRow(field)

    appearance = group('Culoare și linie', (0, 1, 2), True)
    moves(('channel_role', 'channel_color', 'line_width', 'channel_line'), appearance)
    # The opacity row contains both the slider and its percentage editor.
    opacity_row = studio.channel_opacity.parentWidget()
    row = sources[0].takeRow(opacity_row)
    appearance.addRow(row.labelItem.widget(), opacity_row)

    axes = group('Axe, unități și zoom', (0, 1), True)
    moves(('mode', 'xunit', 'yunit', 'auto_view', 'center', 'tdiv', 'auto_y', 'ycenter', 'vdiv', 'scales_button'), axes)
    # This button has no public attribute; retain the existing action.
    for button in view.body.findChildren(Q.QPushButton):
        if button.text() == 'Reset zoom / Incadreaza tot':
            row = view.form.takeRow(button); axes.addRow(button); break

    sp_axes = group('Frecvență, dB / fază și axe', (2,), True)
    moves(('sparam_view', 'sparam_deembed_button', 'sparam_reset_deembed_button', 'sparam_auto_x', 'sparam_x_min', 'sparam_x_max', 'sparam_auto_y', 'sparam_y_min', 'sparam_y_max'), sp_axes)
    moves(studio.sparam_extra_groups['axes'],sp_axes)
    sp_minimum=group('Minim automat și prag', (2,))
    moves(('sparam_minimum', 'sparam_threshold'),sp_minimum);moves(studio.sparam_extra_groups['minimum'],sp_minimum)
    sp_markers = group('Markere și adnotări multiple', (2,))
    moves(studio.sparam_extra_groups['markers'],sp_markers)
    moves(('sparam_marker', 'sparam_marker_freq', 'sparam_marker_style', 'sparam_marker_size'), sp_markers)
    sp_zones = group('Zone colorate pe frecvență', (2,))
    moves(('sparam_zone', 'sparam_zone_start', 'sparam_zone_end', 'sparam_zone_alpha', 'sparam_zone_label', 'sparam_zone_color_button'), sp_zones)
    moves(studio.sparam_extra_groups['zones'],sp_zones)
    sp_grid=group('Grilă și subdiviziuni', (2,))
    move('sparam_grid',sp_grid);moves(studio.sparam_extra_groups['grid'],sp_grid)
    sp_legend=group('Legendă', (2,))
    move('sparam_legend',sp_legend);moves(studio.sparam_extra_groups['legend'],sp_legend)
    sp_labels=group('Titlu și etichete S-parameter', (2,))
    moves(studio.sparam_extra_groups['labels'],sp_labels)

    guides = group('Ghidaje și undershoot', (0,))
    move('signal_guides', guides)
    markers = group('Markere și zone colorate', (0, 1))
    moves(('marker_mode', 'roi_mode', 'zone_name', 'region_color_button', 'region_alpha'), markers)

    eye_axes = group('Fereastră eye și suprapuneri', (1,))
    moves(('crop_eye_button', 'eye_overlay', 'eye_colors', 'all_density_button', 'all_ch_button', 'eye_zero_time', 'eye_start_zero_button', 'eye_time_reset_button', 'eye_zero_voltage', 'comparison_button', 'align_eye_button'), eye_axes)
    eye_render = group('Densitate, culori și claritate eye', (1,))
    moves(('clear_eye_64', 'preset_scope_note', 'channel_tone', 'channel_eye_heatmap', 'cmap'), eye_render)
    studio.show_density_notice=Q.QCheckBox('Afiseaza nota despre estompare')
    studio.show_density_notice.setChecked(True);studio.show_density_notice.toggled.connect(studio.schedule)
    studio.show_density_notice.setToolTip('Arata sau ascunde textul Vizibilitate pe densitati modificata | masuratori complete, inclusiv la export.')
    eye_render.addRow(studio.show_density_notice)
    from .eye_density_controls import build_density_controls
    studio.eye_band_controls=build_density_controls(studio);eye_render.addRow(studio.eye_band_controls)
    note=Q.QLabel('Unele tranzitii reale sunt rare. Culorile indica densitatea relativa, nu separa sigur semnalul de zgomot. Datele si masuratorile raman complete.')
    note.setWordWrap(True);eye_render.addRow(note)
    moves(('channel_tone_preserve', 'channel_tone_floor', 'channel_tone_gamma', 'channel_tone_exposure', 'channel_tone_preset'), eye_render)
    moves(('channel_fine_eye', 'channel_cleanup', 'channel_cleanup_mode', 'channel_background', 'channel_cleanup_strength', 'channel_resolution', 'channel_publication', 'channel_clean_preset', 'channel_rx_preset', 'channel_probability_preset', 'probability_controls'), eye_render)
    moves(('binx', 'biny', 'log_density'), eye_render)

    persistence = group('Persistență și tranziții', (1,))
    moves(('clear_complete_eye', 'channel_persistence_ns', 'channel_persistence_position', 'channel_transition_view', 'full_capture'), persistence)
    alignment = group('Referință și aliniere temporală', (0, 1))
    moves(('clock', 'offset', 'align_button', 'auto_start_button'), alignment)
    synchronization = group('UI, clock și sincronizare eye', (1,))
    measurements = group('Măsurători eye și BER', (1,))
    moves(('vref', 'eye_center', 'eye_interpolation', 'eye_auto_measure', 'occupancy', 'ber_button'), measurements)
    drain(timing.form, synchronization)
    mask = group('Mască eye', (1,))
    drain(masks.form, mask)
    rendering = group('Redare și eșantioane', (0, 1))
    moves(('render_style', 'sample_points'), rendering)
    moves(('smoothing', 'contrast'), eye_render)
    labels = group('Etichete axe', (0, 1))
    moves(('xlabel', 'ylabel'), labels)
    fonts = group('Titlu, fonturi și export', (0, 1, 2))
    from .plot_presentation import PresentationControls
    studio.plot_presentation=PresentationControls();fonts.addRow(studio.plot_presentation)
    for key,box in studio.plot_presentation.checks.items():setattr(studio,'plot_show_'+key,box)
    studio.plot_legend_position=studio.plot_presentation.position
    studio.plot_presentation_preset=studio.plot_presentation.preset
    studio.plot_presentation.changed.connect(studio.schedule)
    moves(('title', 'xfont', 'yfont', 'mfont', 'title_font', 'legend_font', 'table_font', 'dpi'), fonts)
    # Preserve the remaining help text and existing actions in their domains.
    for field in [style.form.itemAt(i).widget() for i in range(style.form.count())]:
        if isinstance(field, Q.QPushButton):
            style.form.takeRow(field); fonts.addRow(field)
    drain(style.form, rendering)
    drain(view.form, markers)
    assert all(source.rowCount() == 0 for source in sources), 'Unassigned settings row'

    pages = []
    for title in ('Semnal în timp', 'Eye diagram', 'S-parameters'):
        page = Q.QWidget(); layout = Q.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSizeConstraint(Q.QLayout.SetMinimumSize)
        layout.setAlignment(QtCore.Qt.AlignTop)
        pages.append((title, page))
    # Park groups on a page until DisplayPanel assigns the shared ones.
    for section, kinds in groups:
        pages[kinds[0]][1].layout().addWidget(section)
    studio.settings_sections = {section.caption: section for section, _ in groups}
    studio.sparam_group = sp_axes.parentWidget()
    studio.sparam_page = pages[2][1]
    studio.display_panel = DisplayPanel(studio, pages, groups)
    for section, _ in groups:
        section.header.toggled.connect(studio.display_panel.resize_to_page)
    studio.probability_controls.header.toggled.connect(studio.display_panel.resize_to_page)
    studio.display_section = SettingsSection('Vizualizare', expanded=True)
    studio.display_section.header.hide();studio.display_section.form.addRow(studio.display_panel)
    sidebar.insertWidget(3, studio.display_panel)
    sidebar.parentWidget().adjustSize()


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
        self.panel_parent = studio.display_panel.parentWidget()
        self.panel_index = self.panel_parent.layout().indexOf(studio.display_panel)
        self.panel_parent.layout().removeWidget(studio.display_panel)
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
        self.panel_parent.layout().insertWidget(self.panel_index, panel)
        panel.show(); panel.resize_to_page(); self._restored = True

    def done(self, result):
        self.restore_panel(); super().done(result)

    def closeEvent(self, event):
        self.restore_panel(); super().closeEvent(event)
