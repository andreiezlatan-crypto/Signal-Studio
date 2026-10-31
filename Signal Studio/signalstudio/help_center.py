"""Offline, searchable help built from the guide, control notes and metric definitions."""
from .paths import PROJECT_ROOT
from dataclasses import dataclass
from pathlib import Path
import html
import re
import unicodedata
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .characteristics_panel import GROUPS
from .studio_theme import icon
from .localization import language, tr, install_localization
from .appearance import install_appearance, palette

ROOT=PROJECT_ROOT
CONTROL_HELP={
"clear_complete_eye":("Ochi complet — persistenta 256 ns", "Arata ambele directii impreuna din intervalul central fix de 256 ns, la aceleasi faze clock. Nu identifica zgomotul si nu deschide intreaga achizitie. Datele, UI, C2/PLL si masuratorile raman originale/complete. Nota din grafic arata ca vederea este temporala. Afiseaza toata captura revine la persistenta 0."),
"channel_persistence_ns":("Persistenta desen (ns; 0 = toata captura)", "Durata cronologica folosita doar pentru desen, cu ambele sensuri daca directia este Toate tranzitiile. 0 sau o durata mai mare decat captura arata tot. Evenimentele din afara intervalului raman in fisier si masuratori. Culorile sunt relative vederii; un ochi mai deschis aici nu descrie intreaga captura. Nu modifica clock-ul, PLL-ul sau faza. Intervalul apare in export."),
"channel_persistence_position":("Pozitia ferestrei (%)", "0 plaseaza fereastra la inceput, 100 la final, 50 in mijlocul intervalului cu referinta clock valida. Nu cauta automat fereastra cu cel mai bun ochi. Se foloseste numai cand durata de persistenta este pozitiva si mai mica decat captura."),
"channel_transition_view":("Tranzitii eye (waveform)", "Toate tranzitiile / Doar 1→0 (falling, descrescator) / Doar 0→1 (rising, crescator). Selectie numai vizuala a perechilor cronologice in apropierea crossing-urilor, cu panta si banda de tensiune potrivite. Pastreaza faza C2/PLL, UI si esantioanele; tabelele masoara intregul semnal. Nu aliniaza fronturi, nu decodeaza biti si nu identifica sigur zgomotul. Expunerea este relativa selectiei. Necesita waveform; Celule exacte si afisarea in timp nu folosesc selectia. Reset revine la Toate tranzitiile."),
"clock_model":("Recuperare clock extern", "Fronturi externe reproduce metoda fara PLL. PLL extern ordin II (Type II) aplica modelul custom referintei C2, apoi multiplicatorul. Nu foloseste faza C1. Schimba sincronizarea si masuratorile, nu numai aspectul. Sesiunile vechi raman fara PLL."),
"pll_fn":("PLL fn — frecventa naturala (MHz)", "Frecventa naturala fn a PLL-ului Type II. Nu este banda -3 dB; aceasta este derivata si afisata. La zeta 0,707, banda este circa 2,06*fn. Implicit 1,5 MHz este o valoare software custom, nu un preset PCIe validat. Copiaza parametrii osciloscopului. Stabilizarea estimata nu este eliminata automat din captura."),
"pll_damping":("PLL amortizare (zeta)", "Amortizarea polilor modelului de ordin II. Implicit 0,707; critic = 1. Influenteaza tranzitoriul si suprareglajul. Valoarea trebuie corelata cu instrumentul; modificarile pot schimba jitterul si deschiderea eye masurate. Nu modifica esantioanele originale."),
"gen3_external_preset":("PCIe Gen3 / clock extern 100 MHz", "Sincronizare: necesita C1 waveform selectat si C2 extern deja ales la Clock / referinta. Configureaza UI 125 ps, 80 UI pe perioada clock nominal 100 MHz, prag automat, histerezis 10% si PLL Type II custom cu fn/zeta curente. Valorile custom nu sunt un preset PCIe normativ. Nu alege canale automat, nu recupereaza clock din date, nu aplica offseturi, egalizare sau masti de conformitate. Esantioanele si amplitudinile sunt pastrate. Nu garanteaza deschiderea ochiului."),
"clock_hysteresis":("Histerezis clock extern (%)", "Sincronizare: 0–30%, implicit 10 in configuratii noi. Praguri inferior/superior la +/- procent din amplitudinea 5/95% fata de pragul central. Confirma frontul intre cele doua praguri si pastreaza ultimul crossing central interpolat al excursiei confirmate. Evita numararea repetata a oscilatiilor mici in jurul pragului. Nu netezeste timpii, nu aplica PLL si nu foloseste datele ca clock. 0 reproduce detectorul vechi; sesiunile vechi il restaureaza la 0. Schimba sincronizarea si poate schimba masuratorile, nu numai afisarea. Reset vizualizare il pastreaza."),
"scope_palette":("Spectrum osciloscop", "Paleta eye: violet/albastru pentru densitati rare, cyan/verde intermediare, galben/rosu dense. Nu reprezinta clasificare certa semnal/zgomot. Cu Intensitate eye, Pastreaza tranzitiile slabe si Paleta densitate active, punctele native rare nu mai sunt estompate suplimentar prin alpha; pragul schimba contrastul culorilor. Zero populatie ramane transparent. Evidentiaza tranzitiile activeaza configuratia. Sliderele de densitate pot modifica separat vizibilitatea culorilor. In CH monocrom ramane estompare blanda pentru suprapunere. Masuratorile nu se schimba."),
"channel_tone_preserve":("Pastreaza tranzitiile slabe", "Activ implicit. Densitatile mici pot apartine tranzitiilor rapide sau rare, nu doar zgomotului. Estompeaza continuu fara eliminare stricta sub prag. Expunerea si gamma modifica doar culorile, independent de transparenta. Zero populatie ramane transparent. Debifarea reactiveaza pragul strict vechi si poate ascunde tranzitii reale. Setare per canal, salvata in sesiune si decupaje."),
"channel_tone":("Intensitate eye / estompare fundal (vizual)", "Vizualizare > Claritate eye > Evidentiaza tranzitiile. Estompare reversibila a densitatilor rare, nu clasificare fizica semnal/zgomot. Debifeaza pentru comparatie; poate ascunde jitter real. Masuratorile pastreaza toate datele originale. Presetul selecteaza Densitate continua si opreste filtrele vechi pe canalul ales."),
"channel_tone_floor":("Prag densitate relativa (%)", "Prag 0–30%, implicit 2%, fata de percentila de saturatie a distributiei complete. Cu Pastreaza tranzitiile slabe bifat, pragul controleaza estomparea continua. Numai in modul strict, debifat, densitatile sub prag devin transparente. Nu reprezinta procentul de zgomot eliminat. Incepe cu 1–2%. Poate ascunde evenimente reale rare; valorile masurate raman neschimbate."),
"channel_tone_gamma":("Contrast densitate (gamma)", "0,3–3, implicit 0,7. Mai mic lumineaza densitatile intermediare, mai mare le intuneca. Inlocuieste iluminarea logaritmica numai cand Intensitate eye este activata. Se aplica numai canalului selectat si imaginii/exportului."),
"channel_tone_exposure":("Expunere eye (%)", "10–300%, implicit 100%. Regleaza luminozitatea/saturatia culorilor dupa prag si gamma; separat de opacitatea generala a canalului. Referinta ramane legata de distributia completa, fara recalibrare la zoom. Se pastreaza in sesiune si decupaje."),
"chronological_eye":("Trase fine din waveform", "Importa waveform-ul timp/tensiune. Selecteaza Eye diagram si configureaza UI, Clock / referinta si UI pe perioada clock conform masurarii. Trase fine si Densitate continua conecteaza vecini cronologici numai pentru redare. Histogramele si metrologia pastreaza toate esantioanele originale. Un CSV Eye fara ordine temporala nu permite reconstruirea sigura a traseelor. Waveform-urile nu sunt asociate automat cu el."),
"continuous_softness":("Finete densitate / persistenta", "Vizualizare > Redare si fonturi. In Densitate continua, 0–3 ajusteaza netezirea vizuala: 0 pastreaza textura, 0,65 implicit, 1–1,5 mai cursiv. Valori mari estompeaza inclusiv detalii reale. Nu modifica masuratorile sau CSV-urile. Setarea este pastrata in sesiune si folosita la export. In Persistenta luminoasa regleaza netezirea existenta."),
"continuous_density":("Afisare fina (DDR / PCIe)", "Vizualizare > Claritate eye > Evidentiaza tranzitiile, sau Redare si fonturi > Densitate continua. Densitate continua interpoleaza distributiile dintre coloane, fara praguri de eliminare. Reduce pixelarea grilelor rare in timp. Nu reconstituie trase cronologice, nu creste rezolutia achizitiei si nu modifica masuratorile. Se aplica graficului activ si exportului; pentru comparatie foloseste Celule exacte."),
"channel_probability_preset":("Separare semnal / fundal (model)", "Model vizual pentru o grila eye/Population: ajusteaza patru benzi gaussiene si un fundal uniform pe coloanele de faza, ponderat cu Population. Estimeaza apartenenta punctelor la benzi; nu identifica sigur zgomotul fizic. Nu inlocuieste puncte cu curbe si nu modifica Population, EyeHeight, EyeWidth, jitter, masca sau BER. Presetul activeaza modelul numai pe canalul selectat, prag 25%, vizibilitate fundal 8%, largime benzi 4,5% si Calitate pentru articol. Original compara aceeasi densitate fara masca; Harta clasificarii arata ce estimeaza modelul. Datele nedeterminate raman vizibile."),
"channel_noise_action":("Fundal estimat", "Estompeaza reduce opacitatea punctelor cu apartenenta mica la benzile modelului. Ascunde le face transparente sub prag. Harta clasificarii: verde = apartenenta mare la benzi, rosu = fundal estimat, gri = model nedeterminat; nu este o harta BER. Original dezactiveaza masca fara a schimba expunerea sau reincarca datele. Celelalte canale au propriile setari."),
"channel_signal_threshold":("Prag semnal in model (%)", "Prag aplicat posteriorului modelului, nu procent de zgomot eliminat si nu incredere calibrata. Mai mare ascunde/estompeaza mai multe puncte. Daca tranzitiile se intrerup, scade pragul. Incepe cu 25%; verifica harta si compara Original. Ascunde are prag strict; Estompeaza foloseste o trecere progresiva in jurul pragului."),
"channel_noise_opacity":("Vizibilitate fundal (%)", "Numai pentru Estompeaza: 0% face fundalul estimat transparent; 100% il pastreaza complet. Presetul foloseste 8%. Modifica doar alpha, fara sa rescrie populatiile sau culorile punctelor. Pentru eliminare vizuala stricta alege Ascunde."),
"channel_model_band":("Largime benzi model (%)", "Limita latimii statistice a benzilor gaussiene, ca procent din domeniul ocupat al tensiunii; nu este sigma masurata a zgomotului. Mai mic selecteaza benzi mai inguste si poate ascunde jitter sau tranzitii reale. Mai mare pastreaza mai multa dispersie. Preset 4,5%. Aceasta setare reface modelul; pragul si opacitatea folosesc modelul deja calculat. Filtrarea reala a waveform-ului necesita o sursa cronologica identificata; aceasta functie opereaza numai pe histograma."),
"reset_display_button":("Reset vizualizare", "Reseteaza afisarea graficului activ si stilul canalelor sale: filtre oprite, opacitate 100%, grosime 1,25, linii continue, culori standard, referinte de afisare originale, scari automate, paleta turbo si fonturi standard. Nu sterge fisiere, canale, markere, zone sau masca si nu modifica UI, Vref, centrul de masurare, binning-ul ori offseturile de sincronizare. Celelalte grafice si preferintele de export sunt pastrate. Este diferit de Reset zoom, care modifica numai incadrarea."),
"clear_eye_64":('Evidentiaza tranzitiile','Vizualizare > Claritate eye. Presetul numit anterior tranzitii clare / imaginea 3. Se aplica direct pe orice CSV: redare continua, Spectrum osciloscop, calitate pentru articol, contrast 0,7, expunere 100%, toate cele cinci grupe de densitate vizibile. Pe waveform selecteaza intervalul central 64 ns; pe CSV eye foloseste intreaga diagrama. Dupa preset, redu vizibilitatea grupelor dorite cu sliderele. Nu modifica datele sau masuratorile.'),
"eye_band_controls":('Vizibilitate pe densitati','Cinci slidere independente per canal: densitate foarte mica, mica, medie, mare si maxima. 0% ascunde vizual, 100% pastreaza opacitatea de baza. Grupele urmaresc pozitia culorii in paleta dupa contrast si expunere, nu tensiunea sau identitatea unui esantion. Interpolarea graduala dintre grupe evita margini taiate. Gradientul si patratelele urmaresc paleta selectata. Densitatile rare pot fi tranzitii sau jitter reale, nu doar zgomot. Toate densitatile la 100% anuleaza estomparea fara schimbarea contrastului. Parametrii se salveaza in sesiune si se aplica la export; Celule exacte ii ocoleste. Masuratorile raman originale.'),
"display_settings_button":('Vizualizare — toate setarile de afisare','Un singur panou: Claritate eye; Canal si zgomot; Axe si suprapunere; Redare si fonturi. Claritate eye contine presetul Evidentiaza tranzitiile, gradientul paletei si cinci slidere de vizibilitate pe densitati. Fereastra extinsa foloseste acelasi panou ca bara laterala si il readuce la inchidere. Un singur scroll vertical. Clock-ul, PLL si UI raman in Sincronizare.'),
"eye_interpolation":('Interpolare masuratori eye','PCHIP interpoleaza local fara overshoot pentru crossing-uri, MinEyeHeight si timpii 20-80%. Nu filtreaza esantioanele, nu schimba grila afisata si nu recupereaza informatia lipsa din export. Liniara pastreaza modelul anterior. Metoda se salveaza per grafic; sesiunile vechi fara aceasta setare raman liniare.'),
"eye_auto_measure":('Referinte automate eye (crossing + centru)','Pe waveform original verificat, crossing amplitude este estimata din intersectia fazelor medii rising/falling, iar measurement point este centrul UI. Debifeaza pentru Vref si centru manuale. Nu modifica limitele axelor. Este un estimator NRZ propriu, nu algoritmul privat AEDT.'),
"table_font":('Font text tabel','Marimea textului tabelelor in pixeli; 0 preia fontul interfetei. Este independenta de fonturile axelor, legendei si markerilor si se salveaza pe grafic in sesiune.'),
"title_font":('Font titlu','Marimea titlului graficului in puncte. Se pastreaza pe grafic in sesiune; la export poti alege separat marimea finala in pixeli.'),
"legend_font":('Font legenda','Marimea legendei graficului in puncte. Fontul legendei exportate poate fi ales separat in pixeli.'),
"settings_search":('Cautare in setari','Cauta dupa denumirea controalelor in sectiunile pliabile. Exista un singur scroll; cautarea ramane fixa deasupra. Ctrl+K deschide cautarea graficului activ.'),
"mode":("Afisare: waveform sau eye", "Semnal in timp arata ordinea cronologica. Eye diagram pliaza un waveform pe UI sau afiseaza histograma importata. Un eye-grid nu poate fi reconstruit cronologic."),
"xunit":("Unitate X", "Schimba numai unitatea afisata pe axa temporala: s, ms, us, ns sau ps. Nu schimba unitatea sursei sau valorile interne."),
"yunit":("Unitate Y", "Afiseaza tensiunea in V sau mV. Datele interne raman in volti."),
"auto_view":("Incadreaza automat / scara X", "Incadreaza orizontal datele. Min/Max din editorul de axe, zoom-ul si pan dezactiveaza automat aceasta optiune si pastreaza intervalul ales la redesenare, schimbarea canalului sau import. Reset zoom / Home reactiveaza ambele axe; bifa Incadreaza automat reactiveaza numai X."),
"center":("Centru fereastra (ns)", "Centrul axei X in nanosecunde. Modificarea valorii activeaza scara X manuala. Intervalul este centru +/- 5 x timp/div."),
"tdiv":("Timp/div (ns)", "Durata unei diviziuni; sunt folosite 10 diviziuni pe latimea ferestrei. Un numar mai mic arata mai multe detalii. Nu schimba pasul temporal al sursei."),
"auto_y":("Scara Y automata", "Incadreaza vertical datele. Debifeaza pentru centru Y si tensiune/div manuale."),
"ycenter":("Centru Y (V)", "Centrul vertical in volti, chiar daca axa Y este afisata in mV. Modificarea valorii dezactiveaza scara Y automata."),
"vdiv":("Tensiune/div (V)", "Tensiunea pe o diviziune, cu 10 diviziuni in total. Intervalul este centru Y +/- 5 x tensiune/div."),
"binx":("Binning X", "Numarul maxim de celule temporale ale histogramei eye. Mai multe celule inseamna rezolutie mai fina, dar nu creeaza date noi. O grila discreta nu este supraesantionata artificial."),
"biny":("Binning Y", "Numarul maxim de celule de tensiune. Afecteaza deschiderea si estimarile din histograma; alege in functie de rezolutia capturii."),
"log_density":("Densitate logaritmica", "Comprima vizual raportul dintre populatiile mari si mici. Evidentiaza evenimente rare. Nu modifica populatiile sau calculele."),
"eye_overlay":("Suprapune alte diagrame eye", "Suprapune canalele bifate peste eye-ul selectat. Comparatie clara CH foloseste aceeasi reprezentare pentru toate canalele. Masuratorile raman pentru canalul selectat."),
"eye_colors":("Culori suprapunere eye", "Comparatie clara CH si Densitati colorate CH folosesc straturi transparente cu o culoare per canal si intensitate relativa. Nu se extrag si nu se leaga maxime ale densitatii: toate canalele pastreaza distributia completa, cu jitter si dispersie. Checkbox-ul Paleta densitate permite persistenta multicolora per canal. Densitati originale foloseste paleta originala; Celule exacte arata grilele si coordonatele originale. Sesiunile vechi cu Contururi CH sunt migrate la densitate continua."),
"channel_fine_eye":("Densitate continua / netezire vizuala", "Netezeste subpixel imaginea distributiei complete, pe grila nativa. Nu deseneaza linii dominante, nu elimina jitter-ul sau evenimentele rare din calcule si nu reconstruieste trase cronologice. Optiune separata per canal, salvata in sesiune. Celule exacte permite verificarea celulelor originale; imaginea netezita nu este folosita pentru masuratori sau masca."),
"channel_publication":("Calitate pentru articol (anti-pixelare)", "Optiune separata de filtrare si Finete imagine, individuala pe fiecare canal eye. Interpoleaza cubic densitatea din zona vizibila inainte de grosime, culoare si transparenta, la dimensiunea efectiva a ecranului sau a exportului. Urmareste zoom-ul fara a mari inutil intreaga grila. Finete 1x/2x/3x este ocolita cat timp aceasta optiune este activa; valoarea este pastrata pentru revenire. Nu adauga esantioane masurate si nu schimba coordonatele, masuratorile, BER sau masca. Bufferul temporar este limitat la 8,4 milioane pixeli per strat; exporturile foarte mari au aceasta limita a densitatii, dar textul si axele pot ramane vectoriale in PDF/SVG. Poate creste timpul de redare. Celule exacte ocoleste optiunea. Se salveaza in sesiune si functioneaza si fara Claritate eye. Pentru articol: activati Calitate pentru articol; alegeti in Export fundal alb, PNG 300-600 DPI cu suficiente dimensiuni in pixeli sau PDF/SVG pentru text si axe vectoriale. Mentionati interpolarea si filtrarea vizuala in articol; pentru validare folositi datele originale."),
"channel_rx_preset":("Aplica preset: RX cu zgomot", "Selectati RX si apasati butonul. Activeaza Trase selective, reducere vizuala 85%, prag 40, grosime 1,25 si Calitate pentru articol. Nu foloseste netezire gaussiana a populatiei: estimeaza suportul pe segmente de cinci coloane, in mai multe directii, folosind o medie fara cele doua extreme; selecteaza celule originale dupa acest suport. Celulele pastrate isi mentin populatia nativa, cele ascunse devin zero doar in copia de afisare. Nu deseneaza curbe, nu completeaza goluri si nu identifica sigur semnalul versus zgomot. Paleta foloseste expunere selectiva pentru a evita aspectul difuz. Interpolarea pentru articol se aplica ulterior. TX, axele, CSV-urile, EyeHeight, EyeWidth, BER si mastile raman originale. Debifati Claritate eye sau folositi Celule exacte pentru comparatie. Pot fi ascunse evenimente reale rare."),
"channel_cleanup_mode":("Mod claritate", "Trase selective pastreaza celule native dupa suportul directional al populatiei, fara amestecarea densitatilor sau construirea unor curbe. Este o selectie vizuala, nu clasificare certa semnal/zgomot. Fundal adaptiv estimeaza un prag din distributia densitatilor pe fiecare coloana, netezeste pragul in timp si atenueaza fundalul inainte de un contrast perceptual moderat. Este o euristica de afisare, nu masurare fizica a zgomotului. Contur curat netezeste dungile din histograma pe directia tensiunii si elimina un prag local de fundal inainte de paleta logaritmica. Transparenta progresiva pastreaza marginile line. Densitate filtrata este modul anterior, cu netezire slaba; ambele sunt doar afisare. Debifati Claritate eye pentru populatia originala, inclusiv evenimente reale rare."),
"channel_background":("Prag fundal (%)", "Procent din densitatea locala de referinta a fiecarei coloane, nu procent de tensiune si nu procent de esantioane eliminate. In Trase selective este percentila suportului directional: 40 este valoarea presetului, 50-60 ascunde mai multe celule; reduceti spre 20-30 pentru detalii rare. Nu reprezinta procent de tensiune, de zgomot fizic sau de esantioane eliminate. Celelalte semnificatii se aplica in Contur curat sau Fundal adaptiv; in Densitate filtrata controlul este dezactivat. In Fundal adaptiv este intensitatea separarii: 40 aplica 60% din pragul estimat; incercati 45-50 pentru mai mult fundal eliminat sau 30-35 pentru detalii slabe. Nu este procent de esantioane eliminate. In Contur curat cresteti de la 25 spre 35 pentru a ascunde mai mult fundal; reduceti spre 10 pentru detalii slabe. Poate ascunde jitter real; masuratorile si BER raman pe date originale."),
"channel_clean_preset":("Aplica preset: eye curat", "Activeaza Contur curat pe canalul selectat: netezire 85%, prag fundal 25%, finete 2x si grosime 0,60, pornind de la comparatia pe RX/TX PCIe. Nu modifica limitele axelor, culoarea, amplitudinea sau masuratorile. Daca era activ Celule exacte, trece la Fluent pentru a putea vedea filtrul. Ajustati separat RX si TX. Originalul se vede debifand Claritate eye."),
"channel_cleanup":("Claritate eye / reducere zgomot vizual", "Selectati RX sau TX in lista de canale, apoi bifati Claritate eye. Reducere vizuala (%) controleaza atenuarea populatiilor slabe si a punctelor izolate, iar Finete imagine ofera 1x, 2x sau 3x, limitat la 2,1 milioane pixeli per canal. Incepeti cu 50-60% si 2x. Debifati pentru imaginea originala. Este un filtru al imaginii: poate ascunde cozi reale de jitter, nu elimina fizic zgomotul si nu imbunatateste rezolutia instrumentului. Amplitudinea si axele nu sunt normalizate. Masuratorile, BER, masca si CSV-urile folosesc populatia originala. Celule exacte ocoleste filtrul. PNG/JPG pastreaza aspectul ales. Setarile sunt independente pe fiecare canal si salvate in sesiune. Populatia care atinge prima sau ultima linie a grilei produce avertisment de posibila taiere in sursa. Incadreaza tot adauga spatiu vizual; pentru date lipsa extindeti domeniul vertical la osciloscop si reexportati."),
"channel_cleanup_strength":("Reducere vizuala (%)", "Intensitatea filtrului cosmetic eye. 0 dezactiveaza netezirea, dar in Contur curat pragul de fundal ramane activ. Presetul eye curat foloseste 85%. Valori mai mari atenueaza mai mult densitatile slabe, inclusiv evenimente reale rare. Nu se foloseste pentru validarea jitter/BER."),
"channel_resolution":("Finete imagine", "Interpolare vizuala 1x/2x/3x, cu maximum 2,1 milioane pixeli per canal. Pastreaza coordonatele si amplitudinea sursei. Nu adauga esantioane masurate si nu mareste rezolutia fizica a capturii."),
"channel_eye_heatmap":("Paleta densitate / persistenta (jitter)", "Afiseaza canalul selectat in paleta din Aspect, implicit turbo (rosu/galben/albastru). Debifat foloseste culoarea CH. Ambele moduri pastreaza distributia si jitter-ul; checkbox-ul schimba culoarea, nu activeaza sau dezactiveaza jitter-ul. Bara 0..1 reprezinta intensitate relativa vizuala per canal, nu Population, BER sau jitter numeric."),
"all_density_button":("Ambele / bifate: paleta densitate", "Aplica paleta de densitate tuturor canalelor eye bifate plus canalului selectat, inclusiv simularea. Culorile urmeaza intensitatea relativa a datelor, nu sunt culori fizice sau o dovada directa a jitter-ului. Nu modifica valorile sau masuratorile."),
"all_ch_button":("Ambele / bifate: culori CH", "Revine la culorile artificiale distincte ale canalelor (de exemplu albastru si portocaliu), pastrand distributia completa. Culoarea uniforma nu inseamna jitter zero; variatiile densitatii sunt reprezentate prin intensitate si transparenta."),
"eye_start_zero_button":("Deplaseaza inceputul eye la 0", "Deplaseaza referinta X a intregii ferestre eye, fara decupare: -2..2 ns devine 0..4 ns. Aplica aceeasi translatie tuturor canalelor suprapuse si markerelor, pastrand intervalul, pasul axei si scara Y. Datele originale, offseturile semnalelor, EyeHeight, EyeWidth si BER nu sunt modificate. Deplasarea este per grafic si se aplica peste referintele existente, inclusiv centrarea eye. Se pastreaza in sesiune si la export PNG/JPG/PDF/SVG. Functia opereaza in unitatea curenta, inclusiv ns sau ps. Limitele manuale se deplaseaza impreuna cu datele; Incadreaza tot poate ulterior extinde fereastra la intregul domeniu al sursei. Anuleaza deplasarea referintei X revine la referinta de dinaintea acestei translatii."),
"eye_time_reset_button":("Anuleaza deplasarea referintei X", "Elimina numai translatia suplimentara aplicata prin Deplaseaza inceputul eye la 0. Deplaseaza si fereastra manuala inapoi, pastrand latimea si scara Y. Referintele de centrare, offseturile de sincronizare si datele originale raman la setarile proprii."),
"eye_zero_time":("Centru eye la 0 ps (numai afisare)", "Translateaza fiecare eye la propriul centru temporal zero. Foloseste centrul din metadate, altfel mijlocul ferestrei importate; la waveform pliat foloseste UI/2. Nu modifica timpii sursa, offseturile salvate, UI-ul sau analiza. Nu face recuperare de clock. Pentru aliniere manuala prin offset debifeaza aceasta optiune."),
"eye_zero_voltage":("Referinta Y la 0 V (mijlocul nivelurilor)", "Afiseaza fiecare canal fata de mijlocul nivelurilor sale P5/P95 ponderate cu Population. Scade numai aceasta componenta continua; nu multiplica tensiunea si nu egalizeaza amplitudinile. Diferentele peak-to-peak raman reale. Debifat arata tensiunile absolute. Eticheta axei indica referinta relativa; masuratorile, markerele din tabel si mastile raman in coordonatele originale."),
"comparison_button":("Comparatie: culori CH + centre la 0", "Activeaza suprapunerea, culori distincte, opacitate 70%, centru X la zero si mijlocul nivelurilor Y la zero. Activeaza netezirea pentru grilele eye fara trase cronologice salvate. Pastreaza amplitudinea fiecarui canal. Nu bifeaza automat alte canale; paleta persistentei se alege separat per canal."),
"align_eye_button":("Aliniaza centrele eye la canalul selectat", "Aplica numai un offset temporal canalelor eye bifate, astfel incat centrele ferestrelor lor sa coincida cu cel al canalului selectat. Foloseste centrul din metadate cand exista, altfel mijlocul ferestrei importate. Nu modifica UI, rate, amplitudini sau tensiuni. Canalele cu UI cunoscut diferit sunt omise si explicate in jurnal. Nu este recuperare de clock; verifica pozitia fronturilor dupa aliniere."),
"channel_role":("Tip semnal: Masurat / Simulat / Referinta", "Eticheta descriptiva afisata in lista si legenda. Nu schimba automat calculele, modelul timing sau canalul clock. Alege separat modelul din Legenda / caracteristici."),
"channel_opacity":("Opacitate / transparenta canal", "100% = complet vizibil; 0% = complet transparent. Regleaza separat fiecare canal pentru comparatii masurat versus simulat. Nu modifica datele sau masuratorile."),
"opacity_value":("Opacitate numerica (%)", "Aceeasi opacitate ca sliderul, introdusa numeric. Editarea cu rotita este blocata pentru a evita modificari accidentale."),
"channel_line":("Stil linie canal", "Continua, Intrerupta, Punctata sau Punct-linie. Se aplica waveform-ului si contururilor eye, nu schimba pixelii unei harti de densitate."),
"channel_color":("Culoare CH", "Alege culoarea canalului selectat. Se aplica identificatorului CH, waveform-ului, contururilor si densitatilor colorate CH."),
"marker_mode":("Adauga marker prin click", "Activeaza, apoi apasa pe grafic. Trage markerul pentru mutare; numele si coordonatele se pot edita in tabul Markere / delta. Ultimele doua markere dau delta timp si delta tensiune."),
"roi_mode":("Evidentiaza o zona prin drag / ROI", "Activeaza, apoi trage un dreptunghi pe grafic. Zona are nume, este pastrata in sesiune si poate aparea la export. Statisticile zonei sunt in Masuratori."),
"zone_name":("Nume zona", "Numele urmatoarei zone evidentiate prin drag. Alege nume diferite pentru a distinge statisticile zonelor."),
"clock":("Clock / referinta", "Alege un waveform cronologic de referinta. In eye, faza datelor este raportata si normalizata la intervalele clock. Fara clock extern se foloseste timpul modulo UI."),
"ui":("Unit interval UI (ps)", "Durata unui simbol NRZ in picosecunde. Exemplu: 2.5 Gbit/s inseamna UI = 400 ps. UI este configurat, nu detectat automat; seteaza-l corect inainte de eye sau jitter NRZ."),
"divisions":("UI pe perioada clock", "Cate intervale unitare incap intre doua fronturi crescatoare de clock. Exemplu: clock la jumatate din rata datelor -> 2 UI/perioada. Este necesar un intreg pozitiv."),
"clock_auto":("Prag clock automat (5/95%)", "Foloseste mijlocul dintre percentilele 5 si 95 ale tensiunii clock. Debifeaza pentru a introduce Prag clock manual."),
"clock_threshold":("Prag clock (V)", "Nivelul traversat crescator pentru detectarea fronturilor clock, folosit cand pragul automat este dezactivat."),
"offset":("Decalaj semnal ales (ps)", "Adauga un offset temporal numai canalului selectat. Nu rescrie fisierul sursa. Util pentru alinierea capturilor masurate si simulate."),
"align_button":("Aliniaza primul front la referinta", "Deplaseaza primul front crescator al canalului selectat peste primul front al referintei clock. Necesita doua waveform-uri; nu corecteaza diferenta de frecventa si nu este clock recovery."),
"vref":("Vref / prag date (V)", "Prag pentru fronturi, separarea nivelurilor 0/1 si masurarea latimii eye. O valoare in afara amplitudinii semnalului poate lasa timingul indisponibil."),
"eye_center":("Centru masurare eye (ps)", "Pozitia orizontala unde se masoara inaltimea eye si nivelurile logice. Uzual este UI/2 pentru un eye cu tranzitiile la margini."),
"occupancy":("Populatie minima ocupata", "Populatia minima a unei celule pentru a o considera ocupata la masurarea deschiderii eye. O valoare mare poate ignora evenimente rare; nu este o tinta BER."),
"preset":("Referinta masca / preset protocol", "Incarca geometria si contextul unei referinte. Citeste conditiile si sursa; un nume PCIe/DDR/Ethernet nu reprezinta o limita universala pentru toate punctele de test."),
"mask_enabled":("Afiseaza si verifica masca", "Deseneaza masca si calculeaza intersectiile observate. Fara intersectii intr-o captura finita nu inseamna certificare sau BER garantat."),
"shape":("Forma masca", "diamond = romb; rectangle = dreptunghi. O masca importata JSON poate contine poligoane personalizate."),
"mask_width":("Latime masca (ps)", "Dimensiunea orizontala completa a mastii, in picosecunde. Nu este semilatimea."),
"mask_height":("Inaltime masca (mV)", "Dimensiunea verticala completa a mastii, in milivolti. Nu este semiinaltimea."),
"mask_cx":("Centru masca X (ps)", "Pozitia orizontala a centrului mastii in picosecunde."),
"mask_cy":("Centru masca Y (V)", "Pozitia verticala a centrului mastii in volti. Atentie: inaltimea mastii foloseste mV, centrul Y foloseste V."),
"test_context":("Punct test / conditii", "Descriere pentru raport: punctul de masura, terminatie, amplitudine, egalizare, mod de test si alte conditii relevante."),
"render_style":("Redare: Trase fine / Fluent / Persistenta / Celule exacte", "Trase fine deseneaza o densitate de segmente liniare intre esantioanele consecutive din waveform, pe o imagine separata de 2048 x 768 pixeli. Evita fronturile formate din celule groase, fara overshoot de interpolare cubica. Necesita Population generat cu fisierele .population.json si .population.display.npz; daca lipsesc, afiseaza grila fara a inventa trase din populatii. Fluent interpoleaza culorile; Persistenta luminoasa adauga netezire cosmetica; Celule exacte arata grila fara netezire. Datele numerice si testele de masca folosesc populatiile originale, nu densitatea de trase."),
"smoothing":("Netezire persistenta (px)", "Latimea filtrarii cosmetice in pixeli de histograma. Folosita in Persistenta luminoasa. Nu imbunatateste rezolutia reala a capturii."),
"contrast":("Saturatie la percentila", "Stabileste plafonul vizual al paletei. Un plafon mai mic face vizibile distributiile slabe, dar satureaza populatiile mari. In Celule exacte se foloseste maximul complet."),
"ber_button":("Analiza BER / Bathtub / 3D", 'Configurarea automata este implicita: selecteaza canalul Eye diagram si tipul graficului, fara completarea manuala RJ/DJ. Ambele margini sunt in acelasi grafic. Aplicatia detecteaza pragul si fereastra; UI geometric este marcat ca estimat. Pentru RJ/DJ prefera waveform-ul original; daca exista numai Population, ajusteaza un model efectiv ponderat, nu pretinde separare TIE exacta. Densitatea tranzitiilor este 50% ca ipoteza NRZ aleator, nu rezultat masurat. Modul manual este optional. Ajutor BER / abrevieri sau F1 deschide definitii cu cautare pentru RJ, DJ, RMS, PDF, TIE si alti termeni. Erorile apar pe grafic, nu lasa un canvas gol. Export PNG/JSON si setari per canal. Tabul Masuratori / calitate arata masuratori native si diagnosticul ajustarii. Date observate + model automat poate afisa un model orientativ explicit nevalidat; nu schimba diagnosticul si nu confirma tinta. Numai date observate ascunde modelul. Zonele fara populatie si predictiile sub limita axei sunt marcate. Extrapolarea cozilor este conditionata de stabilitate si este afisata distinct; cand este sustinuta, calculeaza moment optim si deschidere la tinta numai in model.'),
"line_width":("Grosime semnal", "Grosimea canalului selectat, independenta de celelalte canale suprapuse. Selecteaza CH1 sau CH2 din lista, apoi regleaza grosimea. Pentru waveform este grosimea liniei; pentru eye modifica numai greutatea vizuala a densitatii. Celule exacte pastreaza grila originala. Datele, jitter-ul calculat, amplitudinea si scarile nu se modifica. Se salveaza separat pentru fiecare canal in sesiune si se pastreaza la export."),
"sample_points":("Arata esantioanele la zoom", "Deseneaza punctele originale cand fereastra randata contine maximum 5000 de puncte. Ajuta la evaluarea rezolutiei temporale."),
"title":("Titlu grafic", "Textul de titlu; numele canalului selectat este adaugat pe grafic."),
"xlabel":("Eticheta X", "Numele axei orizontale; unitatea selectata este adaugata automat."),
"ylabel":("Eticheta Y", "Numele axei verticale; unitatea selectata este adaugata automat."),
"xfont":("Font axa X", "Marimea textelor axei X, inclusiv valorile gradatiilor."),
"yfont":("Font axa Y", "Marimea textelor axei Y, inclusiv valorile gradatiilor."),
"mfont":("Font markere", "Marimea etichetelor markerelor si zonelor."),
"dpi":("Rezolutie export (DPI)", "Densitatea de export. Dimensiunile finale in pixeli, fundalul si calitatea sunt configurate in Export. Mai multi DPI nu creeaza esantioane noi."),
"cmap":("Paleta eye", "turbo, viridis, inferno, plasma sau cividis. Controleaza densitatea originala; in modul Densitati colorate CH se folosesc culorile canalelor."),
}


