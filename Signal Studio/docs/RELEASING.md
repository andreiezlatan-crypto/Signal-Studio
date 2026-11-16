# Distribuție și actualizări

Repository: https://github.com/andreiezlatan-crypto/Signal-Studio

## Instalare desktop

- Windows x64: `SignalStudio-VERSION-windows-x64-setup.exe`, instalare pentru utilizatorul curent, fără administrator, în LocalAppData/Programs/Signal Studio. Sunt disponibile scurtături și dezinstalare. Sesiunile sunt păstrate în datele utilizatorului.
- macOS Apple Silicon: DMG/PKG/ZIP `macos-arm64`; Intel: `macos-x64`. Deschide DMG și copiază Signal Studio.app în Applications sau folosește installerul PKG. Pentru înlocuirea automată trebuie să ai drept de scriere în folderul aplicației; `~/Applications` este o alternativă.
- Build-urile native includ Python și dependențele. Installerul bootstrap macOS, dacă este oferit separat cu `bootstrap` în nume, pregătește mediul prin Internet la prima pornire; nu este un build autonom.
- Certificatele de semnare Windows și Apple Developer/notarizare nu sunt incluse. Build-ul macOS folosește semnarea ad-hoc PyInstaller în absența unei identități configurate. Distribuția fără avertismente de publisher/Gatekeeper necesită certificatele și notarizarea autorului.

## În aplicație

Din versiunea 1.22, **Conectează-te cu GitHub** folosește un cod scurt confirmat în browser. Înainte de distribuție, proprietarul înregistrează o GitHub App cu Device Flow, Contents read-only, instalată numai pe Signal-Studio, și adaugă Client ID-ul public în `assets/github_app.json`. [Configurarea completă](GITHUB_SIGNIN.md). Identificatorul nu este un secret; nu se distribuie client secret sau chei private. Configurația goală arată explicit că înregistrarea nu a fost încă finalizată.

Credentialele de acces și refresh sunt păstrate opțional în Keychain / Credential Manager. Reînnoirea tokenurilor emise prin device flow nu necesită client secret. Anularea și expirarea codului permit o nouă încercare. Deconectează șterge credentialele locale; revocarea din GitHub se face separat în Authorized GitHub Apps. Opțiunea de token personal de mai jos rămâne în secțiunea Avansat.

Instrumente → Actualizări aplicație și Setări aplicație → Documentație și versiuni deschid aceeași fereastră. Modurile sunt:

1. Doar notificare: verifică versiunea stabilă publicată; alegi descărcarea și instalarea.
2. Descarcă automat: descarcă și verifică pachetul, apoi continui lucrul până alegi repornirea.
3. Descarcă și instalează la următoarea pornire: pachetul pregătit este aplicat la următoarea deschidere. O instalare nouă arată apoi versiunea și schimbările.

Repository-ul rămâne privat. Proprietarul invită conturile care au voie să descarce aplicația; installerul inițial se descarcă din GitHub Releases după autentificarea în browser. Aplicația folosește API-ul GitHub Releases cu autentificarea individuală a utilizatorului.

În Actualizări aplicație → Acces la repository privat, introdu propriul token GitHub cu acces de citire la repository. Nu trimite tokenul prin chat și nu folosi un token comun pentru toate persoanele. Dacă tipul tokenului și relația contului cu repository-ul permit, limitează-l la acest repository și `Contents: read`. Tokenurile fine-grained au limitări pentru outside/repository collaborators; folosește un tip acceptat de GitHub pentru contul respectiv. Vezi [documentația GitHub despre tokenuri](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).

Păstrarea tokenului este opțională: Keychain pe macOS / Credential Manager pe Windows, separat de installer, sesiuni și setările aplicației. Dacă nu bifezi păstrarea, tokenul este folosit numai în procesul curent. Deconectează șterge credentialul local. Descărcarea privată folosește identificatorul asset-ului și API-ul autentificat; antetul Authorization nu este trimis către CDN după redirecționare. `SIGNAL_STUDIO_GITHUB_TOKEN` poate fi folosit pentru un mediu administrat, fără a fi copiat în setări.

Release-urile draft/prerelease și versiunile egale/mai vechi sunt ignorate. Pachetele fără digest SHA-256 publicat de GitHub nu se instalează automat. Un 404 la repository-ul privat nu este prezentat drept confirmare că aplicația este actualizată: poate însemna acces lipsă sau lipsa unui release. Vizibilitatea repository-ului nu este modificată de aplicație sau workflow.

