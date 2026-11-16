"""Named presentation presets and selective copying between independent plots."""
import copy
import json
from PySide6 import QtCore, QtWidgets as Q
from .plot_tools import widget_value, set_widget_value

CATEGORIES = {'line':'Culoare, linie și opacitate', 'fonts':'Fonturi și export', 'axes':'Unități, limite și pas axe', 'labels':'Titlu și etichete', 'sparameter':'Grilă, legendă și adnotări S-parameter'}
SP_AXES=('sparam_x_step_ghz','sparam_y_step','sparam_minor_divisions','sparam_x_decimals','sparam_y_decimals','sparam_phase_unwrap')
FIELDS = {
    'fonts':('xfont','yfont','mfont','title_font','legend_font','table_font','dpi'),
    'labels':('title','xlabel','ylabel'),
    'axes':('xunit','yunit'),
}


def capture_style(studio):
    source=studio.selected()
    if source is None:raise ValueError('Selectează un canal.')
    return dict(version=1,domain='sparameter' if source.kind=='sparameter' else 'time',
        line=dict(color=source.color,line_width=source.line_width,line_style=source.line_style,opacity=source.opacity),
        fonts={key:widget_value(getattr(studio,key)) for key in FIELDS['fonts']},
        labels={key:widget_value(getattr(studio,key)) for key in FIELDS['labels']},
        sparameter={key:copy.deepcopy(value) for key,value in vars(source).items() if key.startswith('sparam_') and key not in ('sparam_values','sparam_parameter','sparam_view','sparam_auto_x','sparam_auto_y','sparam_x_min_ghz','sparam_x_max_ghz','sparam_y_min','sparam_y_max',*SP_AXES)},
        axes=dict(xunit=studio.xunit.currentText(),yunit=studio.yunit.currentText(),
                  limits=studio.quick_tools.limits(),sparam_view=source.sparam_view,sparameter={key:getattr(source,key) for key in SP_AXES}))


def apply_style(studio, style, categories):
    source=studio.selected()
    if source is None:raise ValueError('Selectează un canal.')
    if 'sparameter' in categories and (source.kind!='sparameter' or style['domain']!='sparameter'):raise ValueError('Grila, legenda și adnotările S-parameter necesită două grafice S-parameter.')
    if 'axes' in categories and style['domain']!=('sparameter' if source.kind=='sparameter' else 'time'):
        raise ValueError('Axele de frecvență nu se pot copia pe un semnal temporal sau invers.')
    tools=studio.quick_tools; tools.history.commit(); was_busy=tools.history.busy;tools.history.busy=True
    try:
        if 'line' in categories:
            for key,value in style['line'].items():setattr(source,key,copy.deepcopy(value))
            studio.sync_channel_controls(source)
        if 'sparameter' in categories:
            for key,value in style.get('sparameter',{}).items():setattr(source,key,copy.deepcopy(value))
            studio.sync_channel_controls(source)
        for category in ('fonts','labels'):
            if category in categories:
                for key,value in style[category].items():set_widget_value(getattr(studio,key),value)
        if 'axes' in categories:
            if source.kind=='sparameter':
                for key,value in style['axes'].get('sparameter',{}).items():setattr(source,key,value)
                studio.sync_channel_controls(source);studio.sparam_view.setCurrentText(style['axes']['sparam_view'])
            else:
                studio.xunit.setCurrentText(style['axes']['xunit']);studio.yunit.setCurrentText(style['axes']['yunit'])
            studio.render_timer.stop();studio.render();tools.apply_limits(style['axes']['limits'])
        else:studio.render_timer.stop();studio.render()
        tools.sync()
    finally:tools.history.busy=was_busy
    tools.history.commit()