@dataclass(frozen=True)
class Article:
    title: str
    body: str
    category: str


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))


def build_articles():
    if language()=='en':
        from .english_help import articles
        return articles(Article,CONTROL_HELP)
    articles=[Article('Instalare, limba si istoric versiuni',
        'Porneste prin dublu click pe Start Signal Studio.command (macOS) sau Start Signal Studio.bat (Windows). '
        'Prima pornire pregateste automat .venv si dependentele din requirements-lock.txt; daca lipseste Python compatibil se descarca un Python 3.13 privat. '
        'Internetul este necesar pentru instalare. Pornirile ulterioare refolosesc mediul complet, fara reinstalari.\n\n'
        'Codul este in signalstudio/, documentatia in docs/, utilitarele in scripts/, exemplele in examples/ si testele in teste/. '
        'runtime/ contine loguri, runtime privat si backup-uri generate local. docs/INSTALL.md explica --check, --setup-only si --repair; nu copia .venv sau runtime intre sisteme.\n\n'
        'Rotita dintata Setari aplicatie deschide limba Romana / English, versiunea si documentatia. Schimbarea limbii este imediata si persistenta, '
        'independent de sesiune; nu modifica datele sau valorile interne ale optiunilor. In engleza, F1 include ghidul si definitiile in engleza.\n\n'
        'docs/CHANGELOG.md documenteaza versiunile si evolutia anterioara fara date sau versiuni inventate. docs/CONTRIBUTING.md descrie organizarea si verificarile. '
        'Pictograme: rotita = preferinte aplicatie, cursoare = setari grafic, axe = scari, panouri = aranjament, grila = tabele, patrate suprapuse = overlay, colturi = maximizare.',
        'Introducere'),
        Article('Memorie, cache si grafice ascunse',
        'Datele originale raman float64 si toate punctele sunt pastrate. Ponderile constante 1 folosesc un scalar broadcast, iar statisticile proceseaza blocuri cu temporare limitate. '
        'Sursele waveform verificate nu sunt pastrate artificial in viata de un cache dupa eliminarea ultimului canal.\n\n'
        'Panourile si taburile de analiza ascunse amana redesenarea pana la revenire. Salvarile de sesiuni si exporturile explicite actualizeaza graficele necesare pentru rezultate coerente; limitele manuale raman pastrate. '
        'Zoom-ul si fonturile reutilizeaza statisticile waveform; schimbarea datelor sau a parametrilor de masurare le recalculeaza. Selectia vizuala X foloseste intervale din captura cronologica, cu vecini la margini pentru continuitate.\n\n'
        'Pe WRITE, importul + statisticile au avut peak RSS aproximativ 704 MiB inainte si 251 MiB dupa optimizare, in procese separate. Nu este memoria totala a interfetei. '
        'Rapoartele sunt in teste/rezultate/performanta/; instalarea de la zero pe macOS si pornirea offline sunt verificate in teste/rezultate/pornire/.',
        'Performanta'),
        Article('Tabele: ascunde N/A, alege randuri si fonturi',
        'Fonturi si continut tabel este disponibil din pictograma tabel a graficului, sectiunea Aspect sau Setari tabel din caracteristicile complete. '
        'Ascunde valorile N/A este bifat implicit. Zero si False sunt valori valide. Debifeaza pentru a vedea si masuratorile indisponibile.\n\n'
        'Aleg eu randurile afisate permite selectia exacta prin Alege randurile. Lista are cautare, selectare/deselectare si include metadatele/ROI disponibile. '
        'Debifeaza selectia personalizata pentru toate randurile eligibile. Selectia goala afiseaza un tabel fara randuri. Filtrul nu sterge valorile din analiza.\n\n'
        'Alege separat fonturile X, Y, legenda si markeri (pt) si textul tabelului (px, 0 = automat UI), apoi Aplica. '
        'Etichetele lungi se pot imparti pe randuri. Configuratiile se pastreaza pe fiecare grafic la salvarea sesiunii. '
        'Exportul are propriile filtre si fonturi finale in pixeli, inclusiv X/Y separate; filtrul de pe ecran nu modifica automat selectia de export.',
        'Tabele'),
        Article('Diferente fata de Ansys: EyeHeight si MinEyeHeight',
        'Din 1.3.3, Interpolare masuratori eye permite PCHIP fara overshoot sau metoda Liniara. PCHIP este implicita pentru grafice noi cu waveform original verificat; sesiunile vechi pastreaza modelul anterior. '
        'Nivelurile si zgomotul raman calculate din esantioanele originale, iar crossing-urile si punctele de masurare folosesc modelul ales. Este o estimare din datele exportate, nu o reconstructie a datelor interne Ansys.\n\n'
        'Din 1.3.2, modul Eye pune primele cele 13 nume Ansys, in aceeasi ordine: EyeLevelZero, EyeLevelOne, EyeAmplitude, EyeHeight, EyeSignalToNoise, EyeOpeningFactor, EyeWidth, EyeJitterP2P, EyeJitterRMS, EyeRiseTime, EyeFallTime, MinEyeWidth, MinEyeHeight. '
        'Valorile celor 13 randuri folosesc explicit unitatile axelor (implicit V/ns), cu sase zecimale, pentru comparatie directa; nu se schimba datele SI. Din Fonturi si continut tabel, presetul Ansys: cele 13 caracteristici eye selecteaza exact aceste randuri, inclusiv N/A; apasa Aplica.\n\n'
        'La importul normal, originalul din metadatele Population este cautat si verificat in fundal: toate celulele trebuie reconstruite identic. Daca trece verificarea, masuratorile folosesc waveform-ul original, nu bin-urile, iar graficul pastreaza grila Population. '
        'Pastreaza originalul la calea din metadate sau langa CSV/folderul lui. Daca lipseste ori nu corespunde, se pastreaza estimarile histogramei si se afiseaza motivul. '
        'Cu waveform verificat, MinEyeHeight se interpoleaza la centrul fiecarui UI, iar jitterul si MinEyeWidth folosesc crossing-urile originale. Nivelurile folosesc toate UI-urile, nu doar paritatea selectata de o grila de doua UI. '
        'Referinte automate eye poate fi debifat pentru Vref/centru manuale; sesiunile vechi fara acest comutator isi pastreaza referintele manuale.\n\n'
        'Compara mai intai aceeasi caracteristica. In Signal Studio, Eye height/width observat sunt goluri intre celulele ocupate ale histogramei, la centru/Vref. '
        'Sunt aproximatii ale deschiderilor minime, limitate de binning. Din 1.3.1, nivelurile, zgomotul si inaltimea 3-sigma folosesc fereastra centrala 40-60% UI, cu bin-urile partiale ponderate proportional. Cu UI lipsa se foloseste o estimare punctuala, precizata in Metoda statistica eye.\n\n'
        'Verifica UI, unitatile, centrul, Vref, pragul de ocupare, start/end offset si optiunile automate ale raportului Ansys. '
        'Jitterul si width 3-sigma folosesc crossing-urile la Vref, inclusiv pentru doua UI. Daca dispersia centrelor celulelor este sub jumatate de bin X, se afiseaza N/A si motivul in Precizie temporala eye: este o protectie conservatoare Signal Studio, nu o regula Ansys. Netezirea nu recupereaza coordonatele pierdute. Suma Population egala cu numarul esantioanelor confirma numararea, '
        'dar nu pastreaza pozitia exacta a fiecarui esantion in bin sau cronologia. Pastreaza waveform-ul original.\n\n'
        'Eye opening factor = (Amplitudine-Sigma0-Sigma1)/Amplitudine, separat de deschiderea observata/amplitudine. Eye rise/fall 20-80% necesita waveform cronologic; nu se confunda cu 10-90%. Ansys rafineaza intern crossing amplitude/time; documentatia nu publica detaliile algoritmului si ale benzii orizontale. Valorile din Population sunt estimari, nu echivalenta verificata cu AEDT. Referinta: https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm. Din 1.2.1 marginile grilelor uniforme sunt reconstruite din centre cu jumatate de pas; masuratorile nu mai restrang artificial extinderea grilei. '
        'Nu se aplica factori de corectie pentru a forta potrivirea rezultatelor. EyeJitterP2P pe waveform foloseste prag exact (banda zero); Ansys foloseste o banda orizontala interna. Diferenta nu este declarata rezolvata integral. Pentru audit nativ: in AEDT, Add All Eye Measurements, apoi Tools > Run Script > scripts/export_aedt_eye_reference.py. Acesta exporta Legend si proprietatile disponibile intr-un folder nou langa proiect, fara simulare sau modificarea rapoartelor. Scriptul nu a fost executat pe AEDT Windows in acest mediu.',
        'Masuratori'),
        Article('Decupeaza un ochi / interval X',
        'Selecteaza eye-grid-ul si apasa Vizualizare > Decupeaza un ochi / interval X. Detectarea propune o repetitie geometrica; limitele originale X se pot introduce manual in ns. '
        'Perioada geometrica nu este UI fizic confirmat. Verifica unitatile si UI-ul masurarii/simularii.\n\n'
        'Salveaza o copie CSV separata. Sunt pastrate coloanele selectate, nivelurile de tensiune si Population. Centrarea la zero doar translateaza timpul. '
        'Raportul .eye-window.json contine limitele, populatia selectata/exclusa si SHA256; pastreaza-l langa CSV pentru reimport. UI-ul de analiza nu se schimba automat. '
        'Deschide rezultatul si incadreaza graficul izoleaza noul eye; la import manual intr-un grafic cu zoom existent, apasa Home pentru incadrare.\n\n'
        'Decuparea unei histograme nu scurteaza durata capturii si nu elimina jitterul sau zgomotul acumulat. Pentru alt interval de achizitie sau clock recovery sunt necesare waveform-ul cronologic si relatia corecta date/clock.',
        'Eye / comparatie'),
        Article('Aspect: teme, fonturi, grila si cautare',
        'Setari aplicatie ofera Albastru original, Alb si Negru, fundal separat pentru grafic, familie/marime font UI, pictograme si controale compacte. '
        'Preset-urile Compact / Confort / Prezentare sunt puncte de plecare. Preferintele sunt globale si persistente; Reseteaza aspectul readuce valorile implicite.\n\n'
        'Panoul de setari foloseste un singur scroll si sectiuni pliabile. Cautarea este fixa deasupra; Ctrl+K o activeaza pentru graficul selectat. '
        'Extinde/Restrange controleaza sectiunile; golirea cautarii restaureaza starea lor anterioara. Click dreapta pe grafic ofera Reset zoom, numai X/Y, scari si export.\n\n'
        'Tip grila: completa, numai principala, cruce la zero sau fara grila. Intensitatea nu schimba datele. In editorul de scari, preset-urile de pas sunt in ns/V, '
        'inclusiv 0.1, 0.25, 0.5 si 1; 0 inseamna automat. Pasul schimba gradatiile, nu reesantioneaza sursa. Titlul si legenda au fonturi proprii in Aspect, salvate in sesiune.',
        'Aspect'),
        Article("Export Ansys integral direct din Signal Studio", "Pregatirea fara pierderi este integrata in tabul Export Ansys integral. Nu este necesar sa pornesti utilitarul separat. "
        "1. Importa eye-ul masurat, selecteaza canalul in grafic si apasa Ansys in bara principala. Alternativ deschide tabul si alege Canal incarcat sau Foloseste canalul activ din grafic. "
        "Poti alege direct si fisierul original. Sunt acceptate eye-grid LeCroy si Time_s,Voltage_V,Population; waveform-urile nu sunt pliate automat.\n\n"
        "2. Alege un folder rezultat nou si apasa Pregateste pachetul integral. Operatia ruleaza in fundal. "
        "Sunt pastrate toate celulele, inclusiv zero; se verifica individual coordonatele si Population cu aritmetica zecimala exacta. "
        "Exportul foloseste fisierul selectat integral, nu imaginea sau valorile filtrate pentru desen. Zoom-ul, offsetul canalului si referintele zero nu sunt aplicate exportului. "
        "Pentru captura completa, alege fisierul original, nu o conversie redusa anterior.\n\n"
        "3. Dupa Gata, apasa Deschide pachetul. Acesta include eye_integral.tab, copia byte cu byte a sursei, manifestul, verificarea si scripturile AEDT. "
        "Copiaza INTREGUL folder pe Windows. In Ansys Electronics Desktop 2026 alege Tools > Run Script > IMPORTA_INTEGRAL_LINK.py. "
        "Nu rula scriptul de import in Signal Studio sau ca program Python obisnuit: el foloseste API-ul Ansys. Nu necesita Python extern pentru aceasta rulare din AEDT. "
        "LINK poate amana citirea, nu reduce datele si nu garanteaza eliminarea unui crash la postprocesare.\n\n"
        "4. Verifica solutia importata din Analysis, apoi creeaza raportul grilei: X=Time_s, Y=Voltage_V, Z=Population. "
        "Detaliile sunt in GHID_IMPORT.txt din pachet. Grila eye nu contine ordinea temporala necesara reconstruirii unui waveform. "
        "Salveaza sesiunea pastreaza sursa si destinatia acestui tab; nu reincepe automat generarea si nu suprascrie foldere existente. "
        "Signal Studio contine propriul backend aedt_lossless; folderul utilitarului separat nu este o dependenta.","Export Ansys integral"),
        Article("Suprapunere continua, jitter, persistenta si referinta zero", "1. Importa ambele semnale, bifeaza canalele de suprapus si alege graficul. "
        "2. In Vizualizare apasa Comparatie: culori CH + centre la 0. Canalele folosesc aceleasi axe, cu opacitate 70% si culori distincte. "
        "Centrul eye este afisat la 0 ps, iar tensiunea la mijlocul nivelurilor este afisata ca 0 V. Poti debifa separat cele doua referinte pentru coordonate absolute. "
        "Mijlocul nivelurilor este (P5+P95)/2, ponderat cu Population. Fiecare canal pastreaza amplitudinea sa; nu se face scalare verticala.\n\n"
        "3. Selecteaza masurarea si bifeaza Densitate continua / netezire vizuala pentru o imagine mai fina a distributiei COMPLETE, cu jitter si dispersie vizibile. "
        "Metoda veche care lega maxime de densitate a fost eliminata; nu se mai genereaza linii artificiale sau trase fragmentate. "
        "4. Pentru rosu/galben/albastru bifeaza Paleta densitate / persistenta (jitter) pe canalul selectat. Poti seta independent si simularea. "
        "Debifat revine la culoarea CH; jitter-ul este prezent in ambele moduri. In suprapunere, culorile CH ajuta identificarea surselor; pentru persistenta multicolora detaliata poti folosi doua grafice separate.\n\n"
        "Masuratorile numerice, masca, populatiile, timpii si tensiunile sursei raman originale. Netezirea nu creeaza esantioane noi. "
        "Markerele si zonele se deseneaza in referinta curenta, dar se salveaza in coordonate originale; tabelul markerelor arata coordonatele originale. "
        "Celule exacte revine la grilele si pozitiile originale, fara netezire sau referinte zero. "
        "Salveaza sesiunea pastreaza separat netezirea/paleta per canal si cele doua referinte per grafic. Scari comune copiaza referinta X sau Y impreuna cu axa aleasa.","Comparare grafice"),
        Article("Scari comune: copiaza X/Y intre grafice; Min, Max, Pas", "Pentru a compara doua semnale, foloseste 2 coloane sau 2 randuri si panouri de dimensiuni egale. "
        "Apasa pictograma de setari din antetul graficului destinatie sau Vizualizare > Scari comune / Min, Max, Pas. "
        "Alege graficul sursa G1/G2/G3, bifeaza Timp X si/sau Tensiune Y, apoi Preia scara vizibila, inclusiv zoom-ul si Aplica. "
        "Sunt copiate limitele efectiv vizibile si pasul gradatiilor, chiar daca sursa a fost marita prin zoom. "
        "Preia si unitatile de afisare copiaza etichetele ps/ns sau mV/V; conversia pastreaza aceleasi intervale fizice. "
        "Axa necopiata isi pastreaza vederea. Copierea nu creeaza o legatura permanenta: schimbarile ulterioare se aplica separat.\n\n"
        "Butoanele Preia doar X, Preia doar Y si Preia X + Y selecteaza explicit axele. Preia si configuratia analizei eye este optional: "
        "X include UI, centru eye, binning X si clock; Y include Vref, binning Y si prag de ocupare; X+Y include si modelul analizei. "
        "Doar Y nu schimba UI, chiar daca optiunea Preia si UI este bifata. Mastile, datele si offseturile nu sunt copiate de aceste comenzi.\n\n"
        "Manual: Minim/Maxim X sunt in ns, Minim/Maxim Y in V, indiferent de unitatile graficului. Editarea limitelor dezactiveaza incadrarea automata pentru axa respectiva. "
        "Pas gradatii stabileste distanta dintre liniile principale ale grilei; 0 foloseste pas automat. Nu este pasul de esantionare si nu modifica datele. "
        "Minimul trebuie sa fie mai mic decat maximul; sunt acceptate cel mult 250 de intervale de grila. La zoom-out extrem grila revine temporar la un pas automat. "
        "Exemplu: X=-1.25 ... 3.75 ns, pas 0.5 ns; Y=-1.6 ... 1.8 V, pas 0.2 V, daca vrei sa cuprinzi ambele surse. "
        "O scara copiata poate taia semnalul destinatie daca acesta depaseste limitele sursei; alege limite comune suficient de largi.\n\n"
        "Preia si UI este separat si debifat initial. UI schimba plierea waveform-ului si analiza eye, nu doar aspectul. "
        "Un Population cu UI de generare cunoscut necesita regenerare din waveform pentru alt UI. La un eye-grid fara metadate, UI poate configura analiza, "
        "dar nu repliaza coordonatele deja importate. "
        "Copierea X/Y nu modifica amplitudini, esantioane sau offseturi si nu sincronizeaza automat fronturile. "
        "Pentru alinierea fronturilor foloseste separat offsetul canalului si setarile UI/clock. "
        "Salveaza sesiune pastreaza scara si pasii; Reset zoom / Home reactiveaza incadrarea si pasul automat.","Comparare grafice"),
        Article("Creare Population: WRITE.csv -> eye-grid", "Tabul separat Creare Population transforma un waveform cronologic cu timp si tensiune intr-un CSV Time_s,Voltage_V,Population. "
        "Nu este necesara o coloana Population in sursa. Pentru tutorialul complet, de la exportul Ansys pana la reimport si Trase fine, "
        "cauta walkthrough population in Ajutor; sectiunea WALKTHROUGH COMPLET include toate etapele si exemplul WRITE cu UI=2500 ps.\n\n"
        "1. Alege WRITE.csv sau Foloseste sursa graficului activ. Confirma canalul si unitatile sursa; pentru Time [us], unitatea auto citeste microsecundele. "
        "Setari manuale permite maparea timpului, tensiunii, separatorului si multiplicatorilor.\n"
        "2. Calculator UI accepta direct 2.5e-9 cu unitatea s, sau 2.5 ns ori 2500 ps. Apasa Converteste si aplica UI. "
        "Valoarea este obligatorie si nu este ghicita automat din fisier.\n"
        "Fereastra eye permite 1 UI sau 2 UI (implicit 2). La UI=2500 ps, doua UI acopera 5 ns, fara schimbarea ratei bitilor. "
        "Aranjamentul implicit Automat — un ochi central foloseste timp negativ in stanga: la 2 UI si UI=2500 ps, axa este -1.25 ... +3.75 ns, "
        "cu deschiderea centrala la 1.25 ns si portiuni vecine la margini. La 1 UI, fereastra este simetrica in jurul lui zero. "
        "De la zero pastreaza aranjamentul vechi, cu doua ochiuri complete la 2 UI.\n"
        "Centreaza automat eye-ul dupa fronturi estimeaza faza tranzitiilor; daca acestea sunt concentrate, le plaseaza la marginile UI "
        "pentru ca deschiderea eye sa nu fie taiata de marginea ferestrei. Daca estimarea nu este sigura, ramane originea manuala si apare o explicatie.\n"
        "3. Origine faza / offset aplica faza = (timp - origine) modulo UI. Ignora inceputul capturii elimina durata specificata in ns, masurata de la primul esantion.\n"
        "4. Alege celulele X si Y, implicit 256 x 256. Limiteaza X la esantioanele reale / UI poate reduce automat X pentru un export AEYEPROBE cu pas uniform. "
        "Include celulele cu populatie zero pastreaza grila completa; debifata exporta numai celulele ocupate.\n"
        "5. Verifica destinatia, implicit NUME_eye_population.csv, si apasa Creeaza Population. Generarea ruleaza in fundal.\n"
        "6. Deschide eye-ul generat importa rezultatul in analiza, cu UI-ul folosit la creare.\n\n"
        "Population este numarul intreg de esantioane observate in celula, nu o valoare 1 adaugata fiecarui rand sursa. "
        "Programul verifica suma Population = numarul esantioanelor utilizate. Sunt agregate toate esantioanele ramase din captura, inclusiv la fereastra 2 UI; "
        "populatia nu este dublata pentru desen. Deschide eye-ul generat foloseste fereastra completa pe axele aflate in mod automat. Limitele manuale sunt pastrate; Home / Reset zoom reactiveaza incadrarea completa. "
        "Timpul si tensiunea din CSV reprezinta centrele celulelor, "
        "in secunde si volti; amplitudinea nu este normalizata. Nu se adauga esantioane prin interpolare si nu se separa RJ/DJ. "
        "Rezultatul este o histograma a capturii, nu un export statistic nativ Ansys si nu o probabilitate BER. "
        "Sursa ramane intacta. UI-ul corect este necesar chiar daca fisierul final are Population. "
        "Langa CSV este creat un fisier .population.json cu UI, axa timpului si aranjamentul. La reimport acestea sunt aplicate automat; "
        "Se creeaza si .population.display.npz pentru Trase fine: o imagine de densitate din segmente liniare intre esantioanele consecutive, "
        "separata de populatiile CSV. Pastreaza toate cele trei fisiere impreuna daca le muti; waveform-ul original nu mai este necesar pentru afisare. "
        "Daca imaginea lipseste sau este modificata, se afiseaza grila originala. Metadatele sunt legate de continutul CSV si sunt ignorate daca acesta a fost schimbat. "
        "Centrarea pe timp nu recentreaza tensiunea: axa Y foloseste valorile fizice din date. "
        "Salveaza sesiunea pastreaza si setarile acestui tab; generarea nu reporneste automat la deschidere.","Creare Population"),
        Article("Spatiu de lucru: 1, 2 sau 3 grafice independente", "Bara de sus permite 1 grafic, 2 coloane, 2 randuri, 3 coloane, 3 randuri sau 1 + 2. "
        "Fiecare panou G1/G2/G3 are propriul canal, mod Timp/Eye, UI, Vref, referinta clock, masca, markere, zoom, opacitate si tabel. "
        "Apasa intr-un grafic sau pe G1/G2/G3 pentru a-l activa. Setarile din panoul lateral urmaresc graficul activ.\n\n"
        "Canalele importate apar in toate cele trei selectoare. Datele numerice pot fi partajate in memorie, dar setarile de afisare si masuratorile sunt separate. "
        "Redenumirea si stergerea unui canal se propaga intre grafice.\n\n"
        "Manerul cu sageti din antet se poate trage peste alt panou pentru a schimba pozitiile. "
        "Separatoarele dintre grafice si dintre grafic/tabel se trag pentru redimensionare. "
        "Pictograma de maximizare din antet afiseaza numai acel grafic; apasa din nou sau Esc pentru revenire.\n\n"
        "Salveaza pastreaza toate cele trei configuratii, pozitiile, dimensiunile, zoomul si setarile convertorului. "
        "Deschide accepta si sesiunile mai vechi cu un singur grafic.","Spatiu de lucru"),
        Article("Inchide si redeschide grafice: 3 -> 2 -> 1", "X din antet inchide numai panoul respectiv. Din trei grafice ramai cu doua, apoi cu unul. "
                "Programul pastreaza cel putin un panou deschis. Configuratia, canalul, markerele si tabelul panoului inchis raman in memorie si in sesiune. "
                "Meniul Panouri > Arata / redeschide G1/G2/G3 il adauga din nou in aranjament. "
                "Alegerea unui preset cu trei grafice redeschide panourile necesare. "
                "Setarile 2 coloane si 2 randuri sunt disponibile direct in lista de aranjamente. "
                "Sterge din lista canalelor este o alta comanda: elimina canalul din catalogul tuturor graficelor.","Spatiu de lucru"),
        Article("Ansys AEYEPROBE: vad niveluri de tensiune, nu eye", "Un CSV cu Time [us] si AEYEPROBE(...) [V] poate contine waveform cronologic, nu o histograma eye deja pliata. "
                "In WRITE.csv verificat local, timpul creste continuu, iar tensiunea este absoluta; nivelurile logice nu sunt recentrate automat la zero.\n\n"
                "La import alege Ansys Eye (din waveform) si introdu UI pentru eye in ps, exact ca in raportul Ansys. "
                "Interpretarea este sugerata pentru antetele AEYEPROBE; UI nu este detectat automat. Alegerea eye simpla este pentru o grila deja pliata. "
                "Cu UI nepotrivit fronturile se suprapun gresit si pot ramane vizibile mai ales benzi/niveluri. "
                "UI si Vref se pot corecta si dupa import, in Sincronizare, cu afisarea Eye selectata.\n\n"
                "Time [us] se converteste in secunde la citire, iar tensiunile [V] se pastreaza. "
                "Cititorul numeric dedicat evita construirea a milioane de randuri de text in memorie. "
                "La esantionare uniforma, binning-ul temporal al unui eye fara clock extern este limitat la numarul de esantioane/UI, "
                "pentru a evita golurile artificiale dintre fazele esantionate. Rezolutia fizica nu este imbunatatita prin netezire.\n\n"
                "Referinta Ansys pentru UI si offset: https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v242/en/Subsystems/HFSS/Content/Circuit/2DandCircuitEyeDiagramPlot.htm", "Import Ansys"),
        Article("Tabele pe grafice si caracteristici complete", "Fiecare grafic are un tabel propriu cu valori si unitati. Tabelul nu descrie celelalte canale suprapuse: masuratorile sunt pentru canalul principal selectat in antet. "
        "Trage separatorul dintre desen si tabel pentru a mari zona dorita. Butonul global Tabele ascunde/arata toate tabelele.\n\n"
        "Pictograma raport/document din antetul unui grafic deschide caracteristicile complete, cautarea, modelele timing, editorul de markere si jurnalul acelui grafic. "
        "Graficul activ este indicat in titlul panoului Setari si in bara de stare. Raport salveaza rapoartele celor trei grafice; Export salveaza graficul activ.","Spatiu de lucru"),
        Article("Suprapunere in fiecare grila", "Pictograma semnal din antetul fiecarui panou activeaza Suprapune canalele bifate. "
        "Dezactivata: se deseneaza numai canalul principal. Activata in Timp: waveform-urile bifate sunt suprapuse. "
        "Activata in Eye: se folosesc contururile sau densitatile alese in Culori suprapunere eye. "
        "Setarile sunt independente intre G1/G2/G3. Opacitatea si culoarea se regleaza din panoul Setari al graficului activ.","Spatiu de lucru"),
        Article("Doar grafice, Setari si redimensionare", "Setari ascunde sau arata panoul lateral, lasand mai mult loc graficelor. "
        "Panoul poate fi tras de bara de titlu in dreapta sau lasat flotant. Tabele controleaza separat tabelele compacte.\n\n"
        "Doar grafice sau F11 ascunde simultan setarile si tabelele. Apasa din nou F11 sau Esc pentru revenire la vizibilitatea anterioara. "
        "Bara compacta de sus si selectoarele canalelor raman accesibile. Maximizarea unui singur panou este separata de modul Doar grafice.","Spatiu de lucru"),
        Article("Convertor Ansys integrat", "Tabul Convertor Ansys este in aceeasi aplicatie. Nu deschide un program Tk separat.\n\n"
        "1. Alege un CSV sau Foloseste sursa graficului activ. Se foloseste sursa originala si maparea coloanelor, fara zoomul, markerii sau decalajele graficului.\n"
        "2. Alege presetul: Automat, PCIe, DDR / RAM, Ethernet, USB sau Manual. Presetul sugereaza canalul doar cand alegerea este neambigua.\n"
        "3. Verifica structura, separatorul, coloanele, unitatile si multiplicatorii din Setari manuale. Populatie poate fi none pentru waveform.\n"
        "4. Numarul de puncte este calculat in fundal. Alege Complet sau o limita, inclusiv Personalizat. Reducerea necesita populatii reale de eye-grid si pastreaza suma lor.\n"
        "5. Verifica destinatia si apasa Converteste pentru Ansys. Sursa nu este suprascrisa. Numarul final poate fi sub limita; celulele cu populatie zero pot fi omise.\n"
        "6. Deschide rezultatul in analiza il importa ca un canal nou, disponibil in toate graficele.\n\n"
        "Numararea si conversia ruleaza in fundal; poti reveni la analiza. Lista de canale se actualizeaza si cand schimbi separatorul. "
        "Un waveform fara populatie nu este grupat artificial ca eye-grid. "
        "Importul Ansys este descris in ghidul complet din ajutor.","Convertor Ansys"),
        Article("Pornire rapida", "1. Importa CSV si confirma coloanele si unitatile sursa.\n"
        "2. Selecteaza un canal CH din lista. Bifele aleg canalele suprapuse.\n"
        "3. Alege Semnal in timp sau Eye diagram. Pentru eye seteaza UI si Vref.\n"
        "4. Compara canalele prin culoare, linie, opacitate si decalaj.\n"
        "5. Citeste Legenda / caracteristici si alege modelul timing corect.\n"
        "6. Exporta graficul, raportul JSON sau salveaza sesiunea.\n\n"
        "F1: ajutor pentru controlul selectat. Rotita peste meniuri deruleaza, fara editarea valorilor. "
        "Rotita peste grafic face zoom; Home / Reset zoom incadreaza tot. "
        "Trage separatorul dintre grafic si caracteristici pentru a mari panoul dorit.","Introducere"),
        Article("Cum caut in ajutor", "Scrie unul sau mai multe cuvinte: jitter RMS, export transparent, prag clock, UI, sincronizare, masca. "
                "Cautarea ignora diacriticele si diferenta dintre litere mari/mici. Toate cuvintele trebuie sa fie prezente in articol. "
                "Selecteaza un rezultat din stanga. Sterge cautarea pentru cuprinsul complet. "
                "Ctrl+F sau Command+F selecteaza cautarea. Esc inchide ajutorul. "
                "Salveaza ghid TXT exporta ghidul si definitiile intr-un document text.","Introducere"),
        Article("Model timing: General, Clock periodic, Date NRZ", "General / fara model: masuratori generale si intervale intre fronturi. Pentru date NRZ, intervalele variabile pot fi siruri de mai multi biti.\n\n"
                "Clock / periodic: calculeaza TIE fata de o grila ajustata liniar pe fronturile crescatoare. Se elimina offsetul si deriva liniara; nu este PLL/CDR si nu este TIE fata de clock-ul extern.\n\n"
                "Date NRZ (UI configurat): seteaza UI si Vref in Sincronizare. Jitterul de faza foloseste fronturi crescatoare si descrescatoare modulo UI; cu referinta externa faza este normalizata la intervalele clock. Nu este TIE neimpachetat.\n\n"
                "Tipul Masurat / Simulat / Referinta este o eticheta separata si nu selecteaza modelul timing. "
                "Un eye-grid importat nu are ordine temporala; valorile cronologice sunt N/A. RJ/DJ/TJ la BER nu sunt extrapolate.","Masuratori"),
        Article("Bara graficului: pictograme si navigare", "Home / Reset zoom: incadreaza toate datele pe X si Y.\n"
                "Inapoi / Inainte: revine intre vederile din istoricul zoomului.\n"
                "Deplasare (pan): activeaza si trage graficul pentru deplasarea axelor.\n"
                "Zoom dreptunghiular: activeaza si trage peste zona dorita.\n"
                "Configurare subplot / axe: comenzile Matplotlib pentru organizarea graficului.\n"
                "Salvare rapida: dialogul standard Matplotlib. Pentru fundal, pixeli, DPI, JPEG si straturi, "
                "foloseste butonul Export din partea de sus a aplicatiei.\n"
                "Dezactiveaza pan/zoom pentru a adauga sau muta markere. "
                "Caracteristicile sunt calculate pe sursa integrala, independent de zoom.","Navigare"),
        Article("Export: fiecare setare", "Format: PNG fara pierderi, JPEG comprimat, SVG/PDF cu axe si trase vectoriale; densitatea ramane imagine.\n"
                "Fundal: alb, negru, ca pe ecran sau transparent cu text inchis/deschis. JPEG necesita fundal opac.\n"
                "Dimensiuni: HD, Full HD, 4K, dimensiunea graficului sau Personalizat. Latime/inaltime stabilesc pixelii PNG/JPEG.\n"
                "DPI: densitatea fizica; la pixeli fixi schimba dimensiunea fizica si marimea relativa a textelor.\n"
                "Calitate JPEG: 1-100; 95 este implicit.\n"
                "Scara fonturilor: 25-300%, numai pentru export.\n"
                "Fonturi separate: axe/gradatii, titlu, legenda, markeri si tabele, in pixeli finali; 0 = automat. Scara procentuala se aplica fonturilor automate. "
                "Text mare foloseste 2560 x 1440, Publicatie 4K foloseste 3840 x 2160. Previzualizare permite incadrare si 50/100/200%, fara alegerea unui fisier.\n"
                "Include in export: legenda CH, markere, zone, masca si grila pot fi ascunse separat.\n"
                "Raport curat: grafic + legenda externa + tabele activeaza panourile separate. Legenda canalelor apare in dreapta, "
                "caracteristicile canalului selectat sub ea, iar tabelul markerilor sub grafic. Fiecare panou poate fi bifat separat.\n"
                "Caracteristici: Valori esentiale sau Valori detaliate. Pentru eye: UI, eye height/width, amplitudine, jitter si niveluri; "
                "pentru waveform: tensiuni, RMS, frecventa, jitter de perioada si timpi de front. Valorile sunt calculate pe datele originale, "
                "independent de zoom; N/A inseamna indisponibil. Nu reprezinta automat o certificare de conformitate.\n"
                "Aleg eu caracteristicile: deschide Alege caracteristici, cauta in lista si bifeaza randurile dorite. Ascunde valorile N/A este optional. "
                "Personalizeaza textul legendei alege CH, nume, rol, redare si opacitate; Alege canalele din legenda modifica numai identificarea, nu semnalele desenate. "
                "Latime panou dreapta regleaza spatiul pentru tabel intre 22 si 50%.\n"
                "Markeri X / Y: numele si coordonatele in unitatile axelor exportate, inclusiv referinta zero. Bifa Markere controleaza "
                "desenul pe grafic; Tabel markeri controleaza separat lista de dedesubt.\n"
                "Latimea si inaltimea includ graficul si panourile. Recomandat Full HD/4K. Daca textele nu incap, mareste inaltimea "
                "sau redu scara fonturilor; markerii nu sunt omisi pe ascuns. Panourile si setarile sunt pastrate in sesiune.\n"
                "Alege fisierul: deschide destinatia; extensia trebuie sa corespunda formatului.\n"
                "Aspectul din aplicatie este restaurat dupa salvare.","Export"),
        Article("Depanare: N/A, eye gol, suprapunere, zoom", "N/A: model timing neales, lipsa fronturilor, prea putine date sau informatie indisponibila in eye-grid. Citeste definitia randului.\n"
                "Eye gol/incorect: verifica unitatile SURSA, interpretarea waveform/eye, UI, Vref si centrul masurarii.\n"
                "Un canal acopera altul: bifeaza canalele, activeaza suprapunerea eye si coboara opacitatea la 40-60%.\n"
                "Nu revii din zoom: apasa Home sau Reset zoom; se reactiveaza scara automata pe ambele axe.\n"
                "Nu se aliniaza: eye-grid nu are ordine temporala; pentru aliniere sunt necesare doua waveform-uri si un prag traversat.\n"
                "Fara intersectii nu certifica standardul: verifica punctul de test si suportul datelor.\n"
                "Fisiere mutate: sesiunea contine cai catre surse, nu copiile datelor.\n"
                "Valori care se schimbau la scroll: rotita peste controale este blocata intentionat; foloseste tastatura, sagetile sau sliderul.","Depanare")]
    guide=ROOT/"docs"/"GHID_SIGNAL_STUDIO.txt"
    if guide.exists():
        lines=guide.read_text(encoding="utf-8").splitlines();sections=[];start=0;title="Ghid general"
        for i in range(len(lines)-1):
            if lines[i].strip() and re.fullmatch(r"[-=]{3,}",lines[i+1].strip()):
                if i>start and "\n".join(lines[start:i]).strip():sections.append(Article(title,"\n".join(lines[start:i]).strip(),"Ghid complet"))
                title=lines[i].strip();start=i+2
        if start<len(lines):sections.append(Article(title,"\n".join(lines[start:]).strip(),"Ghid complet"))
        articles.extend(sections)
    articles.extend(Article(title,body,"Controale si setari") for title,body in CONTROL_HELP.values())
    for group,rows in GROUPS.items():
        articles.extend(Article(label,definition+"\n\nGrup: "+group+
            "\nGasesti valoarea in Legenda / caracteristici. N/A indica o masuratoare indisponibila; "
            "pentru detalii cauta model timing sau sectiunea de masuratori din ghid.","Dictionar masuratori")
            for _,label,definition in rows)
    return articles


