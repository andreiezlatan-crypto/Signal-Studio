# Instalare si pornire / Installation

Pentru installer Windows/macOS, vezi [Instalare desktop](DESKTOP_INSTALL.md). Pentru clonare, mediu de dezvoltare și VS Code, vezi [Developer setup](DEVELOPMENT.md). [Construirea și publicarea installerelor](RELEASING.md) sunt documentate separat. Instrucțiunile de mai jos rămân pentru rularea proiectului din surse.

## Pornire obisnuita

1. Copiaza sau extrage **intregul proiect** intr-un folder in care ai drept de scriere, de exemplu Desktop sau Documents.
2. Pe macOS deschide **Start Signal Studio.command**; pe Windows deschide **Start Signal Studio.bat**.
3. La prima pornire asteapta pregatirea mediului. Sunt instalate automat dependentele fixate in `requirements-lock.txt`, apoi se deschide aplicatia.

Nu este necesara instalarea separata a pachetelor Python. Daca lipseste un Python compatibil, launcherul foloseste uv pentru a descarca un Python 3.13 privat in `runtime/python/`. Python 3.12, 3.13 sau 3.14, pe 64 de biti, poate fi reutilizat daca exista deja. Nu se schimba Python-ul sistemului si nu sunt instalate pachete globale.

Internetul este necesar pentru descarcarile initiale. Pornirea ulterioara foloseste `.venv`, verifica versiunile instalate si nu acceseaza indexul pip cand mediul este complet. Dependentelor lipsa sau cu versiuni diferite li se aplica din nou configuratia fixata. O verificare completa de import si `pip check` se face dupa pregatirea mediului.

Distributiile Python private sunt gestionate de uv. Documentatie: [instalarea Python](https://docs.astral.sh/uv/guides/install-python/) si [instalare uv fara modificarea profilului shell](https://docs.astral.sh/uv/reference/installer/).

## Fisierele care trebuie pastrate impreuna

Cele doua fisiere Start, `requirements.txt`, `requirements-lock.txt`, `signalstudio/`, `assets/`, `docs/`, `examples/` si `scripts/` formeaza aplicatia. `teste/` contine verificarile si poate fi pastrat pentru diagnosticare; datele personale nu sunt incluse automat.

`runtime/` si `.venv/` sunt generate local. Nu le copia intre macOS si Windows sau intre arhitecturi diferite. Daca un mediu vechi este gasit dar nu poate fi folosit, pornirea il muta in `runtime/backups/venv-...` si creeaza altul. Fisierele CSV si sesiunile nu sunt modificate. Backup-urile vechi pot fi eliminate manual dupa inchiderea aplicatiei si confirmarea ca noul mediu functioneaza.

Pentru masuratori eye pe original, pastreaza si waveform-ul indicat de metadatele Population. Aplicatia cauta originalul la calea cunoscuta, langa Population sau in folderul parinte si il foloseste numai dupa verificarea tuturor celulelor.

## Verificare si reparare

Comenzile se ruleaza din folderul proiectului.

macOS:

```sh
./"Start Signal Studio.command" --check
./"Start Signal Studio.command" --setup-only
./"Start Signal Studio.command" --repair
```

Windows, Command Prompt:

```bat
"Start Signal Studio.bat" --check
"Start Signal Studio.bat" --setup-only
"Start Signal Studio.bat" --repair
```

In PowerShell, prefixeaza numele fisierului BAT cu `&`, de exemplu `& '.\Start Signal Studio.bat' --check`.

- `--check`: verifica versiunile, importurile bibliotecilor si dependentele dintre ele; nu deschide interfata.
- `--setup-only`: pregateste sau reutilizeaza mediul; nu deschide interfata.
- `--repair`: reinstaleaza dependentele fixate, apoi porneste aplicatia. Poate fi combinat cu `--setup-only`.
- `--smoke-test`: deschide pentru scurt timp interfata reala si o inchide, pentru diagnosticare.

Logul este `runtime/logs/startup.log`. La un esec, citeste cauza din consola si din log. Pentru probleme de descarcare verifica accesul la internet si reruleaza acelasi Start. Pentru un mediu incomplet foloseste `--repair`. Pastreaza proiectul intr-un folder cu drept de scriere.

## Pornire din Python dupa instalare

```sh
# macOS
.venv/bin/python -m signalstudio
```

```bat
REM Windows
.venv\Scripts\python.exe -m signalstudio
```

Vechile scurtaturi sunt in `scripts/legacy/` si apeleaza noul Start. Nu este necesar sa rulezi separat vechiul installer.

`SIGNAL_STUDIO_MANAGED_PYTHON=1` poate forta utilizarea runtime-ului privat pentru o instalare reproductibila. Launcherul limiteaza implicit thread-urile BLAS la 2 daca utilizatorul nu le-a configurat deja; acest lucru reduce suprasubscrierea procesorului in aplicatia interactiva.

## Verificari efectuate

Pe macOS: prima pornire intr-un folder temporar cu spatii, descarcare Python privat, instalare completa, importuri, `pip check`, deschiderea/inchiderea GUI si pornire ulterioara cu accesul pip la index dezactivat. Artefacte: `teste/rezultate/pornire/`.

Scripturile Windows folosesc aceeasi logica Python de pregatire, plus bootstrap PowerShell. Executia nativa Windows nu a fost efectuata in mediul macOS; nu este prezentata ca verificata. Exportul/importul nativ AEDT necesita separat Windows cu Ansys instalat.

## English quick start

Open **Start Signal Studio.command** on macOS or **Start Signal Studio.bat** on Windows. The first run prepares an isolated environment and installs the locked dependencies. If a compatible 64-bit Python 3.12–3.14 is absent, it downloads a private Python 3.13. Internet is needed initially; later complete-environment startups do not reinstall packages or contact the package index.

Keep the entire application folder together. Exclude `.venv/` and `runtime/` when moving between systems; they are machine-specific and recreated locally. Use `--check`, `--setup-only` or `--repair` for maintenance. Logs are in `runtime/logs/startup.log`. See [the English guide](USER_GUIDE.en.md) for analysis controls and [the README](../README.md) for the folder layout.
