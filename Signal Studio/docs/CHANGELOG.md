# Version history / Istoric versiuni

## 1.7.2 — 2026-10-28

- Claritate eye pe fiecare canal: filtru vizual reglabil 0–100%, netezire locala si atenuarea densitatilor slabe; revenire imediata la original prin debifare.
- Interpolare vizuala 1x/2x/3x cu limita de 2,1 milioane pixeli/canal si cache de o singura imagine; coordonate pastrate, fara crestere declarata a rezolutiei instrumentului.
- Afisarea foloseste grila nativa a exportului cand filtrul este activ. Masuratorile, BER, mastile si CSV-urile raman nefiltrate. Celule exacte ocoleste filtrul.
- Setari independente RX/TX, salvate in sesiune si aplicate la export imagine. Avertizare cand populatia atinge limita verticala a sursei si spatiu suplimentar la incadrarea automata; limitele manuale raman prioritare.
- Verificari pe fisierele reale PCIe RX/TX; testele si rezultatele sunt in subfolderele claritate_eye.

## 1.7.1 — 2026-10-28

- Corectie pentru screenshot-ul bathtub WRITE: populatia finita se termina aproximativ la 5e-3; graficul separa acum explicit observatiile de model, fara unire artificiala sau BER=0.
- Vedere implicita Date observate + model automat: prefera cozile gaussiene sustinute de diagnostic; altfel poate afisa un Dual-Dirac orientativ, etichetat nevalidat. Diagnosticul ramane respins si nu sunt generate marje/validari ale tintei pentru modelul orientativ.
- Optiune Numai date observate; marker pe ultima populatie observata a fiecarei margini, zona fara observatii marcata, banda explicativa pentru predictii sub limita axei Y.
- Offsetul temporal comun al modelului este pastrat pentru alinierea cu observatiile, inclusiv in vederea RJ/DJ.
- JSON include separat model_kind, model_diagnostics_supported, observed_limits si exploratory_fit; observatiile si sursa raman neschimbate. Regresie pe fisierul real LeCroy WRITE si pe date cu fit acceptat/respins/indisponibil.

## 1.7.0 — 2026-10-28

- Flux CSV -> analiza automata -> grafic + tab Masuratori / calitate in aceeasi fereastra, fara transfer prin alte programe.
- Masuratori pe grila nefiltrata: rezolutii, populatii, distributii native, dispersie, peak-to-peak si latimi 10–90% per margine, deschidere intre cuantile 1–99%.
- Ajustare gaussiana independenta a cozilor interioare, in scara Q; pastreaza asimetriile. Sunt testate mai multe ferestre reale de fit, suportul in bin-uri, rezolutia, reziduurile si sensibilitatea la latimea benzii.
- Extrapolarea automata apare punctat numai cand diagnosticul o permite. Statutul este conditional, nu BER numarat sau interval de incredere. Datele observate raman nefiltrate si disponibile cand fit-ul este respins.
- Pentru modelul acceptat: moment de esantionare optim, log10(BER) minim si deschidere la tinta; aceste rezultate sunt etichetate explicit ca predictii ale modelului.
- JSON include masuratori, criterii numerice, ferestre testate, motivele respingerii, provenienta si curbe distincte. Verificari pe distributii gaussiene asimetrice, distributii limitate/neuniforme, grile rare si fisierele reale WRITE/READ.

## 1.6.0 — 2026-10-28

- Configurare BER automata implicita: detectie niveluri, prag RX, fereastra eye; UI configurat este retinut cand este compatibil geometric. Altfel se raporteaza explicit o estimare geometrica locala analizei, fara schimbarea semnalului sau UI-ului din graficul principal.
- Ambele margini sunt afisate in acelasi grafic; vechea impartire pe margini este eliminata inclusiv pentru sesiunile existente.
- RJ/DJ calculat automat: crossing-uri pe waveform cand este disponibil; model efectiv ponderat din Population altfel, marcat explicit ca aproximatie afectata de slew-rate/binning, nu masurare TIE. Densitate de tranzitii 50% explicita ca ipoteza NRZ aleator, nu rezultat masurat.
- Mesaj direct pe grafic pentru lipsa datelor/convergentei sau procesare, in loc de canvas gol. Recalculare automata si mod manual optional.
- Ajutor BER / abrevieri cu cautare si F1; glosar extins de termeni, etichete extinse si explicatii ale ipotezelor.
- Regresie pe LeCroy WRITE pornind de la UI implicit gresit 400 ps: bathtub si model RJ/DJ se genereaza fara introducerea manuala a parametrilor. Nicio modificare a sursei sau a masuratorilor principale.

