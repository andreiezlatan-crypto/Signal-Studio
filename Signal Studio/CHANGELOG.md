# Version history / Istoric versiuni

## 1.3.1 — 2026-10-27

- Corectie numerica NRZ: nivelurile, zgomotul, Q-ul si EyeHeight 3-sigma folosesc fereastra 40–60% UI, nu o singura coloana. Bin-urile partiale contribuie proportional; fereastra incompleta nu produce valori inventate.
- EyeOpeningFactor statistic separat de raportul deschidere observata/amplitudine; EyeWidth 3-sigma estimat si crossing-uri separate pentru doua UI.
- Protectie explicita pentru jitter/latime statistica sub rezolutia grilei: N/A si motiv, in locul unor valori aparent precise apropiate de zero. Pragul conservator este specific Signal Studio.
- Rise/fall eye 20–80% numai pe waveform cronologic; Population fara cronologie nu produce timpi de front inventati.
- Reproducere WRITE: toate cele 8.388.576 contributii reconstruiesc identic Population. Inaltimea statistica este 667.260 mV, fata de 676.0 mV Ansys, in loc de 813.592 mV anterior. Diferentele ramase sunt documentate, fara declararea echivalentei native AEDT.
- Definitii, ajutor si selectie de export actualizate; verificari numerice si GUI pe WRITE/READ si limite manuale.

## 1.3.0 — 2026-10-27

- Tabelele ascund implicit valorile N/A/nefinite. Optiunea poate fi dezactivata, iar valorile 0 si False raman valide.
- Selectie individuala a randurilor per grafic, cu cautare, selectare/deselectare si metadate/ROI disponibile. Filtrarea nu elimina masuratorile din analiza.
- Dialog comun Fonturi si continut tabel, accesibil din antetul graficului, Aspect si caracteristicile complete.
- Fonturi independente pentru X, Y, legenda, markeri si textul tabelelor. Fontul de tabel este respectat si cand se modifica scara UI.
- Etichetele lungi din tabele se pot imparti pe randuri; latimile si inaltimile se adapteaza fontului si spatiului disponibil.
- Filtrele si fonturile se salveaza per grafic in sesiune; rapoartele JSON pastreaza si preferintele de prezentare.
- Exportul are fonturi X/Y separate, compatibilitate cu vechiul font comun si ascunderea implicita a N/A pentru setari noi.

## 1.2.1 — 2026-10-27

- Corectie de geometrie pentru histogramele discrete: coordonatele importate reprezinta centrele celulelor; marginile se reconstruiesc cu jumatate de pas, in loc de a restrange grila la extremele centrelor.
- Reducerea numarului de bin-uri grupeaza celule native fara schimbarea limitelor si a populatiei, pentru grile uniforme.
- Estimarea Eye height 3-sigma este vizibila langa deschiderea observata in tabelul graficului; definitiile precizeaza diferenta fata de masuratorile statistice Ansys.
- Analiza reproductibila a cazului giovi: toate cele 8.388.576 contributii reconstruiesc exact Population; corectia schimba latimea observata de la 2.307128906 ns la 2.34375 ns.
- Calculele originale nu sunt ajustate pentru a copia valorile Ansys; raman explicite limitele de binning si diferentele dintre estimarea punctuala si fereastra statistica.

## 1.2.0 — 2026-10-27

- Decupare separata a unui eye-grid pe un interval X, cu detectarea unei repetitii geometrice sau limite manuale.
- Sunt pastrate toate coloanele/valorile Population si toate nivelurile de tensiune din interval; timpul poate fi translat la zero, fara scalare.
- Sursa nu este modificata; raportul precizeaza populatia selectata/exclusa si amprentele SHA256.
- Sidecar .eye-window.json aplica fereastra de afisare la reimport, fara sa inventeze un UI fizic sau sa modifice UI-ul deja configurat.
- Actiunea deschide separat rezultatul, dezactiveaza suprapunerea eye in acel panou si incadreaza fereastra.
- Decuparea unei histograme nu scurteaza durata capturii, nu elimina jitterul acumulat si nu recupereaza ordinea cronologica.
- Script reproductibil scripts/prepare_eye_window.py si verificari pe grila RX reala.

## 1.1.0 — 2026-10-27

### Appearance and navigation

- Teme Albastru original, Alb si Negru pentru interfata si grafice; fundalul graficului poate fi ales independent.
- Familie/marime font UI, marime pictograme, controale compacte si preset-uri Compact / Confort / Prezentare, cu preferinte persistente.
- Grila completa, principala, cruce la zero sau ascunsa, cu intensitate reglabila.
- Setari cu o singura zona de scroll, sectiuni pliabile si cautare fixa; Ctrl+K deschide cautarea pentru graficul activ.
- Meniu la click dreapta pe grafic: incadrare, numai X/Y, scari si export.
- Fonturi independente pentru titlul si legenda fiecarui grafic; salvare in sesiune.
- Preset-uri de pas X/Y: 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 2.5, 5 si 10, plus automat, in ns/V.

