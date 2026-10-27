# Version history / Istoric versiuni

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
