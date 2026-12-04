"""Readable measurement legend with definitions and explicit unavailable values."""
import csv
from pathlib import Path
from PySide6 import QtWidgets as Q, QtCore
from .localization import LocalizedComboBox, tr
from .table_view import TablePreferences, unavailable
from matplotlib.ticker import EngFormatter
from .signal_characteristics import MODELS
from .eye_measurements import EYE_FIELDS, EYE_KEYS, EYE_LABELS, format_eye_value

# key, display name, definition
GROUPS={
"Amplitudine si niveluri":[
("min_v","Minim","Cea mai mica tensiune cu populatie nenula."),
("max_v","Maxim","Cea mai mare tensiune cu populatie nenula."),
("peak_to_peak_v","Amplitudine P2P","Maxim minus minim; nu este jitter temporal."),
("mean_v","Medie / componenta DC","Medie ponderata cu populatia pentru eye-grid."),
("rms_v","RMS total","Radacina mediei patratelor tensiunii; include componenta DC."),
("std_v","Deviatie standard tensiune","Dispersia tensiunii in captura; include si modulatia, nu doar zgomotul."),
("ac_rms_v","RMS AC","RMS dupa eliminarea mediei."),
("mean_abs_v","Medie absoluta","Media valorilor absolute ale tensiunii."),
("crest_factor","Factor de creasta","Maxim absolut / RMS total, fara unitate."),
("low_level_p5_v","Nivel P5","Percentila 5 a tensiunii din waveform."),
("high_level_p95_v","Nivel P95","Percentila 95 a tensiunii din waveform."),
("amplitude_p95_p5_v","Amplitudine P95-P5","Diferenta dintre percentilele 95 si 5."),
("overshoot_p95_percent","Overshoot fata de P95","(Max-P95)/(P95-P5) x 100. Referinta robusta, nu rail nominal."),
("undershoot_p5_percent","Undershoot fata de P5","(P5-Min)/(P95-P5) x 100.")],
"Timing si impulsuri (waveform)":[
("threshold_v","Prag fronturi","Pragul Vref ales in Sincronizare; interpolare liniara intre esantioane."),
("rising_edges","Fronturi crescatoare","Numarul trecerilor crescatoare prin prag."),
("falling_edges","Fronturi descrescatoare","Numarul trecerilor descrescatoare prin prag."),
("frequency_hz","Frecventa fronturilor cresc.","1 / interval median intre fronturi crescatoare. Pentru date NRZ nu este rata de biti."),
("period_median_s","Interval median fronturi","Distanta mediana intre doua fronturi crescatoare consecutive."),
("period_mean_s","Interval mediu fronturi","Media intervalelor intre fronturi crescatoare."),
("period_min_s","Interval minim fronturi","Cel mai scurt interval intre fronturi crescatoare."),
("period_max_s","Interval maxim fronturi","Cel mai lung interval intre fronturi crescatoare."),
("rise_10_90_s","Rise time 10-90%","Mediana duratelor 10-90%, niveluri calculate din P5/P95."),
("fall_10_90_s","Fall time 90-10%","Mediana duratelor 90-10%, niveluri calculate din P5/P95."),
("positive_pulse_median_s","Impuls pozitiv median","Durata dintre frontul crescator si urmatorul front descrescator."),
("positive_pulse_min_s","Impuls pozitiv minim","Cea mai scurta durata pozitiva observata."),
("positive_pulse_max_s","Impuls pozitiv maxim","Cea mai lunga durata pozitiva observata."),
("negative_pulse_median_s","Impuls negativ median","Durata dintre frontul descrescator si urmatorul front crescator."),
("negative_pulse_min_s","Impuls negativ minim","Cea mai scurta durata negativa observata."),
("negative_pulse_max_s","Impuls negativ maxim","Cea mai lunga durata negativa observata."),
("time_high_percent","Timp peste prag","Fractia din durata capturii peste Vref, cu interpolarea traversarilor."),
("duty_cycle_percent","Duty cycle periodic","Mediana latimilor pozitive / perioada mediana; interpretabil pentru clock periodic.")],
"Jitter observat (fara extrapolare BER)":[
("period_jitter_pp_s","Jitter interval P2P","Max(interval)-min(interval), fronturi crescatoare; jitter de perioada doar pentru clock periodic."),
("period_jitter_rms_s","Jitter interval RMS","Deviatia standard a intervalelor; pentru NRZ include si lungimea sirurilor de biti."),
("cycle_jitter_pp_s","Cycle-to-cycle P2P","Max-min din diferentele dintre intervale consecutive; relevant pentru clock."),
("cycle_jitter_rms_s","Cycle-to-cycle RMS","Deviatia standard a diferentelor dintre intervale consecutive."),
("cycle_jitter_peak_s","Cycle-to-cycle varf absolut","Maximul absolut al diferentei dintre doua intervale consecutive."),
("tie_fitted_pp_s","TIE ajustat P2P","Disponibil in model Clock / periodic: abateri ale fronturilor crescatoare fata de grila liniara ajustata."),
("tie_fitted_rms_s","TIE ajustat RMS","Deviatia standard a abaterilor fata de clock-ul ajustat; deriva liniara este eliminata, fara PLL/CDR."),
("fitted_clock_frequency_hz","Frecventa clock ajustat","Panta ajustarii liniare a fronturilor; model Clock / periodic."),
("ui_phase_jitter_pp_s","Jitter faza UI P2P","Model Date NRZ: dispersia fronturilor la Vref modulo UI, cu faza constanta eliminata. Nu este TIE neimpachetat."),
("ui_phase_jitter_rms_s","Jitter faza UI RMS","Dispersie de faza, cu fronturi crescatoare si descrescatoare. Cu clock extern: faza normalizata la clock."),
("ui_phase_edges","Fronturi pentru faza UI","Numarul de fronturi folosite; concentratia de faza trebuie sa fie suficienta."),
("eye_hist_jitter_pp_s","Jitter eye P2P (histograma)","Dispersia temporala la Vref pe centrele bin-urilor. Un UI: circular; doua UI: doua crossing-uri separate, cu mediile eliminate. Limitata de binning."),
("eye_hist_jitter_rms_s","Jitter eye RMS (histograma)","Dispersia ponderata la Vref. Pentru doua crossing-uri se elimina separat media fiecaruia; fronturile crescatoare/descrescatoare raman combinate."),
("random_jitter_rms_s","RJ separat","N/A: nu exista model de separare RJ/DJ implementat."),
("deterministic_jitter_pp_s","DJ separat","N/A: nu exista model de separare RJ/DJ implementat."),
("total_jitter_ber_s","TJ la BER tinta","N/A: necesita model statistic si o tinta BER; nu se deduce din P2P observat.")],
"Eye / niveluri binare si statistici":[
("configured_ui_s","UI configurat","Valoarea din Sincronizare; nu este rata masurata automat."),
("configured_bit_rate_hz","Rata NRZ configurata (bit/s)","1/UI; numai interpretare NRZ, nu rata de simbol/biti pentru orice modulatie."),
("eye_height_observed_v","Eye height observat","Gol vertical intre celule ocupate, la centru/Vref. Aproximatie limitata de bin-uri; nu este EyeHeight statistic 3-sigma din Ansys."),
("eye_width_observed_s","Eye width observat","Gol orizontal intre celule ocupate, la Vref. Limitat de bin-uri; nu este EyeWidth statistic 3-sigma din Ansys."),
("eye_width_percent","Eye width / UI","Latimea observata impartita la UI configurat, x 100."),
("eye_level_zero_v","Nivel logic 0 estimat","Media ponderata sub Vref in fereastra centrala 40-60% UI. Bin-urile partiale contribuie proportional cu suprapunerea. Fara UI: coloana centrala."),
("eye_level_one_v","Nivel logic 1 estimat","Media ponderata deasupra Vref in fereastra centrala 40-60% UI. Fara UI: coloana centrala."),
("eye_amplitude_v","Amplitudine eye","Media nivelului 1 minus media nivelului 0, in fereastra statistica."),
("eye_noise_zero_rms_v","Zgomot nivel 0 RMS","Dispersia ponderata a nivelului 0 in fereastra statistica; include ISI, nu doar zgomot aleator."),
("eye_noise_one_rms_v","Zgomot nivel 1 RMS","Dispersia ponderata a nivelului 1 in fereastra statistica; include ISI."),
("eye_q_factor","Factor Q estimat","(Media1-Media0)/(Sigma1+Sigma0), model binar. N/A daca dispersia este zero. Nu reprezinta BER masurat."),
("eye_height_3sigma_v","Eye height 3-sigma estimat","Amplitudine eye - 3*(Sigma1+Sigma0), in fereastra 40-60% UI. Formula publicata AEDT; estimare limitata de binning si de centrul/Vref configurate. Fara rafinarea interna Ansys. Poate fi negativ."),
("eye_width_3sigma_s","Eye width 3-sigma estimat","Diferenta mediilor crossing-urilor minus 3*(SigmaStanga+SigmaDreapta); pe un UI periodic: UI-6*Sigma. Limitat de binning si Vref, fara rafinarea AEDT."),
("eye_opening_factor","Eye opening factor estimat","(Amplitudine-Sigma0-Sigma1)/Amplitudine. Formula statistica publicata AEDT; diferita de deschiderea observata/amplitudine."),
("eye_rise_20_80_s","Eye rise time 20-80% estimat","Media timpilor crossing 20-80% din waveform cronologic. Indisponibil din Population fara ordinea fronturilor; nu este rise time 10-90%."),
("eye_fall_80_20_s","Eye fall time 80-20% estimat","Media timpilor crossing 80-20% din waveform cronologic. Indisponibil din Population fara ordinea fronturilor."),
("eye_statistics_method","Metoda statistica eye","Metoda efectiva de calcul; estimarile din Population nu reproduc rafinarea interna AEDT."),
("eye_timing_status","Precizie temporala eye","Jitterul si latimea statistica nu sunt raportate cand dispersia centrelor celulelor este sub jumatate din pasul X; o astfel de grila nu rezolva distributia reala."),
("eye_transition_status","Metoda rise/fall eye","Precizeaza disponibilitatea waveform-ului cronologic pentru analiza fronturilor."),
("eye_window_start_s","Inceput fereastra statistica","Centru configurat minus 10% UI, in coordonatele sursa."),
("eye_window_end_s","Sfarsit fereastra statistica","Centru configurat plus 10% UI, in coordonatele sursa."),
("eye_window_population","Populatie fereastra 40-60%","Populatia ponderata din fereastra statistica; bin-urile partiale sunt ponderate cu fractia de suprapunere."),
("eye_crossing_left_s","Crossing stanga estimat","Media distributiei temporale stanga la Vref, in coordonatele sursa."),
("eye_crossing_right_s","Crossing dreapta estimat","Media distributiei temporale dreapta la Vref, in coordonatele sursa."),
("eye_opening_percent","Deschidere verticala / amplitudine","Eye height observat / amplitudine eye x 100."),
("eye_bin_time_s","Rezolutie histograma X","Latimea maxima a unui bin temporal; limiteaza masuratorile fine."),
("eye_bin_voltage_v","Rezolutie histograma Y","Latimea maxima a unui bin de tensiune."),
("eye_center_population","Populatie la centru","Suma ponderilor din coloana aleasa pentru nivelurile logice."),
("eye_crossing_population","Populatie la Vref","Suma ponderilor din randul utilizat pentru jitterul de histograma."),
("eye_populated_cells","Celule eye ocupate","Numarul celulelor cu populatie nenula."),
("eye_total_population","Populatie eye totala","Suma ponderilor histogramei afisate.")],
"Captura si esantionare":[
("point_count","Puncte sursa","Numarul de inregistrari originale, independent de zoom."),
("population","Populatie sursa","Suma ponderilor pozitive; pentru eye-grid nu este numarul de celule."),
("duration_s","Durata capturii","Ultimul minus primul timp, numai pentru waveform cronologic."),
("sample_step_median_s","Pas temporal median","Mediana diferentelor de timp dintre esantioane."),
("sample_step_min_s","Pas temporal minim","Cel mai mic pas temporal din waveform."),
("sample_step_max_s","Pas temporal maxim","Cel mai mare pas temporal din waveform."),
("sample_rate_median_hz","Rata esantionare echivalenta","Inversul pasului median; nu implica esantionare uniforma."),
("offset_s","Decalaj aplicat","Decalajul canalului fata de timpii sursei.")],
"S-parameters (sursa integrala)":[
    ("minimum_db","Minimum dB","Cea mai mică magnitudine a parametrului S importat, calculată din toate punctele originale."),
    ("minimum_frequency_hz","Frecvența minimum","Frecvența la care apare minimumul dB."),
    ("maximum_db","Maximum dB","Cea mai mare magnitudine dB a parametrului S importat."),
    ("maximum_frequency_hz","Frecvența maximum","Frecvența la care apare maximumul dB."),
    ("threshold_bandwidth_hz","Bandă la prag","Intervalul continuu dintre primul și ultimul punct peste pragul relativ ales."),
    ("insertion_loss_best_db","Insertion loss minim","Pierdere de inserție la cea mai bună transmisie observată."),
    ("insertion_loss_worst_db","Insertion loss maxim","Pierdere de inserție la cea mai slabă transmisie observată."),
    ("return_loss_worst_db","Return loss minim","Return loss în cel mai defavorabil punct al parametrului reflectat."),
    ("group_delay_median_s","Group delay median","Întârzierea de grup mediană, derivată din faza desfășurată a tuturor punctelor."),
    ("group_delay_min_s","Group delay minim","Limita inferioară observată a întârzierii de grup."),
    ("group_delay_max_s","Group delay maxim","Limita superioară observată a întârzierii de grup."),
    ("limit_pass","Limit line","PASS/FAIL calculat pe toate punctele originale."),
    ("limit_failed_points","Puncte în afara limitelor","Numărul punctelor care depășesc limita inferioară sau superioară."),
    ("limit_worst_margin_db","Marja minimă limit line","Cea mai mică marjă față de limita activă, în dB."),
    ("validation_warning_count","Avertismente import","Numărul de probleme de calitate detectate la import; nu modifică datele sursă.")],
"Masca si marje":[
("mask_status","Stare masca","Rezultatul observat pentru masca si datele selectate."),
("eye_height_margin_v","Marja verticala","Eye height observat minus inaltimea mastii."),
("eye_width_margin_s","Marja orizontala","Eye width observat minus latimea mastii."),
("mask_population_hits","Populatie in masca","Suma ponderilor punctelor din interiorul sau de pe conturul mastii."),
("mask_segment_hits","Segmente intersectate","Intersectii dintre segmentele waveform si masca; nu reprezinta BER.")]
}


