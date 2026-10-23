# Convertor CSV pentru Ansys

## Nou: numarare automata si Signal Studio

- Porneste `Porneste convertorul.command` pentru numarul complet/nenul de puncte
  si limita proprie (de exemplu 150000 sau 100000).
- Analizorul separat si lansatorul sau sunt in folderul vecin `Signal Studio`.
- [Ghidul complet Signal Studio](../Signal%20Studio/GHID_SIGNAL_STUDIO.txt) explica importul,
  suprapunerile, clock-ul, eye, masuratorile, mastile, markerele si exportul.

Analizorul lucreaza cu date complete. Limita de export Ansys nu modifica
masuratorile sale. Preset-urile de masti sunt referinte cu sursa si context;
rezultatul nu reprezinta certificare PCI-SIG/JEDEC/IEEE.

Walkthrough complet, cu fiecare setare si importul in Ansys pentru PCIe,
DDR si Ethernet:
[GHID_COMPLET_CONVERTOR_SI_IMPORT_ANSYS.txt](GHID_COMPLET_CONVERTOR_SI_IMPORT_ANSYS.txt).

Ruleaza interfata:

```sh
python3 eye_converter_gui.py
```

Necesita Python 3 cu Tkinter pentru interfata. Conversia foloseste numai biblioteca
standard Python. Versiunile initiale sunt pastrate in fisierele `.py.bak`.

## Utilizare rapida cu preseturi

1. Selecteaza bulina **PCIe**, **DDR / RAM**, **Ethernet**, **USB** sau **Automat / altele**.
2. Alege fisierul CSV. Formatul si separatorul detectate apar sub lista de canale.
3. Daca exista mai multe canale, alege semnalul din lista.
4. Apasa **Converteste CSV**. Fara folder selectat, iesirea se salveaza langa sursa.

### Eye-grid mare / import lent

La **Marime import** poti alege Complet, maximum 20.000, 50.000 sau 100.000
de puncte. Modurile rapide grupeaza celule vecine pe ambele axe si insumeaza
populatiile. Nu sar peste fiecare al doilea punct. Suma populatiilor se
pastreaza, dar coordonatele devin centrele grupurilor si rezolutia scade.
Foloseste modul complet pentru evaluari detaliate ale formei sau mastii.
O amplitudine maxima locala sau pozitia exacta a unei margini nu se conserva.

Numarul raportat este limita maxima; celulele zero omise pot reduce suplimentar
numarul exportat. Limita nu garanteaza timpul de import in Ansys.
Un waveform fara populatii reale este refuzat in modul rapid.

Iesirile rapide au numele `*_ansys_fast_20000.csv` (sau limita aleasa),
pentru a nu inlocui iesirea completa. Linia de comanda accepta:

```sh
python3 convert_eye_csv_for_ansys.py eye.csv --max-eye-points 20000 --skip-zero
```

Variante deja pregatite din exporturile tale se afla in folderul
`IMPORT_RAPID_ANSYS`; vezi `CITESTE_MA.txt` pentru corespondenta cu sursele.

Preseturile sugereaza canalul din antet numai cand alegerea este unica.
Ele nu impun unitati sau rate de transfer: unitatile se citesc din fisier,
iar daca lipsesc sunt presupuse s si V, conform rezumatului din fereastra.
Selectarea altui preset automat reseteaza setarile personalizate.

Bulina **Manual** deschide configurarea completa. Butonul **Setari manuale...**
este disponibil si pentru ajustarea unui preset: format, separatori, coloane,
unitati, multiplicatori si omiterea populatiilor zero. Rezumatul setarilor
ramane vizibil pe ecranul principal.

## Ce inseamna suport pentru PCIe, RAM si Ethernet

Convertorul lucreaza cu **structura masuratorii**, indiferent de protocol.
Nu exista o setare electrica PCIe/DDR/Ethernet aplicata datelor.
Timpul si tensiunea pot fi negative; nu se elimina semnul, nu se aplica modul
si nu se deplaseaza originea pentru a face valorile pozitive.

Formate acceptate:

1. **Eye-grid cu metadate**: exportul original cu `%Time_Per_Column`,
   patru linii de valori pentru metadate si matricea populatiilor.
   Se pastreaza originea, pasii (inclusiv negativi) si offseturile gridului.
