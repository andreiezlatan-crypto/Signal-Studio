# Signal Studio

**1.22.6** · Analiza waveform/eye, comparatie masurat–simulat si pregatire date Ansys.

Distribuție desktop: Windows Setup.exe și macOS DMG, construite de [workflow-ul de release](../.github/workflows/release.yml). Descărcări: [GitHub Releases](https://github.com/andreiezlatan-crypto/Signal-Studio/releases). Disponibilitatea installerelor este determinată de release-urile publicate, nu de existența codului din repository.

Actualizări și istoric: **Instrumente → Actualizări aplicație** / **Istoric versiuni**, disponibile și în Setări aplicație. Verificarea la pornire este activă implicit; poți alege notificare, descărcare automată sau instalare la următoarea pornire. [Construire și publicare](docs/RELEASING.md).

Repository-ul rămâne privat. Utilizatorii invitați pot folosi **Conectează-te cu GitHub** din fereastra de actualizări: confirmă codul în browser, fără crearea manuală a unui token. Autentificarea și reînnoirea ei pot fi păstrate în Keychain / Windows Credential Manager. Proprietarul trebuie să înregistreze o dată GitHub App și să configureze Client ID-ul public înainte de distribuție: [Configurare conectare GitHub](docs/GITHUB_SIGNIN.md).

Deschide fisierul potrivit prin dublu click:

| Sistem | Pornire |
| --- | --- |
| macOS | **Start Signal Studio.command** |
| Windows | **Start Signal Studio.bat** |

La prima pornire se pregatesc automat Python si dependentele necesare intr-un mediu local. Daca exista deja Python 3.12–3.14 pe 64 de biti, acesta poate fi reutilizat. Altfel se descarca un Python 3.13 privat. Este necesar internet la instalare. Pornirile ulterioare verifica mediul existent si nu reinstaleaza pachetele corecte.

[Installer Windows/macOS](docs/DESKTOP_INSTALL.md) · [Instalare din surse si depanare](docs/INSTALL.md) · [English guide](docs/USER_GUIDE.en.md) · [Istoric](docs/CHANGELOG.md) · [Developer setup](docs/DEVELOPMENT.md) · [Conventii de dezvoltare](docs/CONTRIBUTING.md)

## Organizare

```text
Signal Studio/
  Start Signal Studio.command   macOS
  Start Signal Studio.bat       Windows
  README.md
  requirements.txt              dependente directe
  requirements-lock.txt         versiuni complete pentru instalare
  signalstudio/                 codul aplicatiei si analiza numerica
    aedt_lossless/              pregatirea importului integral AEDT
  assets/                       traduceri si resurse vizuale
  docs/                         instalare, ghiduri, istoric, dezvoltare
    archive/                    documentatie istorica
  examples/                     semnale demonstrative si masti
  scripts/                      pornire, diagnosticare si utilitare
    legacy/                     vechile scurtaturi de instalare/pornire
  teste/                        teste grupate pe functionalitati
    rezultate/                  rapoarte si capturi de verificare
  runtime/                      generat automat: loguri, runtime, backup-uri
  .venv/                        generat automat: dependentele locale
```

## Ce include

- Unul, doua sau trei grafice independente, suprapunere canale, scari comune, markeri si ROI.
- Waveform si eye diagram, cele 13 caracteristici in ordinea Ansys, interpolare liniara/PCHIP si legarea originalului verificat la Population.
- Convertor Ansys, creare Population si export integral pentru AEDT Windows.
- Export PNG/JPG/SVG/PDF, legenda si tabele externe, fonturi si continut selectabile.
- Instrumente → Masurat vs. simulat: preia implicit semnalele cu setarile facute in grafice (UI, clock/PLL, persistenta, intervale, referinte, unitati si redare). Functioneaza si cu mai multe canale pregatite pe rand in acelasi grafic. Separat pastreaza limitele individuale; sunt disponibile scari comune si alinierea vizuala a inceputului ferestrelor, fara scalarea duratei sau amplitudinii.
- Teme, limbi RO/EN, ajutor cu cautare si sesiuni salvabile.

## Memorie si raspuns

Punctele originale raman float64. Statisticile sunt calculate pe blocuri, ponderile constante ocupa un singur scalar, iar timpul si tensiunea importate pot imparti acelasi buffer. Panourile ascunse isi amana redesenarea. Rezultatele waveform sunt reutilizate la zoom/fonturi si recalculate cand se schimba datele sau parametrii de masurare. Cache-ul surselor nu le pastreaza in viata dupa eliminarea ultimului canal.

Pe exportul WRITE de 8.388.576 de puncte, verificarea separata a importului + statisticilor a redus peak RSS de la aproximativ **704 MiB la 251 MiB**. Aceasta masuratoare nu reprezinta RAM-ul total al interfetei. [Raportul si metoda](teste/rezultate/performanta/RAPORT_MEMORIE.txt).

## Diagnosticare

[Optimizări, măsurători și loguri de crash](docs/PERFORMANCE.md). În aplicație: **Instrumente → Deschide logurile aplicației**. Pe Windows, logurile desktop sunt în `%LOCALAPPDATA%\SignalStudio\logs`; pe macOS, în `~/Library/Logs/SignalStudio`.

Din folderul proiectului:

```sh
# macOS
./"Start Signal Studio.command" --check
./"Start Signal Studio.command" --repair
```

```bat
REM Windows Command Prompt
"Start Signal Studio.bat" --check
"Start Signal Studio.bat" --repair
```

Log: `runtime/logs/startup.log`. Vezi [INSTALL.md](docs/INSTALL.md) pentru copiere pe alt calculator si optiunile complete. Instalarea de la zero, Python privat si pornirea ulterioara offline au fost verificate pe macOS; rularea nativa Windows trebuie verificata pe acel sistem.

Masuratorile din CSV sunt estimari documentate; diferentele fata de histogramele interne AEDT, inclusiv EyeJitterP2P, raman explicite in ghid si in rapoartele de analiza.

Analiza BER estimata pentru NRZ: bathtub, contururi timp/prag si suprafata 3D. [Ghid BER](docs/BER_ANALYSIS.md).