## 1.5.2 — 2026-10-27

- Bathtub pentru eye-grid foloseste implicit CDF-ul populatiei din banda pragului pe grila nativa, fara netezire sau extrapolare a cozilor. Este etichetat ca proxy ponderat de slew-rate, nu BER numarat / TIE. Modelul gaussian vertical ramane selectabil explicit.
- Detalii separate ale marginilor cu aceeasi scara X, pentru a vedea pantele fara modificarea timpilor sau a parametrilor RJ/DJ.
- RJ/DJ suprapune acum CDF-ul crossing-urilor efective cand exista waveform verificat; altfel afiseaza separat, cu eticheta explicita, populatia nativa la prag. Parametrii manuali nu sunt dedusi sau ajustati artificial pentru aspect.
- Curbele observate se opresc la populatiile disponibile; golurile sunt indisponibile, nu BER=0. Setarile metodei, benzii, detaliilor si suprapunerii se salveaza per canal si se exporta in JSON.
- Verificare pe fisierul LeCroy WRITE original: grila 2048 x 1024, pante asimetrice vizibile, sursa si masuratorile existente pastrate.

## 1.5.1 — 2026-10-27

- Optiune BER + RJ / DJ (Dual-Dirac) in acelasi dropdown: BER temporal total, referinta doar RJ si PDF cu benzi de buget DJ/RJ la tinta selectata.
- Parametri RJ RMS, DJ delta-delta si densitate tranzitii expliciti; buget TJ calculat prin cuantila exacta a modelului, cu log-CDF stabil.
- Ajustare optionala in fundal pe crossing-urile waveform-ului original / verificat, fara netezire, referinta UI ideala si minimum 1000 crossing-uri. Fara separare din Population sau curba BER de zgomot vertical.
- Provenienta manuala/estimata, invalidare la schimbarea pragului/parametrilor, persistenta per canal si export PNG/JSON cu regiuni si curbe. Benzile reprezinta bugete, nu populatii exclusive; DJ delta-delta nu este DJ fizic exact.

## 1.5.0 — 2026-10-27

- Dialog Analiza BER / Bathtub / 3D pentru canalul eye selectat: NRZ cu model gaussian, prag RX si moment de esantionare reglabile, separator fix al nivelurilor, probabilitate bit 1 explicita.
- Bathtub estimat, contur timp/prag, suprafata 3D rotativa si curba BER vs prag. Tinta BER selectabila; indicatiile sub/peste tinta sunt numai ale modelului.
- Log-CDF stabil numeric, fara BER=0 artificial pentru underflow; dispersie nerezolvata ramane indisponibila. Diagnostic pentru distributii negaussiene / rezolutie grosiera.
- Export PNG si JSON cu ipoteze, provenienta, curbe si harta; setari per canal persistate in sesiuni. Calcul separat de masuratorile AEDT, fara filtrare vizuala sau modificarea sursei. Population nu este numar de biti; nu se declara BER masurat, RJ/DJ sau conformitate.

## 1.4.1 — 2026-10-27

- Grosime semnal independenta pentru fiecare canal, in grupul Canal selectat: waveform si straturi eye monocrome / palete de densitate, inclusiv la export.
- Setarea se salveaza per sursa in sesiuni; sesiunile vechi pastreaza grosimea comuna pe toate canalele. Selectarea altui canal restaureaza propria grosime.
- Grosimea eye este strict vizuala: nu modifica punctele, populatia, masuratorile sau scarile. Celule exacte pastreaza grila originala.

## 1.4.0 — 2026-10-27