2. **Tabel**: timp, tensiune si, optional, populatie; cu sau fara antet.
   Antetele uzuale sunt detectate automat.
   Pentru un export cu mai multe canale, selecteaza explicit coloana dorita.
3. **Matrice cu axe**: prima linie contine timpii (prima celula este eticheta sau
   goala); fiecare linie urmatoare incepe cu tensiunea, apoi populatiile.
   O matrice cu prima celula goala este detectata automat; altfel alege Matrice.

Iesirea ramane `Time_s,Voltage_V,Population`, cu virgula ca separator si punct
zecimal. **Un waveform brut este exportat cu Population=1 pentru fiecare
esantion; nu devine automat o histograma eye.** Construirea unei diagrame eye
dintr-un waveform necesita suplimentar perioada de bit/UI si alinierea semnalului.
Compatibilitatea importului final trebuie verificata in modulul Ansys folosit.

## Configurare

- Format, separator si zecimal: incepe cu **Automat**.
- Separatoare: virgula, punct si virgula, TAB, bara verticala.
- Encoding: UTF-8, UTF-16 si Windows-1252; BOM-ul este tratat.
- Numere: semn +/-, minus Unicode, exponent E/e sau D/d.
- Coloane: numar de la 1 sau textul exact al antetului.
  Populatie gol = detectare; `none` = fiecare esantion are populatia 1.
- Unitati: s/ms/us/ns/ps/fs si V/mV/uV/nV. µ si μ sunt recunoscute in antete.
- **auto** citeste unitatile din antete precum `Time [ns]`, `Time_ps`,
  `Voltage [mV]`. Fara unitati declarate se presupun secunde si volti.
  Pentru eye-grid sau matrice este recomandat sa verifici/selectezi explicit
  unitatile exportului.
- Multiplicatorii suplimentari se aplica **dupa** conversia unitatilor.
  Exemplu: date in ns -> selecteaza ns si lasa multiplicatorul 1.
- Pentru timp in UI, alege explicit s si foloseste perioada unui UI, in secunde,
  ca multiplicator. Convertorul nu poate deduce viteza legaturii din valorile CSV.
- Optiunea de omitere a zerourilor se refera exclusiv la **populatie**.
  Un timp 0 sau o tensiune 0 nu sunt eliminate.
- Populatia nu poate fi negativa: reprezinta numarul/ponderea aparitiilor,
  nu tensiunea. Un numar negativ aici poate indica o coloana aleasa gresit.
- Dimensiunile neconforme, celulele lipsa, NaN/Inf si unitatile nerecunoscute
  genereaza erori explicite; nu sunt reparate prin inventarea datelor.
- Fisierul sursa nu se modifica. Iesirea se scrie atomic: daca apare o eroare,
  un fisier de iesire existent ramane intact. La succes, destinatia este inlocuita.

Nu orice CSV arbitrar poate fi interpretat fara configurare. Antetele speciale,
coloanele necunoscute sau alte orientari de matrice necesita alegerea explicita
a coloanelor/unitatilor sau adaptarea formatului de intrare.

## Exemple

Waveform RAM / Ethernet cu valori negative si virgula zecimala:

```csv
Time [ns];Voltage [mV]
-2,5;-100
0;250
2,5;-50
```

Eye deja in format de puncte:

```csv
Time_s,Voltage_V,Population
-1e-9,-0.2,12
0,0,0
1e-9,0.2,8
```

Matrice (selecteaza explicit ns si mV):

```csv
;-1;0;1
-100;0;2;0
100;3;0;4
```

Linie de comanda:

```sh
python3 convert_eye_csv_for_ansys.py masurare.csv
python3 convert_eye_csv_for_ansys.py ram.csv --format table --time-column 1 --voltage-column 3 --time-unit ns --volt-unit mV
python3 convert_eye_csv_for_ansys.py matrice.csv --format matrix --time-unit ps --volt-unit mV --skip-zero
```

## Verificare

```sh
python3 -m unittest -v
```

Testele includ conversia legacy, axe negative/descrescatoare, offseturi, unitati,
encodari, fisiere cu mai multe canale si pastrarea destinatiei la eroare.
Sunt organizate separat in [teste/](teste/), in subfolderele `conversie/`,
`preseturi/`, `reducere_puncte/` si `inspectie_sursa/`. Comanda se ruleaza
din folderul principal al convertorului si descopera toate categoriile.
