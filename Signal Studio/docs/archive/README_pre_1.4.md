# Signal Studio

**1.3.3** · Analiza waveform/eye, comparatie canale si pregatire CSV pentru Ansys.

[Instalare pas cu pas / Installation](INSTALL.md) · [Istoric versiuni](CHANGELOG.md) ·
[English user guide](docs/USER_GUIDE.en.md) · [Development](CONTRIBUTING.md)

Prima instalare: Python **3.13, 64-bit**, apoi dublu click pe
**Install Signal Studio.bat** (Windows) sau **Install Signal Studio.command** (macOS).
Instalatorul creeaza mediul local si instaleaza/verifica toate dependentele.
Pornire: **Start Signal Studio.bat** (Windows) / **Porneste analizorul.command** (macOS).

Rotita dintata **Setari aplicatie** schimba limba Romana / English imediat si
o pastreaza intre porniri. Include versiunea si accesul la instalare/istoric.
Pictogramele pentru axe, aranjament, tabele si preferinte sunt distincte.

**Fonturi si continut tabel** (pictograma tabel din antetul graficului sau
**Aspect**) permite ascunderea N/A si alegerea exacta a randurilor afisate.
N/A este ascuns implicit; zero ramane o valoare valida. Fonturile X, Y,
legenda si markeri sunt independente (pt); textul tabelelor are marime
proprie (px, 0 = fontul UI automat). Setarile se salveaza per grafic in
sesiune. In Export exista controale X/Y separate in pixeli finali;
filtrul de export ramane configurabil separat de tabelele de pe ecran.

Tot in **Setari aplicatie** alegi tema **Albastru original / Alb / Negru**,
fundalul graficului, familia si marimea fontului UI, pictogramele si grila.
Preset-urile **Compact / Confort / Prezentare** ajuta pe ecrane diferite.
Setarile graficului au un singur scroll, sectiuni pliabile si cautare fixa;
**Ctrl+K** activeaza cautarea. Click dreapta pe grafic ofera comenzile uzuale.
In **Scari comune / Min, Max, Pas**, preset-urile X/Y includ 0.1, 0.25,
0.5, 1 si alte intervale, in ns/V. Pasul modifica gradatiile, nu datele.

In **Export**, alege caracteristicile individuale, informatiile/canalele
din legenda si fonturi separate in pixeli. **Text mare / Publicatie 4K**
pregatesc dimensiuni lizibile; **Previzualizare** arata rezultatul inclusiv
la 100%, fara un fisier de destinatie. Vezi [utilizare practica si idei](docs/USABILITY.md).

Documentatia de instalare explica si crearea unui shortcut/alias pe Desktop.
`scripts/setup_env.py --check`, rulat cu Python din `.venv`, verifica instalarea.
Dependentele directe sunt in `requirements.txt`; `requirements-lock.txt`
consemneaza toate versiunile din mediul verificat. Datele si sesiunile tale
se pastreaza separat de mediul virtual.

```text
Signal Studio/
  signal_studio.py          # punct de pornire
  studio_workspace.py       # grafice si taburi
  version.py                # versiune oficiala
  requirements*.txt         # dependente
  scripts/setup_env.py       # instalare si diagnostic
  assets/languages/en.json   # traduceri
  docs/                     # ghid in engleza
  aedt_lossless/             # motor export integral
  examples/                 # date demonstrative
  teste/<categorie>/        # verificari
  teste/rezultate/           # capturi si rapoarte de test
```

Aplicatia are patru taburi: **Grafice & analiza**, **Convertor Ansys**,
**Creare Population** si **Export Ansys integral**.
Convertorul integrat este nativ Qt si foloseste motorul local de conversie;
nu necesita pornirea programului separat din folderul vecin.