### Custom image reports

- Selectie individuala a caracteristicilor din tabelul exportat, cautare si ascunderea optionala a valorilor N/A.
- Selectia canalelor din legenda si a campurilor CH, nume, rol, redare si opacitate.
- Marimi finale in pixeli pentru axe/gradatii, titlu, legenda, markeri si tabele; 0 pastreaza modul automat.
- Preset-uri Text mare si Publicatie 4K; latime reglabila a panoului din dreapta.
- Previzualizare a exportului cu incadrare, 50%, 100% si 200%, fara alegerea unui fisier de destinatie.
- Restaurarea legendei, fonturilor si limitelor originale dupa export si previzualizare, inclusiv la esec.

### Documentation

- Ghidurile RO/EN si ajutorul actualizate; ideile si sursele pentru utilizare practica sunt in docs/USABILITY.md.
- Setarile noi de export sunt compatibile cu sesiunile vechi prin valori implicite. Esantioanele si masuratorile nu se schimba la modificarea aspectului.

## 1.0.0 — 2026-10-27

Prima versiune numerotata si documentata. Functiile dezvoltate anterior sunt consolidate aici; nu atribuim retrospectiv numere sau date unor versiuni care nu au avut release-uri documentate.

### Application and distribution

- Setari ale aplicatiei cu schimbare Romana / English si preferinta persistenta.
- Ghid local de utilizare in engleza, document de instalare RO/EN si legaturi din aplicatie.
- Instalatoare pentru Windows/macOS: mediu virtual local, dependente cu versiuni fixate si verificare de integritate a instalarii.
- Lansatoare care pot initia instalarea cand mediul lipseste.
- Pictograme distincte pentru preferinte, reglaje grafic, axe, aranjament, tabele, suprapunere, maximizare si Ansys.

### Signal analysis

- Import de waveform si eye-grid, inclusiv valori negative si selectie de coloane/unitati.
- Comparatie canale masurate/simulate, opacitate, culori CH sau paleta densitate, netezire vizuala si referinte zero.
- Spatiu de lucru cu unul, doua sau trei grafice, suprapunere, separatoare, reordonare si inchidere/redeschidere panouri.
- Markeri, delta, regiuni evidentiate, statistici, modele timing si evaluare de masti cu context.
- Scari comune X/Y, copiere separata a axelor, Min/Max/Pas si pastrarea limitelor manuale la redesenare.
- Sesiuni JSON, raport JSON si ajutor local cu cautare.

### Ansys workflows

- Convertor CSV integrat, preset-uri si detectarea numarului de puncte; limitare optionala prin gruparea celulelor.
- Creare Population din waveform, calculator UI, centrare a ochiului si sidecar-uri pentru metadate/trase.
- Pregatirea separata a pachetelor integrale pentru AEDT, cu toate celulele, inclusiv zero, si verificare a continutului.

### Image reports

- Export PNG/JPEG/SVG/PDF cu fundal, dimensiuni, DPI, calitate si fonturi configurabile.
- Raport curat cu legenda externa, caracteristici in dreapta si tabel markeri X/Y dedesubt.
- Restaurarea aspectului si limitelor graficului dupa export, inclusiv in caz de eroare.

### Verification and limits

- Testele sunt organizate in `teste/<categorie>`; capturile si rapoartele in `teste/rezultate/<categorie>`.
- Mediul de dezvoltare verificat: macOS Apple Silicon, Python 3.13.
- Lansatoarele Windows si executia efectiva a scripturilor AEDT necesita verificare nativa pe Windows/Ansys.
- Rezultatele de masca sunt observate si contextuale, fara certificare automata PCI-SIG/JEDEC/IEEE. Un eye-grid nu recupereaza cronologia, RJ/DJ separate sau BER.

## Development history before 1.0.0

Succesiune functionala, reconstruita din evolutia proiectului, fara date de release inventate:

1. Convertor CSV pentru import Ansys, apoi preset-uri si controlul dimensiunii exportului.
2. Aplicatie de afisare waveform/eye cu masuratori, markeri si export imagine.
3. Interfata moderna, ajutor cu cautare si integrarea convertorului.
4. Spatiu de lucru cu grafice independente si scari comune.
5. Generator Population, calculator UI si imbunatatirea afisarii/comparatiei eye.
6. Pregatire integrala pentru AEDT si corectarea persistentei limitelor manuale.
7. Rapoarte grafice cu legenda si tabele externe.
8. Numerotare oficiala, distributie documentata, instalatoare si limba engleza.

## Version policy

Versiunile viitoare folosesc `MAJOR.MINOR.PATCH`: MAJOR pentru schimbari incompatibile, MINOR pentru functii noi compatibile, PATCH pentru corectii. Actualizeaza `version.py` si adauga o intrare aici la fiecare release. Un release nou nu este publicat automat prin modificarea acestui fisier.