class StyleDialog(Q.QDialog):
    def __init__(self, workspace, copy_mode=False):
        super().__init__(workspace); self.workspace=workspace;self.copy_mode=copy_mode
        self.setWindowTitle('Copiază aspectul' if copy_mode else 'Preseturi personale');self.resize(480,430)
        self.store=QtCore.QSettings('SignalStudio','SignalStudio')
        try:self.saved=json.loads(self.store.value('presentation/presets','{}'))
        except (ValueError,TypeError):self.saved={}
        if not isinstance(self.saved,dict):self.saved={}
        layout=Q.QVBoxLayout(self);form=Q.QFormLayout();layout.addLayout(form)
        self.source=Q.QComboBox()
        for p in workspace.panels:
            if p.studio.selected() is not None:self.source.addItem(f'G{p.number} · {p.studio.selected().name}',p.number)
        self.source.setCurrentIndex(max(0,self.source.findData(workspace.active.number)))
        form.addRow('Grafic sursă',self.source)
        self.names=Q.QComboBox();self.names.addItems(sorted(self.saved));self.name=Q.QLineEdit();self.name.setPlaceholderText('Ex.: Articol · S21')
        if not copy_mode:form.addRow('Preset salvat',self.names);form.addRow('Nume preset nou',self.name)
        self.categories={}
        for key,label in CATEGORIES.items():
            check=Q.QCheckBox(label);check.setChecked(key in ('line','fonts'));layout.addWidget(check);self.categories[key]=check
        if not copy_mode:
            self.names.currentTextChanged.connect(self.load_categories)
            self.load_categories(self.names.currentText())
        self.targets={}
        if copy_mode:
            layout.addWidget(Q.QLabel('Aplică pe:'))
            for p in workspace.panels:
                if p.studio.selected() is not None:
                    check=Q.QCheckBox(f'G{p.number} · {p.studio.selected().name}');check.setChecked(p is not workspace.active);layout.addWidget(check);self.targets[p.number]=check
        layout.addStretch();self.message=Q.QLabel();self.message.setWordWrap(True);layout.addWidget(self.message)
        if not copy_mode:
            save=Q.QPushButton('Salvează aspectul curent');save.clicked.connect(self.save);layout.addWidget(save)
        apply=Q.QPushButton('Copiază aspectul' if copy_mode else 'Aplică presetul pe graficul activ');apply.setProperty('primary',True);apply.clicked.connect(self.apply);layout.addWidget(apply)

    def selected_categories(self):return [key for key,check in self.categories.items() if check.isChecked()]

    def load_categories(self,name):
        if name in self.saved:
            for key,check in self.categories.items():check.setChecked(key in self.saved[name].get('categories',('line','fonts')))

    def save(self):
        try:
            name=self.name.text().strip()
            if not name:raise ValueError('Introdu un nume pentru preset.')
            if name in self.saved and Q.QMessageBox.question(self,'Preset existent','Înlocuiești presetul cu acest nume?')!=Q.QMessageBox.Yes:return
            if self.source.currentData() is None:raise ValueError('Încarcă un canal.')
            style=capture_style(self.workspace.panel(self.source.currentData()).studio)
            style['categories']=self.selected_categories();self.saved[name]=style
            self.store.setValue('presentation/presets',json.dumps(self.saved,ensure_ascii=False));self.store.sync()
            self.names.clear();self.names.addItems(sorted(self.saved));self.names.setCurrentText(name);self.message.setText('Preset salvat.')
        except Exception as exc:self.message.setText(str(exc))

    def apply(self):
        try:
            categories=self.selected_categories()
            if not categories:raise ValueError('Alege cel puțin o categorie de aspect.')
            if self.copy_mode:
                if self.source.currentData() is None:raise ValueError('Încarcă un canal.')
                style=capture_style(self.workspace.panel(self.source.currentData()).studio)
                targets=[self.workspace.panel(n).studio for n,check in self.targets.items() if check.isChecked() and n!=self.source.currentData()]
            else:
                if self.names.currentText() not in self.saved:raise ValueError('Alege un preset salvat.')
                style=self.saved[self.names.currentText()];targets=[self.workspace.active.studio]
            if not targets:raise ValueError('Alege cel puțin un grafic destinație.')
            if 'axes' in categories:
                for target in targets:
                    domain='sparameter' if target.selected().kind=='sparameter' else 'time'
                    if domain!=style['domain']:raise ValueError('Pentru aceste grafice copiază aspectul fără axele incompatibile.')
            if 'sparameter' in categories and (style['domain']!='sparameter' or any(target.selected().kind!='sparameter' for target in targets)):raise ValueError('Selectează numai grafice S-parameter pentru această categorie.')
            for target in targets:apply_style(target,style,categories)
            self.message.setText(f'Aspect aplicat pe {len(targets)} grafice. Poți anula cu Undo.')
        except Exception as exc:self.message.setText(str(exc))