In **Creare Population**, alege `WRITE.csv`, confirma canalul/unitatile,
introdu **UI din Ansys (ps)** si apasa **Creeaza Population**.
Rezultatul implicit este `WRITE_eye_population.csv`, cu coloanele
`Time_s,Voltage_V,Population`. Populatia reprezinta numarul real de
esantioane din fiecare celula; suma ei este verificata fata de numarul
esantioanelor utilizate. Timpul si tensiunea sunt centrele celulelor.
Poti seta offsetul de faza, eliminarea inceputului, rezolutia X/Y si
includerea celulelor goale. **Deschide eye-ul generat** il adauga in analiza.
Generarea ruleaza in fundal, iar UI-ul nu este presupus automat.
Calculatorul accepta direct **2.5e-9 s** si aplica **2500 ps**. Fereastra
implicita **2 UI** afiseaza **5 ns**, cu auto-centrare dupa faza fronturilor.
Aranjamentul implicit **Automat — un ochi central** afiseaza **-1,25 ... +3,75 ns**
pentru UI=2500 ps: un ochi central si portiuni vecine la margini. UI-ul,
fereastra si centrarea sunt salvate in fisierul **.population.json** de langa
CSV si sunt preluate automat la reimport. Muta cele doua fisiere impreuna.
Toata captura ramasa este agregata; populatia nu este duplicata. La
deschiderea rezultatului se reseteaza incadrarea X/Y pentru a vedea
intreaga fereastra, chiar daca graficul precedent avea zoom manual.

Din bara compacta alegi **1 grafic**, **2 coloane**, **2 randuri**, **3 coloane**, **3 randuri** sau
**1 + 2**. Fiecare G1/G2/G3 are canal, mod Timp/Eye, setari, zoom, markere
si tabel propriu. Click intr-un panou il activeaza; **Setari** urmareste
graficul activ. Pictograma semnal din antet activeaza suprapunerea in acel
grafic; pictograma document deschide caracteristicile complete si editorul
markerelor. Pictogramele de export si maximizare se aplica acelui panou.

**X** din antet inchide un panou: din trei raman doua, apoi unul.
**Panouri → Arata / redeschide G1/G2/G3** il readuce cu configuratia lui.
Inchiderea panourilor se pastreaza in sesiune si nu sterge fisierele CSV.

Pentru exporturi cu **Time [us], AEYEPROBE(...) [V]**, importul sugereaza
**Ansys Eye (din waveform)**. Introdu **UI pentru eye (ps)** exact ca in
Ansys: aceste CSV-uri pot contine timp cronologic si tensiuni absolute,
nu o histograma deja pliata. Un UI nepotrivit poate produce benzi de nivel.
Cititorul numeric dedicat suporta si fisiere mari fara a materializa toate
randurile CSV ca liste de text. Alege **waveform** pentru vizualizarea in timp.

Trage separatoarele pentru redimensionare si manerul cu sageti din antet
peste alt grafic pentru schimbarea pozitiilor. **Setari** si **Tabele** pot
fi ascunse separat. **Doar grafice / F11** le ascunde simultan; **Esc** sau
F11 revine. **Salveaza** pastreaza toate cele trei configuratii, ordinea,
dimensiunile, zoomul si setarile convertorului. **Raport** include cele trei
rapoarte; **Export** salveaza graficul activ.

In **Convertor Ansys**, alege sursa sau **Foloseste sursa graficului activ**,
apoi presetul, canalul si limita punctelor. Numararea si conversia ruleaza
in fundal. **Deschide rezultatul in analiza** importa CSV-ul rezultat ca un
canal nou. Setarile manuale includ format, separator, coloane, unitati si
multiplicatori; sursa originala si populatia eye-grid-ului sunt pastrate.

Interfata foloseste panouri rotunjite, tema intunecata si pictograme
vectoriale compacte. Bara principala: **Importa**, **Exemple**, **Export**,
**Raport JSON**, **Salveaza** (sesiune), **Deschide** (sesiune).

**Ajutor · F1** deschide ghidul local cu cuprins si cautare fara diacritice.
Selecteaza un control si apasa **F1** pentru explicatia lui. Ajutor exista
si in dialogurile Import/Export. In ajutor, **Command+F / Ctrl+F** selecteaza
cautarea, iar **Salveaza ghid TXT** creeaza un document text complet.
O copie este inclusa: [GHID_INTERFATA_SIGNAL_STUDIO.txt](GHID_INTERFATA_SIGNAL_STUDIO.txt).

In tabul **Aspect**, sectiunea **Redare** ofera:
- **Persistenta luminoasa** (implicit): densitate cu netezire cosmetica;
- **Fluent**: interpolare a culorilor, cu histograma numerica intacta;
- **Celule exacte**: grila afisata fara netezire.

Poti regla netezirea, saturatia culorilor si grosimea trasei.
Masuratorile si verificarile de masca folosesc datele nefiltrate in toate
modurile. Setarile vizuale se pastreaza in sesiune si in raport.
Fiecare semnal are un identificator stabil CH1, CH2 etc. Selecteaza-l din
lista si foloseste **Canal selectat** pentru culoare, opacitate, tipul
Masurat/Simulat si linie continua/intrerupta. Bifeaza semnalele pentru
suprapunere; identificatorii si culorile apar si in legenda.

