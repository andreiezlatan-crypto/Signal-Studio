# Signal Studio — Instalare / Installation

Versiune: **1.3.0**, 27 octombrie 2026. Program desktop Python/Qt, complet local.

## Cerinte

- Windows 10/11 pe 64 biti sau macOS cu Python pe aceeasi arhitectura ca sistemul.
- Python **3.12–3.14, 64 biti**; mediul verificat local foloseste **Python 3.13** pe macOS Apple Silicon.
- Internet la instalarea dependentelor; analiza si ajutorul functioneaza local.
- Ansys nu este necesar pentru pornirea Signal Studio. Importul efectiv AEDT necesita instalarea ta Ansys pe Windows.

Linux poate folosi instalarea manuala, dar lansatorul si interfata nu au fost verificate aici pe Linux. Windows are lansatoare dedicate; verificarea nativa Windows/AEDT trebuie facuta pe acel calculator.

## 1. Pregateste folderul

Descarca sau copiaza **intregul folder Signal Studio** intr-un loc unde ai drept de scriere. Daca primesti o arhiva ZIP, extrage-o complet inainte de instalare. Pastreaza impreuna fisierele .py, requirements.txt, assets/, docs/, scripts/, examples/ si aedt_lossless/.

Nu copia .venv intre calculatoare sau sisteme de operare. Mediul este recreat local. Instalatorul nu modifica fisierele tale CSV sau sesiunile.

## 2. Instaleaza Python