# One definition/name/order for screen tables, the field chooser and exports.
_original_rows={key:(label,note) for rows in GROUPS.values() for key,label,note in rows}
_eye_definitions={
    "eye_q_factor":"EyeSignalToNoise (Factor Q estimat) = (LevelOne-LevelZero)/(SigmaOne+SigmaZero). Nu este BER masurat.",
    "eye_height_3sigma_v":"EyeHeight = (LevelOne-3*SigmaOne)-(LevelZero+3*SigmaZero), in fereastra 40-60% UI. Diferit de MinEyeHeight. Metoda si sursa efectiva sunt raportate separat.",
    "eye_height_observed_v":"MinEyeHeight: deschiderea verticala minima la EyeMeasurementPoint; pe waveform se interpoleaza fiecare UI cu metoda selectata (liniara/PCHIP). Fara waveform: aproximatie intre marginile celulelor Population, limitata de rezolutie. Nu este EyeHeight statistic.",
    "eye_width_observed_s":"MinEyeWidth: deschiderea orizontala minima la crossing amplitude. Pe waveform: UI minus dispersia extrema a crossing-urilor; fara waveform: gol intre celule ocupate, limitat de binning.",
    "eye_hist_jitter_pp_s":"EyeJitterP2P: dispersia extrema a timpilor de crossing. Waveform: prag exact, interpolare liniara/PCHIP; Population: estimare pe bin-uri. Banda interna AEDT nu este publicata; metoda nu este declarata identica.",
    "eye_hist_jitter_rms_s":"EyeJitterRMS: deviatia standard a timpilor de crossing; pe waveform se folosesc toate fronturile originale modulo UI, fara binning.",
    "eye_level_zero_v":"Media nivelului zero din zona centrala 40-60% UI, sub crossing amplitude. Waveform: esantioane originale din toate UI-urile; Population: ponderile celulelor si suprapunerea ferestrei.",
    "eye_level_one_v":"Media nivelului unu din zona centrala 40-60% UI, deasupra crossing amplitude. Sursa efectiva este precizata in Metoda statistica eye.",
    "eye_width_3sigma_s":"EyeWidth = UI-6*EyeJitterRMS pentru NRZ periodic; pe histograma cu doua crossing-uri: diferenta mediilor minus 3*(SigmaStanga+SigmaDreapta). Diferit de MinEyeWidth.",
}
GROUPS={"Eye / Ansys":[(key,name,_eye_definitions.get(key,_original_rows[key][1])) for key,name in EYE_FIELDS],
        **{group:[(key,label,note) for key,label,note in rows if key not in EYE_KEYS] for group,rows in GROUPS.items()}}