**Export imagine / vector** deschide setari pentru PNG/JPG/SVG/PDF,
fundal alb/negru/ca pe ecran/transparent, dimensiuni HD/Full HD/4K sau
personalizate, DPI, calitate JPEG si scara fonturilor. Poti include separat
legenda, markerele, zonele, masca si grila. SVG/PDF pastreaza axele,
textul si trasele vectoriale; densitatea eye ramane imagine.
Setarile canalelor si exportului se pastreaza in sesiune.

**Comparatie cu Ansys:** Eye height/width observat descriu goluri intre
celule ocupate, la rezolutia histogramei. EyeHeight/EyeWidth statistice din
Ansys au alta definitie decat MinEyeHeight/MinEyeWidth. Tabelul arata si
**Eye height 3-sigma estimat**, calculat punctual; acesta nu reproduce
garantat fereastra statistica Ansys. Din 1.2.1, grilele uniforme isi
pastreaza limitele native in masuratori, fara restrangerea axelor la
centrele bin-urilor. Pastreaza waveform-ul pentru verificari timing fine.

Pentru o grila care afiseaza multi ochi, **Vizualizare → Decupeaza un ochi /
interval X** detecteaza o fereastra sau accepta limite manuale in ns.
Salveaza separat coloanele reale, cu tensiunile/Population intacte in
interval. Centrarea la zero este numai o translatie temporala. Pastreaza
CSV-ul cu **.eye-window.json**; la reimport se preia fereastra fara a
ghici UI-ul fizic. Verifica UI-ul si unitatile inainte de compararea cu
simularea. Decupajul nu elimina jitter si nu scurteaza captura cronologica.

Presetul **Raport curat: grafic + legenda externa + tabele** pune legenda
canalelor si caracteristicile canalului selectat in dreapta, iar numele si
coordonatele X/Y ale markerilor dedesubt. Panourile au bife independente;
caracteristicile pot fi esentiale sau detaliate. Markerii respecta unitatile
si referintele axelor exportate; masuratorile din tabel sunt pe datele
originale. Recomandat Full HD/4K; dimensiunile includ toate panourile.

In **Vizualizare**, **Reset zoom / Incadreaza tot** (sau Home/Reset zoom
deasupra graficului) revine la intregul semnal. Poti seta centrul si
timpul/diviziune pe X, respectiv centrul si tensiunea/diviziune pe Y.
Rotita peste controale deruleaza meniul fara sa schimbe valorile.
Pentru mai multe diagrame eye, bifeaza suprapunerea si alege intre
**Contururi CH**, **Densitati colorate CH** si **Densitati originale**.

Sub grafic, **Legenda / caracteristici** grupeaza amplitudinea, RMS,
timingul, jitterul, caracteristicile eye si marjele mastii. Fiecare valoare
are unitati si definitie; cautarea filtreaza caracteristicile, iar
**Copiaza valorile** copiaza randurile filtrate cu explicatii.
Pentru TIE ajustat alege **Clock / periodic**; pentru dispersia fronturilor
fata de UI alege **Date NRZ (UI configurat)** si seteaza UI/Vref corect in
Sincronizare. Un eye-grid permite estimari de histograma, fara reconstructia
ordinii temporale. Valorile indisponibile sunt N/A; nu se extrapoleaza BER
si nu se separa RJ/DJ. Modelul se salveaza in sesiune; masuratorile sunt in JSON.

Acest folder contine codul, cititorul CSV, bibliotecile in `.venv`,
exemplele, mastile si verificarile aplicatiei. Nu necesita folderul convertorului.

Ghid: [GHID_SIGNAL_STUDIO.txt](GHID_SIGNAL_STUDIO.txt).

**Export Ansys integral** pregateste direct canalul eye incarcat, fara
agregare sau eliminarea celulelor zero. Apasa **Ansys** in bara principala,
alege un folder nou si genereaza pachetul in fundal. Apoi, in AEDT 2026 pe
Windows: **Tools > Run Script > IMPORTA_INTEGRAL_LINK.py** din pachet.
Backend-ul este inclus in `aedt_lossless/`; nu depinde de utilitarul vecin.
Importul nativ si postprocesarea finala necesita verificare pe Windows.

Afisarea **Trase fine** foloseste segmente liniare intre esantioanele
cronologice, pe o imagine separata de 2048 x 768 pixeli. La creare Population
se salveaza CSV + `.population.json` + `.population.display.npz`; pastreaza-le
impreuna pentru reimport. Masuratorile si mastile folosesc populatiile originale.