- Codul este organizat in pachetul signalstudio/, inclusiv backend-ul aedt_lossless; documentatia, mastile, utilitarele si vechile scurtaturi au foldere explicite. Importurile si caile resurselor/testelor sunt actualizate.
- Doua puncte principale de pornire: Start Signal Studio.command si Start Signal Studio.bat. Prima pornire pregateste automat Python privat daca este necesar, mediul .venv si versiunile fixate. Mediul complet este reutilizat fara pip install la fiecare pornire.
- Blocare pentru instalari concurente, backup automat al mediilor incompatibile, verificari de import/pip check, --check/--setup-only/--repair, log in runtime/logs/startup.log.
- Ponderi unitare broadcast in loc de vectori N x float64, import Ansys cu buffer numeric comun, verificare temporala/statistici pe blocuri. Nu se elimina puncte si nu se reduce precizia float64.
- Cache slab al surselor verificate, eliberare dupa eliminarea ultimului canal; evitarea calculelor/redesenarilor automate pentru panouri ascunse. Salvarile/exporturile actualizeaza explicit cadrele pentru coerenta sesiunilor.
- Statistici waveform reutilizate la schimbari de aspect/zoom; invalideaza la date/parametri. Selectia vizuala cronologica foloseste slicing, cu vecini pentru continuitate, evitand mastile N-elemente la fiecare zoom.
- Profil WRITE (8.388.576 puncte): peak RSS pentru import + statistici aproximativ 704 -> 251 MiB, cu rezultate echivalente la rtol=1e-12. Masuratoarea nu reprezinta RAM-ul total al GUI.
- Verificare reala pe macOS de la zero: Python privat, toate dependentele, GUI si pornire ulterioara offline. Scripturile Windows au logica comuna testata; executia nativa Windows nu este declarata verificata aici.

## 1.3.3 — 2026-10-27

- Interpolare de masurare selectabila Liniara/PCHIP pentru waveform original. PCHIP pastreaza monotonia si nu produce overshoot; se aplica crossing-urilor, measurement point/MinEyeHeight si timpilor 20–80%, fara filtrarea punctelor originale.
- Implementare locala, verificata fata de SciPy inclusiv la capete si timpi neuniformi; evita construirea unui spline complet pentru milioane de puncte.
- Indexarea exacta a segmentelor candidate evita scanari repetate la cautarea crossing amplitude si a pragurilor 20–80%. Nu se elimina esantioane sau fronturi. Cache-ul include metoda de interpolare si setarile manuale.
- Corectie de momente: media circulara alege numai ramura de faza; centrul histogramei se calculeaza cu media aritmetica dupa unwrap.
- Nu se interpoleaza peste goluri mai mari de un UI; esantioanele observate la marginile lor raman disponibile si nu sunt deformate de vecinii de peste gol.
- PCHIP este implicita pentru grafice noi; sesiunile fara noul camp se restaureaza cu metoda liniara. Unitati, axe manuale, numele/ordinea celor 13 parametri si fisierele sursa sunt pastrate.
- Comparatie reproductibila pentru toate cele 13 caracteristici pe WRITE si READ in teste/rezultate/masuratori_ansys/optimisation/. Eroarea RMS pe WRITE scade de la aproximativ 1.09% la 0.26%; diferentele P2P ramase sunt explicit raportate, fara factori de corectie alesi dupa capturi.

## 1.3.2 — 2026-10-27

- Aceleasi 13 denumiri si aceeasi ordine ca Ansys in tabelele Eye, caracteristicile complete si export. EyeHeight statistic este separat clar de MinEyeHeight; la fel pentru latime. Cheile interne raman compatibile cu sesiunile existente.
- Preset de tabel Ansys cu exact cele 13 randuri, inclusiv N/A. Filtrele personalizate raman disponibile. Valorile folosesc unitatile explicite ale axelor (implicit V/ns) si sase zecimale, fara schimbarea datelor SI.
- Importul in fundal poate lega waveform-ul original numai dupa reconstructia identica a tuturor celulelor Population; suporta grile sparse, metadate vechi si cautare portabila in folder/parinte. Sursele noi sunt legate si prin SHA256/optiuni de import.
- Masuratori pe esantioanele cronologice originale, fara cuantizarea Population, pooling al tuturor UI-urilor, statistici de tensiune stabile numeric si crossing-uri interpolate liniar. Graficul pastreaza sursa sa vizuala.
- Crossing/measurement point automate prin estimator NRZ propriu si mod manual separat; rezultatele sunt memorate per setari. Sesiunile vechi isi pastreaza referintele manuale; limitele axelor nu sunt resetate.
- WRITE: MinEyeHeight 0.968209 V fata de 0.9647 V Ansys, EyeWidth 2.346893 ns fata de 2.3452 ns. READ: MinEyeHeight 1.488937 V fata de 1.4883 V. Raport reproductibil pentru toate cele 13 valori pe ambele cazuri.
- Diferentele EyeJitterP2P si ale altor estimatori sunt raportate explicit; nu se declara identitate cu rafinarea/histogramele interne AEDT si nu se ajusteaza algoritmul dupa capturi.
- Utilitar pentru exportul Legend/proprietatilor native din AEDT Windows, fara simulare sau editarea proiectului; contract API testat, executie nativa neverificata aici.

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