Descarca Python 3.13 de la [python.org/downloads](https://www.python.org/downloads/). Pe Windows alege 64-bit si activeaza **Add python.exe to PATH**; pastreaza si Python Launcher daca instalatorul il ofera. Pe macOS foloseste distributia potrivita procesorului tau. Inchide si redeschide terminalul dupa instalare.

Verificare optionala:

```powershell
# Windows
py -3.13 --version
```

```sh
# macOS
python3.13 --version
```

## 3. Instaleaza automat dependentele

**Windows:** dublu click pe **Install Signal Studio.bat**.

**macOS:** dublu click pe **Install Signal Studio.command**. Daca fisierul nu are permisiune de executare, deschide Terminal in folder si ruleaza:

```sh
chmod +x 'Install Signal Studio.command' 'Porneste analizorul.command'
sh './Install Signal Studio.command'
```

Instalatorul alege un Python compatibil, creeaza `.venv`, instaleaza versiunile din `requirements.txt`, verifica importurile native si ruleaza `pip check`. Nu necesita administrator si nu instaleaza pachetele global. Mesajul final trebuie sa fie **INSTALL OK**. Prima instalare poate dura cateva minute.

Dependente directe:

| Pachet | Rol |
| --- | --- |
| PySide6 | Interfata Qt, dialoguri, pictograme SVG |
| NumPy | Date numerice si histograme |
| SciPy | Procesare si netezire pentru afisare |
| Matplotlib | Grafice si export PNG/JPG/SVG/PDF |
| Pillow | Procesare/codificare imagini |

Versiunile sunt fixate in `requirements.txt`; pip instaleaza automat dependentele lor tranzitive. `requirements-lock.txt` consemneaza mediul complet verificat local. Instalatorul foloseste pachete binare; nu este necesar un compilator C/C++.

## 4. Porneste programul

- **Windows:** dublu click pe **Start Signal Studio.bat**.
- **macOS:** dublu click pe **Porneste analizorul.command**.

Lansatorul porneste instalatorul daca mediul lipseste. Pentru acces rapid pe Windows: click dreapta pe Start Signal Studio.bat → Show more options / Send to → Desktop (create shortcut). Pe macOS poti crea un alias al Porneste analizorul.command si il poti pune pe Desktop. Shortcutul trebuie sa duca la lansatorul din folderul complet.

## 5. Verifica prima pornire

1. Apasa **Exemple**: trebuie sa apara canale si grafice.
2. Alege un canal si verifica afisarea Timp/Eye.
3. Deschide **Setari aplicatie** (rotita dintata) → **Limba interfetei** → Romana / English. Se aplica imediat si se retine la urmatoarea pornire.
   Tot aici poti alege tema albastra/alba/neagra, fontul, pictogramele si grila.
4. Apasa **F1** pentru ghidul local cu cautare. In engleza este disponibil ghidul de utilizare in engleza.
5. Exporta un PNG mic pentru a verifica scrierea fisierelor.

## Instalare manuala

Din folderul programului:

```powershell
# Windows
py -3.13 scripts\setup_env.py
.venv\Scripts\python.exe signal_studio.py
```

```sh
# macOS / Linux
python3.13 scripts/setup_env.py
.venv/bin/python signal_studio.py
```

Nu este necesara activarea mediului. Alternativ, creeaza `.venv` cu `python -m venv .venv`, apoi foloseste Python din acel mediu pentru `-m pip install -r requirements.txt`.

## Diagnostic si remediere

```powershell
# Windows
.venv\Scripts\python.exe scripts\setup_env.py --check
```

```sh
# macOS / Linux
.venv/bin/python scripts/setup_env.py --check
```

- **Python lipseste / versiune incompatibila:** instaleaza Python 3.13 64-bit si reruleaza instalatorul.
- **.venv copiat de pe alt sistem sau incomplet:** inchide programul, redenumeste `.venv` in `.venv-old`, apoi reruleaza instalatorul. Nu este sters automat niciun folder.
- **Download esuat / proxy:** verifica reteaua si configuratia pip a calculatorului. Reruleaza instalatorul; nu dezactiva verificarile TLS.
- **No matching distribution:** verifica versiunea/arhitectura Python si mesajul pip. Pachetele sunt cerute ca distributii binare.
- **Qt nu porneste:** ruleaza diagnosticarea si reinstaleaza intr-un mediu nou. Nu amesteca pachete Qt instalate global cu mediul proiectului.
- **macOS refuza deschiderea unui fisier descarcat:** verifica provenienta si foloseste procedura Open oferita de sistem; instalarea din Terminal este disponibila mai sus.
- **Fisier CSV sau sesiune nu este gasit:** confirma calea sursei; o sesiune referentiaza fisierele originale si nu este o arhiva a capturilor.

## Actualizare si dezinstalare

Inchide Signal Studio, pastreaza o copie a sesiunilor/capturilor, actualizeaza fisierele programului si reruleaza instalatorul pentru noul `requirements.txt`. Citeste `CHANGELOG.md` inaintea unei actualizari majore. Nu suprascrie fisierele tale de masurare cu exemple.

Pentru dezinstalare sterge folderul aplicatiei dupa ce salvezi datele dorite. Preferinta limbii este separata, in QSettings (`SignalStudio/SignalStudio`); pe Windows in registrul utilizatorului, pe macOS in preferintele utilizatorului.

## English quick installation

1. Extract/copy the complete Signal Studio folder to a writable local directory. Do not transfer `.venv` between computers or operating systems.
2. Install **Python 3.13 64-bit** from python.org. On Windows enable **Add python.exe to PATH**.
3. Run **Install Signal Studio.bat** on Windows or **Install Signal Studio.command** on macOS. Wait for **INSTALL OK**. Dependencies are isolated in `.venv`; administrator privileges are unnecessary.
4. Run **Start Signal Studio.bat** or **Porneste analizorul.command**. A Windows shortcut/macOS alias can point to this launcher.
5. Open the gear icon → **Limba interfetei** → **English**. The preference persists between launches. Click Examples for a first check and F1 for offline help.
6. For diagnostics, run the environment's Python with `scripts/setup_env.py --check`. If an environment came from another OS, rename it to `.venv-old` and reinstall.

The full English workflow guide is [docs/USER_GUIDE.en.md](docs/USER_GUIDE.en.md). Version history is in [CHANGELOG.md](CHANGELOG.md). Local verification was performed on macOS; the Windows launchers and AEDT import still require native validation on the target Windows installation.