GROUPS["Eye / niveluri binare si statistici"] += [
    ("eye_interpolation","Interpolare efectiva eye","Metoda efectiva pentru crossing-uri si measurement point: linear sau pchip. Nu este netezirea vizuala si nu modifica punctele originale."),
    ("eye_crossing_amplitude_v","EyeCrossingAmplitude","Tensiunea efectiva pentru masuratorile orizontale; auto sau manuala, conform metodei afisate."),
    ("eye_reference_status","Referinte masurare eye","Algoritmul de alegere a centrului si crossing amplitude; metoda proprie NRZ, nu rafinarea privata AEDT."),
    ("eye_measurement_source","Sursa masuratorilor eye","Waveform-ul original este acceptat numai dupa reconstructia identica a tuturor celulelor Population. Fara sursa verificata se pastreaza estimarile grilei."),
    ("eye_source_samples","Esantioane waveform pentru eye","Numarul esantioanelor cronologice originale folosite pentru masuratori, fara decimare."),
    ("eye_crossing_edges","Fronturi pentru eye","Numarul crossing-urilor interpolate la tensiunea efectiva.")]

def format_value(key,value,time_unit="ns",voltage_unit="V"):
    eye_text=format_eye_value(key,value,time_unit,voltage_unit)
    if eye_text is not None:return eye_text
    if unavailable(value):return "N/A"
    if isinstance(value,bool):return "Da" if value else "Nu"
    if isinstance(value,(int,float)):
        if key=="configured_bit_rate_hz":return EngFormatter(unit="bit/s",places=3)(value)
        if key.endswith("_s"):return EngFormatter(unit="s",places=3)(value)
        if key.endswith("_v"):return EngFormatter(unit="V",places=3)(value)
        if key.endswith("_hz"):return EngFormatter(unit="Hz",places=3)(value)
        if key.endswith("_percent"):return f"{value:.4g} %"
        return f"{value:.7g}"
    return str(value)