Sesiunea încărcată este salvată în recuperarea locală înaintea instalării. La revenire folosește Reia sesiunea din notificarea de recuperare. În macOS, helper-ul așteaptă închiderea procesului, păstrează aplicația veche și schimbă bundle-ul prin redenumire. La eșecul înlocuirii, revine la aplicația veche. Windows folosește installerul per utilizator și pornește aplicația după instalare.

Un proiect deschis din surse nu este suprascris de updater: versiunea desktop se instalează separat. CSV-urile, măsurătorile și documentele utilizatorului nu intră în installer.

## Publicarea unui update

1. Modifică `signalstudio/version.py` folosind MAJOR.MINOR.PATCH și data reală a release-ului.
2. Adaugă prima intrare în `docs/CHANGELOG.md`, cu funcții noi și bug-uri corectate. Actualizează versiunea din README.
3. Rulează verificările și `python scripts/release_metadata.py`. Versiunea curentă trebuie să aibă o intrare unică în changelog.
4. Commit și push pe `main`. Workflow-ul `Build and release Signal Studio` verifică versiunea și construiește Windows x64, macOS ARM64 și Intel. Poate fi pornit și manual sau cu tag `vVERSION`.
5. Numai după succesul tuturor build-urilor/testelor se creează un draft cu asset-uri, apoi se publică drept latest. Nu se publică un installer parțial dacă un sistem nu trece build-ul. Un release existent este păstrat; pentru alt update se crește versiunea.

Permisiunea `contents: write` este limitată la jobul de publicare. Într-un repository nou poate fi necesară activarea GitHub Actions. Nu sunt necesare token-uri personale în cod. Runner-ele Windows/macOS trebuie să poată instala dependențele fixate din PyPI.

Istoricul din aplicație și notele GitHub sunt citite din același CHANGELOG. Datele intrărilor istorice reflectă documentația existentă, nu implică existența retroactivă a installerelor publicate.

## Construire locală

Pictograma nativă este în `assets/icons/`: SVG editabil, PNG pentru Qt, ICO pentru executabilul/installerul Windows și ICNS pentru bundle-ul macOS. După modificarea SVG, regenerează exporturile cu `.venv/bin/python scripts/build_icons.py` (Windows: `.venv\Scripts\python.exe scripts\build_icons.py`) și include-le în commit. Scările multiple sunt deja incluse în ICO/ICNS; nu este necesară regenerarea la fiecare build. Pictograma fișierului `.command` din Finder aparține lansatorului Terminal; aplicația `.app` construită are pictograma proprie. La verificarea unui update, relansează aplicația instalată; scurtăturile fixate anterior pot păstra pictograma veche până sunt eliminate și fixate din nou.

Din folderul Signal Studio, cu Python 3.13 și dependențele proiectului:

```sh
python -m pip install pyinstaller==6.22.3
python scripts/build_desktop.py
```

Windows necesită și Inno Setup 6 (`ISCC.exe`). Construiește pe fiecare sistem/arhitectură; PyInstaller nu este cross-compiler. Pentru verificare fără PyInstaller:

```sh
python scripts/build_desktop.py --source-only
python scripts/build_desktop.py --bootstrap  # numai macOS, Internet la prima pornire
python scripts/release_metadata.py --notes dist/release-notes.md
```

Pachetele se găsesc în `dist/`; sunt excluse din git. Installerul bootstrap nu este publicat de workflow în locul build-ului nativ dacă acesta eșuează.

## Verificări

```sh
QT_QPA_PLATFORM=offscreen python -m unittest discover -s teste/actualizari -p 'test_*.py'
QT_QPA_PLATFORM=offscreen python -m teste.actualizari.check_gui
```

Testele locale verifică transportul public/privat și integritatea pachetelor cu răspunsuri simulate, antetele de autentificare, eliminarea credentialului la redirect, politica versiunilor, istoricul, dialogurile și handoff-ul. Stocarea macOS este verificată printr-un backend simulat; testul Credential Manager rulează numai pe Windows. Aceste teste nu demonstrează publicarea sau instalarea pe Windows. Workflow-ul include smoke-test al executabilului înghețat și instalare/dezinstalare nativă Windows; rezultatele sunt valide numai după rularea sa efectivă.
