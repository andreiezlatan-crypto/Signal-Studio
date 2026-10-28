# Analiza BER — Signal Studio 1.7.1

## Pornire simpla

1. Importa semnalul sau CSV-ul eye / Population si selecteaza canalul.
2. Alege **Eye diagram → Vizualizare → Analiza BER / Bathtub / 3D**.
3. Lasa bifat **Configurare automata din date** si alege graficul dorit.
4. **Bathtub BER estimat** afiseaza ambele margini in acelasi grafic; **Masuratori / calitate** contine masuratorile si diagnosticul automat. **BER + RJ / DJ** calculeaza automat parametrii modelului si afiseaza aceleasi doua margini impreuna; dedesubt este distributia probabilitatii jitterului.
5. **Ajutor BER / abrevieri**, sau F1, deschide un ghid cu cautare pentru toti termenii. Exportul PNG/JSON pastreaza graficul, ipotezele si provenienta. Setarile se salveaza separat pentru fiecare canal.

Nu trebuie introduse manual RJ RMS si DJ delta-delta. Modul manual ramane optional: debifeaza configurarea automata numai daca doresti parametri proprii.

## Ce se detecteaza automat si de ce aparea ecranul gol

Pe fisierul LeCroy WRITE, UI-ul implicit de 400 ps nu includea fronturile ochiului; analiza nu avea populatie pe marginile ferestrei. Aplicatia detecteaza acum nivelurile logice, pragul dintre ele si o pereche de fronturi adiacente. Daca UI-ul configurat este compatibil cu distanta fronturilor, este pastrat; altfel se foloseste o **estimare geometrica**, afisata explicit in rezultate.

Aceasta configurare este locala analizei BER. Nu modifica CSV-ul, UI-ul, axele sau masuratorile din graficul principal. Un UI dedus din geometria unui export nu confirma automat rata fizica a emitatorului; pentru comparatii exacte foloseste valoarea reala, apoi **Recalculeaza automat**. Diferentele de jitter pot deplasa varfurile, iar un pattern cu tranzitii lipsa poate face ambigua estimarea perioadei.

Daca datele nu sunt suficiente, pe grafic apare explicatia concreta, inclusiv in timpul calculului; nu mai ramane doar un canvas gol. Informatiile indisponibile nu sunt transformate in BER=0.

## Grafice si metode

### Bathtub BER estimat

Metoda implicita **Date observate + model automat** integreaza populatiile nefiltrate de pe marginile eye, folosind grila nativa si o banda ingusta de tensiune. Pastreaza asimetria si forma observata. Curba observata nu este prelungita artificial. Separat, daca diagnosticul sustine o ajustare gaussiana stabila, modelul extrapolat este afisat intrerupt si etichetat distinct, conform sectiunii despre calitate de mai jos.

Este un **proxy ponderat de ocuparea celulelor si de slew-rate**, nu numarare de erori si nici histograma TIE. Un front lent petrece mai mult timp in banda de tensiune; aceasta ponderare poate influenta forma. Populatia unei celule nu reprezinta numarul de biti independenti. Nu se raporteaza interval de incredere sau limita BER de tip 1/N biti.

Metoda **Model gaussian vertical** ramane disponibila explicit. Estimeaza probabilitatea deciziei gresite din mediile si zgomotul celor doua niveluri, la un moment de esantionare. Acest model nu este echivalent cu separarea jitterului temporal. Formula folosita este:

`BER = (1-P1) * Phi((mu0-Vth)/sigma0) + P1 * Phi((Vth-mu1)/sigma1)`