class CharacteristicsPanel(Q.QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.table_preferences=TablePreferences()
        layout=Q.QVBoxLayout(self);layout.setSpacing(5)
        self.heading=Q.QLabel("Selecteaza un semnal.");self.heading.setWordWrap(True);layout.addWidget(self.heading)
        row=Q.QHBoxLayout();layout.addLayout(row)
        row.addWidget(Q.QLabel("Model timing:"))
        self.model=LocalizedComboBox();self.model.addItems(MODELS);row.addWidget(self.model,1)
        copy=Q.QPushButton("Copiaza valorile");copy.clicked.connect(self.copy_values);row.addWidget(copy)
        self.export_button=Q.QPushButton("Exporta CSV");self.export_button.setToolTip("Exporta caracteristicile vizibile pentru graficul activ");self.export_button.clicked.connect(self.export_csv);self.export_button.setEnabled(False);row.addWidget(self.export_button)
        self.configure=Q.QPushButton('Setari tabel');row.addWidget(self.configure)
        self.search=Q.QLineEdit();self.search.setPlaceholderText("Cauta: jitter, RMS, eye height, amplitudine...")
        self.search.textChanged.connect(self.filter_rows);layout.addWidget(self.search)
        self.tree=Q.QTreeWidget();self.tree.setHeaderLabels(["Caracteristica","Valoare","Definitie / interpretare"])
        self.tree.setWordWrap(True);self.tree.setAlternatingRowColors(True)
        self.tree.setMinimumHeight(145)
        self.tree.setColumnWidth(0,235);self.tree.setColumnWidth(1,145)
        self.tree.header().setStretchLastSection(True);layout.addWidget(self.tree,1)
        self.note=Q.QLabel("N/A = masuratoare indisponibila sau model nepotrivit. Valorile folosesc datele integrale.")
        self.note.setWordWrap(True);layout.addWidget(self.note)
        self._last_data=None

    def update_values(self,data,metrics,eye_mode,time_unit="ns",voltage_unit="V"):
        self._last_data=data
        self.export_button.setEnabled(data is not None)
        scroll=self.tree.verticalScrollBar().value()
        collapsed={self.tree.topLevelItem(i).text(0) for i in range(self.tree.topLevelItemCount())
                   if not self.tree.topLevelItem(i).isExpanded()}
        self.heading.setText(f"CH{data.channel} — {data.name} | {tr(data.role)} | "+
                             tr("Eye diagram" if eye_mode else "Semnal in timp"))
        self.tree.clear()
        for group,rows in GROUPS.items():
            if group.startswith("Eye /") and not eye_mode:continue
            if group.startswith("S-parameters") and data.kind!="sparameter":continue
            if group.startswith("Masca") and "mask_status" not in metrics:continue
            parent=Q.QTreeWidgetItem(self.tree,[group]);parent.setFirstColumnSpanned(True)
            font=parent.font(0);font.setBold(True);parent.setFont(0,font)
            parent.setExpanded(group not in collapsed)
            for key,label,definition in rows:
                value=metrics.get(key)
                if not self.table_preferences.accepts(key,value):continue
                reason=definition
                if value is None:
                    if data.kind=="eye" and group in ("Timing si impulsuri (waveform)","Captura si esantionare") and key not in ("point_count","population","offset_s"):
                        reason="N/A: eye-grid fara ordine temporala. "+definition
                    else:reason="N/A: model neales, date insuficiente sau masuratoare neimplementata. "+definition
                item=Q.QTreeWidgetItem(parent,[label,format_value(key,value,time_unit,voltage_unit),reason])
                item.setData(0,QtCore.Qt.UserRole,key)
                for col in range(3):item.setToolTip(col,reason)
        self.filter_rows();self.tree.verticalScrollBar().setValue(scroll)
        self.note.setText("Masuratori pe sursa integrala; zoomul nu schimba rezultatele. "+
            ("Eye-grid: fara ordine temporala. Jitter eye = estimare din bin-uri la Vref; UI trebuie configurat corect. " if data.kind=="eye" else "")+
            "Modelul binar nu descrie complet PAM4/PAM3. N/A = indisponibil; RJ/DJ/TJ la BER nu sunt extrapolate.")

    def export_csv(self):
        if self._last_data is None:return
        default=Path(self._last_data.name or 'caracteristici').stem+'_caracteristici.csv'
        path,_=Q.QFileDialog.getSaveFileName(self,'Exporta caracteristici',default,'CSV (*.csv)')
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as handle:
                writer=csv.writer(handle)
                writer.writerow(['Grafic','Caracteristica','Valoare','Definitie / interpretare'])
                for i in range(self.tree.topLevelItemCount()):
                    parent=self.tree.topLevelItem(i)
                    if parent.isHidden():continue
                    for j in range(parent.childCount()):
                        item=parent.child(j)
                        if item.isHidden():continue
                        writer.writerow([self.heading.text(),parent.text(0)+' · '+item.text(0),item.text(1),item.text(2)])
            self.note.setText(f'CSV exportat: {Path(path).name}')
        except OSError as exc:
            Q.QMessageBox.warning(self,'Export CSV',f'Nu s-a putut salva fișierul:\n{exc}')

    def filter_rows(self):
        query=self.search.text().strip().casefold()
        for i in range(self.tree.topLevelItemCount()):
            parent=self.tree.topLevelItem(i);visible=False
            for j in range(parent.childCount()):
                item=parent.child(j)
                match=not query or query in " ".join(item.text(c)+' '+tr(item.text(c)) for c in range(3)).casefold()
                item.setHidden(not match);visible|=match
            parent.setHidden(not visible)
            if query and visible:parent.setExpanded(True)

    def copy_values(self):
        lines=[self.heading.text(),tr("Model timing:")+" "+tr(self.model.currentText())]
        for i in range(self.tree.topLevelItemCount()):
            parent=self.tree.topLevelItem(i)
            if parent.isHidden():continue
            lines.append("\n"+tr(parent.text(0)))
            for j in range(parent.childCount()):
                item=parent.child(j)
                if not item.isHidden():lines.append(tr(item.text(0))+": "+item.text(1)+" — "+tr(item.text(2)))
        Q.QApplication.clipboard().setText("\n".join(lines))