def search_articles(articles,query):
    tokens=normalize(query).split()
    scored=[]
    for i,article in enumerate(articles):
        title=normalize(article.title);text=title+" "+normalize(article.body)+" "+normalize(article.category)
        if all(token in text for token in tokens):
            score=sum(4 if token in title else 1 for token in tokens)
            scored.append((-score,i,article))
    return [(i,a) for _,i,a in sorted(scored)]


def guide_text():
    return ("SIGNAL STUDIO — HELP AND REFERENCE\n" if language()=='en' else "SIGNAL STUDIO — AJUTOR SI REFERINTA COMPLETA\n")+"="*48+"\n\n"+"\n\n".join(
        f"{a.category} / {a.title}\n{'-'*len(a.title)}\n{a.body}" for a in build_articles())


def attach_control_help(studio):
    for attr,(title,body) in CONTROL_HELP.items():
        widget=getattr(studio,attr,None)
        if widget is not None:
            widget.setProperty("help_query",title);widget.setProperty("help_description",body)
            widget.setToolTip(title+"\n\n"+body+"\n\nF1: deschide ajutorul.")
            widget.setWhatsThis(body)
    studio.characteristics.model.setProperty("help_query","Model timing")
    tree=studio.characteristics.tree
    tree.itemSelectionChanged.connect(lambda:tree.setProperty("help_query",tree.currentItem().text(0) if tree.currentItem() else ""))