Phi este repartitia normala standard. Se evalueaza logaritmic pentru a evita BER=0 artificial prin underflow. Formula gaussiana este descrisa in [Ansys INTERCONNECT Eye Diagram](https://optics.ansys.com/hc/en-us/articles/360036107074-Eye-Diagram-EYE-INTERCONNECT-Element); nu se pretinde identitate cu motorul intern Circuit/AMI.

### BER + RJ / DJ (Dual-Dirac)

In modul automat, aplicatia prefera waveform-ul cronologic sau waveform-ul original verificat asociat unui Population:

- Calculeaza crossing-urile rising/falling la pragul detectat, cu interpolare liniara/PCHIP.
- Foloseste o referinta UI ideala fixa, fara recuperare de clock CDR si fara eliminarea driftului.
- Ajusteaza un model Dual-Dirac pe cuantilele tuturor crossing-urilor. Necesita minimum 1000 crossing-uri finite si faze concentrate; crossing-uri repetate in acelasi UI invalideaza estimarea automata cronologica.

Daca exista **numai o histograma eye**, aplicatia ajusteaza automat un **model efectiv ponderat** pe populatiile din banda pragului. Nu genereaza crossing-uri fictive si nu declara acest rezultat masurare TIE sau separare fizica exacta RJ/DJ. Binning-ul, slew-rate-ul, cantitatea de populatie si diferentele de forma pot influenta ambii parametri. Daca dispersia este sub rezolutie, modelul este declarat indisponibil in loc de a inventa un RJ nul.

Densitatea tranzitiilor este implicit **50%, ipoteza pentru date NRZ aleatoare echilibrate**. Nu este o valoare dedusa din exportul eye. In modul manual se poate introduce o valoare cunoscuta, de exemplu 100% pentru un pattern 010101. Aceasta probabilitate nu este acelasi lucru cu procentul bitilor 1.

Curbele:

- Mov: BER total al modelului temporal, cu RJ si DJ.
- Cyan intrerupt: referinta ipotetica doar RJ, cu acelasi sigma si DJ=0.
- Auriu: distributia observata. Din waveform este CDF-ul crossing-urilor efective; din eye este populatia la prag, etichetata explicit ca proxy, nu TIE.
- Portocaliu punctat: tinta BER selectata, nu un nivel demonstrat de captura.

Panoul inferior arata **densitatea probabilitatii jitterului (PDF)**. Banda portocalie este bugetul DJ, iar albastrul extensia RJ necesara tintei. Nu sunt arii exclusive ale evenimentelor fizice: contributiile se suprapun, iar cozile RJ sunt nelimitate. Modelul este explicat in [documentatia Keysight](https://helpfiles.keysight.com/scopes/FlexDCA-UG/Content/Topics/Jitter-Mode/Theory/d_jitter_algorithm.htm). Aplicatia foloseste propria ajustare, nu separarea spectrala/pattern proprietara a unui instrument.

Pentru distributia temporala J, deplasarea x de la centrul eye si densitatea tranzitiilor rho:

`BER(x) = rho * [P(J > UI/2+x) + P(J < x-UI/2)]`

Bugetul TJ se obtine din cuantila simetrica `P(J > TJ/2) = BER_tinta/(2*rho)`. `TJ = DJ_delta_delta + 2*extensie_RJ`, iar deschiderea modelului este `max(0,UI-TJ)`. DJ delta-delta este o separare efectiva a impulsurilor, nu neaparat DJ peak-to-peak fizic. Componentele puternic suprapuse pot fi slab identificabile; DJ afisat 0 poate insemna nerezolvat, nu absenta demonstrata a DJ.

### Contur BER, suprafata 3D si BER vs prag

Aceste trei vederi folosesc modelul gaussian vertical la diverse momente/praguri. Nu reprezinta contururi BER masurate bit-cu-bit. Coordonatele sunt cele fizice ale sursei, inaintea deplasarilor cosmetice la zero din graficul principal. Modelul temporal RJ/DJ nu se aduna automat cu cel vertical.

## De ce Ansys poate afisa automat BER

Un proiect Ansys poate contine sursa de biti, raspunsul canalului, modele de jitter, receiver si rezultatele analizei. Un CSV cu celule eye nu pastreaza obligatoriu toate aceste informatii. [Exemplul oficial Circuit 2026 R1](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeAnalysisExample.htm) poate fi deschis din **Open Examples → Electronics Desktop / Circuit / Signal Integrity / Serial_Channel.aedt**; include Transient, QuickEye si VerifEye.

Pentru raportul QuickEye: **Results → Create Standard Report → Rectangular Plot → Domain: UI → Category: Bathtub**. [Ghidul oficial al rapoartelor QuickEye](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/DisplayQuickEyeAnalysisOutputs.htm) descrie si separarea regiunilor simulate/extrapolate.

Aceste exemple sunt referinte verificate online; aplicatia nu a executat AEDT Windows si nu declara reproducerea motorului Ansys. Pentru BER numarat exact este necesara compararea cu secventa transmisa; pentru separare temporala mai fidela este necesar waveform-ul cronologic sau TIE-ul, cu referinta de clock cunoscuta.

## Termeni, pe scurt

- **BER:** rata erorilor de bit.
- **UI:** durata nominala a unui bit.
- **RJ:** jitter aleator, modelat prin zgomot gaussian.
- **RMS:** medie patratica; pentru jitter centrat, deviatia standard sigma.
- **DJ delta-delta:** separarea efectiva a impulsurilor modelului determinist.
- **PDF:** densitatea probabilitatii; inaltimea acestei curbe nu este BER.
- **CDF:** probabilitatea cumulata pana la o valoare.
- **TIE:** diferenta dintre momentul frontului si referinta temporala ideala.
- **TJ:** latimea jitterului total la tinta BER.
- **NRZ:** semnal binar cu doua niveluri; PAM3/PAM4 necesita alt model.
- **CDR:** recuperarea clock-ului din date; nu este simulata automat de acest modul.

Ghidul din aplicatie include cautare si definitii suplimentare pentru Population, slew-rate, prag RX, sigma, Q si ipotezele de zgomot.

## English quick start

Import data, select Eye diagram, then open BER analysis. **Automatic configuration from data** is enabled by default: no manual RJ/DJ entry is required. Both bathtub edges share one plot. The analysis detects rails, threshold and an eye window; geometric UI estimates are reported explicitly without changing the main plot. Original waveform crossings are preferred when available; otherwise automatic histogram fitting is an effective, slew-rate/binning-limited proxy model, not measured TIE. Transition density defaults to an explicitly assumed 50%. Failures display a visible explanation instead of a blank canvas. Use **BER help / abbreviations** or F1 for searchable definitions. Export PNG/JSON and per-channel settings include model/observed provenance. Ansys projects may retain source, channel, receiver and jitter information absent from a simple eye CSV; equality with its native BER engine is not claimed.


## Masuratori interne si calitatea estimarii (1.7.0)

Tot fluxul ramane in aplicatie: **CSV → referinte automate → masuratori native → diagnostic → grafic si raport**. Nu este necesar sa transferi CSV-ul prin Ansys sau alte programe pentru aceasta analiza.

Tabul **Masuratori / calitate** afiseaza rezolutia temporala/verticala a grilei, ponderile disponibile, banda de tensiune, dispersia totala si peak-to-peak observat per margine, latimile 10–90% si deschiderea dintre cuantilele interioare 1–99%. Definitia fiecarei valori este afisata in coloana Interpretare si la trecerea mouse-ului. Aceste valori nu inlocuiesc cele 13 masuratori AEDT din graficul principal.

Modelul gaussian acceptat de diagnostic foloseste separat cozile interioare ale celor doua margini, astfel incat largimi diferite si asimetrii sa nu fie fortate intr-un singur sigma. Se ajusteaza pozitia fata de cuantila normala (scara Q). Se folosesc numai bin-uri ocupate din grila, nu puncte fabricate prin netezire.

Criteriile interne de diagnostic, incluse si in JSON, sunt:

- minimum 8 bin-uri ocupate per margine; fiecare fereastra eligibila necesita minimum 5 puncte native si o deschidere suficienta in scara Q;
- se testeaza ferestrele de probabilitate 1–10%, 2–15%, 4–22% si 8–30%; sunt necesare cel putin doua ajustari eligibile;
- R² de minimum 0.95 si reziduuri RMS de maximum 0.20 sigma pentru ferestrele acceptate; ferestre foarte slab potrivite resping automat extrapolarea;
- variatia sigma intre ferestre acceptate trebuie sa fie de maximum 10%; sigma trebuie sa fie rezolvata fata de pasul grilei;
- dispersia observata se verifica si cu alte benzi de tensiune; o schimbare mai mare de 30% blocheaza extrapolarea.

Aceste praguri sunt **euristici de diagnostic ale aplicatiei**, nu limite de standard, intervale de incredere sau procente de corectitudine. Sunt raportate toate ferestrele testate si motivele respingerii. Un R² mare nu demonstreaza singur ca o predictie la 1e-12 este corecta.

Linia continua pastreaza distributia observata. Linia intrerupta apare numai in regiunea mai rara decat populatia disponibila si reprezinta o extrapolare gaussiana conditionata. Daca modelul este acceptat, se calculeaza automat momentul care minimizeaza eroarea modelului, log10(BER) minim si deschiderea de esantionare la tinta. Aceste marimi sunt etichetate **model**, nu masuratori directe. Schimbarea tintei nu rescrie datele si nu schimba rezultatele observate.

Daca diagnosticul respinge modelul, curba observata si toate masuratorile disponibile raman in aplicatie; nu se inventeaza BER=0 sau cozi perfecte. Pe fisierele LeCroy WRITE/READ verificate, cozile disponibile nu sustin aceasta extrapolare gaussiana simpla; motivele concrete apar in tabul de calitate. Modelul Dual-Dirac din vederea RJ/DJ ramane o familie separata de modele, cu propria abatere CDF raportata, si nu este declarat validat doar de acest diagnostic.

Principiul ajustarii si extrapolarii cozilor este descris de [Teledyne LeCroy](https://www.teledynelecroy.com/doc/understanding-sda-ii-jitter-calculation-methods). Implementarea locala nu reproduce algoritmii spectrali, separarea DDJ sau motorul proprietar al instrumentului. Pentru un eye CSV, ponderarea de slew-rate si lipsa secventei temporale raman limite fizice ale datelor; nu se declara numar de biti independenti sau BER numarat.

### English: measurements and diagnostics

The entire workflow stays inside Signal Studio. The Measurements / quality tab reports native grid resolutions, population weights, per-edge observed spread/peak-to-peak/10–90% widths, percentile eye opening, fit-window stability and voltage-band sensitivity. Independent Gaussian inner-tail fits retain asymmetry. Automatic extrapolation requires adequate native support, stable Q-scale fits and acceptable diagnostics; criteria are exported, not presented as standards or confidence levels. Solid curves are observed data; dashed rare tails are conditional predictions. When supported, optimum sampling time, minimum model log10 BER and opening at target are calculated automatically. Rejected fits leave observed data available and report the reason, rather than inventing zero errors. Native measurements and the main plot are unchanged.


## Curba oprita, zona centrala goala si model orientativ (1.7.1)

In screenshot-ul WRITE, curba continua se oprea in jurul log10(probabilitate)=-2.3. Banda de prag continea ponderi totale de 91 si 102; cea mai mica populatie nenula reprezenta aproximativ 0.5/91 si 0.5/102. Acestea sunt rapoarte de populatie, nu limite de incredere calculate din biti independenti. Lipsa punctelor din centru nu demonstreaza BER=0.

**Date observate + model automat** afiseaza observatiile continuu. Daca diagnosticul sustine cozile gaussiene, modelul conditionat este afisat intrerupt. Altfel, daca ajustarea ponderata este calculabila, apare separat un **model orientativ Dual-Dirac, nevalidat**. El este o vizualizare a ipotezei modelului, nu o imbunatatire a datelor si nu o dovada ca BER=1e-12 a fost masurat sau confirmat.

Diagnosticul respins ramane respins in tabul de calitate si in JSON. Modelul orientativ nu genereaza rezultate conditional_target sau marje acceptate pentru tinta; valorile observate, populatiile si CSV-ul nu se modifica. Bifa **Afiseaza modelul BER estimat** controleaza suprapunerea; **Numai date observate** afiseaza exclusiv informatia observata.

Triunghiurile marcheaza ultimele populatii observate in directia centrului. Zona fara observatii este identificata pe grafic. Daca modelul coboara sub limita axei (de exemplu 1e-14), o banda explica taierea de afisare; nu se deseneaza o podea BER fictiva si nu se lipesc capetele curbei printr-o linie artificiala.

Raportul JSON separa model_kind, model_diagnostics_supported, observed_limits, exploratory_fit si curbele observate/model. In vederea RJ/DJ, offsetul comun ajustat este pastrat pentru alinierea temporala a modelului cu populatia.

### English: finite observed tails vs model preview

The default Observed data + automatic model view distinguishes finite observations from conditional extrapolation. A failed tail diagnostic remains failed. An optional exploratory Dual-Dirac preview is explicitly unvalidated and does not confirm the requested BER target or create conditional target margins. Observed-only mode is available. End markers show the last observed populations; shaded annotations distinguish unobserved regions and model predictions below the Y-axis range. No artificial zero floor or line joining observed endpoints is introduced. JSON keeps observations, model type, diagnostic status and exploratory parameters separate.