Pentru masurari eye agregate, **Densitate continua / netezire vizuala**
afiseaza distributia completa fara trase artificiale din maxime. Jitter-ul
ramane vizibil in culoarea CH sau cu **Paleta densitate / persistenta**.
Presetul **Comparatie: culori CH + centre la 0** translateaza numai afisarea
pe X si Y; amplitudinile reale sunt pastrate. Cele doua referinte zero pot
fi debifate separat. Ghidul si ajutorul F1 explica coordonatele relative.

Pornire din terminal, in acest folder:

```sh
.venv/bin/python signal_studio.py
```

Teste:

```sh
.venv/bin/python -m unittest discover -s teste -p 'test_*.py'
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_gui
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_help_gui
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_workspace
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_two_plots
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_axis_scales
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_view_persistence
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_lossless_tab
# Optional: sursa LeCroy reala de pe Desktop; exportul mare este temporar si curatat.
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_lossless_tab_real
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_eye_comparison
# Optional: compara fisierele LeCroy/Ansys originale de pe Desktop, fara a le modifica.
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_eye_comparison --real
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_population_tab
# Cu un CSV Population generat pentru care exista si imaginea de trase:
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_trace_display /cale/NUME_eye_population.csv
```

Testele sunt separate in [teste/](teste/), pe categorii: analiza semnalului,
afisare, export, ajutor, conversie Ansys si interfata. Capturile, rapoartele si sesiunile de
verificare sunt generate in `teste/rezultate/<categorie>/`; previzualizarea
traseelor fine este in `teste/rezultate/afisare_trase/`.
Datele demonstrative din `examples/` sunt folosite
de butonul Exemple al aplicatiei.

Daca muti folderul in alta locatie, interpretorul folosit de lansator
ramane in `.venv/bin/python`. Pentru mutarea pe alt calculator sau daca
mediul nu mai functioneaza, recreeaza-l folosind `requirements.txt`.

Rezultatele analizei sunt observationale, pentru datele si masca selectate;
nu reprezinta certificare PCI-SIG/JEDEC/IEEE.


### Corectie masuratori eye — 1.3.1

Nivelurile si inaltimea 3-sigma folosesc fereastra 40–60% UI; factorul de deschidere statistic este separat de deschiderea observata. Jitterul sub rezolutia grilei este marcat indisponibil, cu motiv. Metodele sunt estimari documentate, fara echivalenta verificata cu rafinarea interna AEDT. Vezi [comparatia WRITE cu 13 parametri](teste/rezultate/masuratori_ansys/write/RAPORT_WRITE.txt) si ajutorul «Diferente fata de Ansys». Reproducere: `.venv/bin/python -m teste.masuratori_ansys.analiza_write` (necesita fisierele originale locale indicate de script).


### Comparatie directa cu Ansys — 1.3.2

In modul Eye, primele valori folosesc exact cele 13 nume si ordinea Ansys. Presetul din Fonturi si continut tabel poate afisa numai aceste 13 randuri. La import se verifica originalul cronologic fata de fiecare celula Population; daca este disponibil si compatibil, masuratorile se fac pe original, fara cuantizarea grilei. Referintele automate pot fi dezactivate pentru Vref/centru manuale.

[Comparatia completa WRITE/READ](teste/rezultate/masuratori_ansys/final/RAPORT_FINAL_WRITE_READ.txt) include si diferentele ramase, in special EyeJitterP2P. Pentru audit exista [exportul Legend nativ](scripts/export_aedt_eye_reference.py), de rulat in AEDT Windows cu Tools > Run Script, dupa Add All Eye Measurements. Nu declara echivalenta verificata intre estimatorul Signal Studio si algoritmul intern AEDT.


### Precizie de interpolare — 1.3.3

In Sincronizare, Interpolare masuratori eye permite PCHIP (fara overshoot) sau Liniara (compatibilitate). PCHIP este implicita pentru grafice noi si se aplica numai masuratorilor pe originalul verificat. Sesiunile vechi raman liniare; metoda si referintele manuale sunt salvate separat. Punctele, grila si statisticile nivelurilor nu sunt netezite. [Raportul comparativ WRITE/READ](teste/rezultate/masuratori_ansys/optimisation/RAPORT_OPTIMIZARE.txt) include toate imbunatatirile si diferentele ramase fata de Ansys.