class HelpCenter(Q.QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle("Signal Studio — Ajutor");self.resize(1080,760)
        screen=QtGui.QGuiApplication.primaryScreen()
        if screen:
            available=screen.availableGeometry()
            self.resize(min(1080,available.width()-40),min(760,available.height()-60))
        self.articles=build_articles()
        outer=Q.QVBoxLayout(self);outer.setContentsMargins(20,20,20,16);outer.setSpacing(12)
        heading=Q.QLabel("Ajutor & ghid de utilizare");heading.setObjectName("brandTitle");outer.addWidget(heading)
        sub=Q.QLabel("Controale explicate, definitii si pasi de lucru • disponibil local, fara internet")
        sub.setObjectName("muted");sub.setWordWrap(True);outer.addWidget(sub)
        self.search=Q.QLineEdit();self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Cauta in tot ghidul: jitter, UI, export transparent, clock...")
        self.search.addAction(icon("search"),Q.QLineEdit.LeadingPosition);outer.addWidget(self.search)
        split=Q.QSplitter();outer.addWidget(split,1)
        self.results=Q.QListWidget();self.results.setWordWrap(True);split.addWidget(self.results)
        self.browser=Q.QTextBrowser();self.browser.setOpenExternalLinks(True);split.addWidget(self.browser)
        self.style_help()
        split.setSizes([320,740])
        bottom=Q.QHBoxLayout();outer.addLayout(bottom)
        self.count=Q.QLabel();self.count.setObjectName("muted");bottom.addWidget(self.count,1)
        save=Q.QPushButton("Salveaza ghid TXT");save.setIcon(icon("export"));save.clicked.connect(self.save_guide);bottom.addWidget(save)
        close=Q.QPushButton("Inchide");close.clicked.connect(self.close);bottom.addWidget(close)
        self.search.textChanged.connect(self.update_results)
        self.results.currentItemChanged.connect(self.show_article)
        self.find_shortcut=QtGui.QShortcut(QtGui.QKeySequence.Find,self)
        self.find_shortcut.activated.connect(self.focus_search)
        self.update_results()
        install_localization().changed.connect(self.reload_language)
        install_appearance().changed.connect(self.update_results)

    def style_help(self):
        p=palette();size=install_appearance().values.font_px+2
        self.browser.document().setDefaultStyleSheet(f"body {{color:{p['text']};font-size:{size}px;}} h1 {{color:{p['accent']};font-size:{size*1.6:g}px;}} p {{line-height:1.5;}} a {{color:{p['accent']};}}")

    def reload_language(self,*_):
        self.articles=build_articles();self.search.clear();self.update_results()

    def focus_search(self):
        self.search.setFocus();self.search.selectAll()

    def update_results(self):
        self.style_help()
        previous=self.results.currentItem()
        previous=previous.data(QtCore.Qt.UserRole) if previous else None
        matches=search_articles(self.articles,self.search.text())
        self.results.blockSignals(True);self.results.clear();current=0
        for row,(i,article) in enumerate(matches):
            item=Q.QListWidgetItem(article.title+"\n"+article.category)
            item.setData(QtCore.Qt.UserRole,i);item.setToolTip(article.title)
            self.results.addItem(item)
            if i==previous:current=row
        self.results.blockSignals(False)
        self.count.setText(f"{len(matches)} articole" if not self.search.text().strip() else f"{len(matches)} rezultate")
        if matches:self.results.setCurrentRow(current)
        else:self.browser.setHtml('<h1>No results</h1><p>Try UI, jitter, export, clock or mask.</p>' if language()=='en' else "<h1>Niciun rezultat</h1><p>Incearca mai putine cuvinte sau termeni precum UI, jitter, export, clock ori masca.</p>")

    def show_article(self,item,*_):
        if item is None:return
        article=self.articles[item.data(QtCore.Qt.UserRole)]
        paragraphs=[]
        for part in article.body.split("\n\n"):
            escaped=html.escape(part).replace("\n","<br>")
            escaped=re.sub(r"(https?://[^\s<]+)",r'<a href="\1">\1</a>',escaped)
            paragraphs.append("<p>"+escaped+"</p>")
        self.browser.setHtml("<body><p>"+html.escape(article.category)+"</p><h1>"+html.escape(article.title)+"</h1>"+"".join(paragraphs)+"</body>")
        self.browser.verticalScrollBar().setValue(0)

    def open_topic(self,topic=""):
        self.search.setText(tr(topic))
        if language()=='en' and not self.results.count():self.search.clear()
        if self.results.count():self.results.setCurrentRow(0)
        self.show();self.raise_();self.activateWindow();self.focus_search()

    def save_guide(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Salveaza ghidul","GHID_INTERFATA_SIGNAL_STUDIO.txt","Text (*.txt)")
        if not path:return
        try:Path(path).write_text(guide_text(),encoding="utf-8")
        except OSError as exc:Q.QMessageBox.warning(self,"Salvarea ghidului",str(exc))
