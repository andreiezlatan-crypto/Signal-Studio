# Version history / Istoric versiuni

## 1.22.11 — 2026-12-04

### S-parameter, suprapunere și stabilitate

- Suprapunerea canalelor S-parameter funcționează pentru magnitudine, fază, Real / Imaginare, Smith Chart și Timp (IFFT), păstrând stilul și culoarea fiecărui canal.
- Legenda folosește acum numele canalului ales de utilizator, inclusiv la S11/S21, suprapuneri și modurile Smith Chart/IFFT.
- Adăugată protecție pentru crash-ul nativ macOS Qt/CoreGraphics la actualizarea cursorului în grafice.
- Extinse testele și verificările pentru personalizarea și stabilitatea graficelor S-parameter.

## 1.22.10 — 2026-11-24

### S-parameter și stabilitate

- Importul S-parameter este mai robust pentru fișiere mari și păstrează setările de afișare la redeschidere.
- Graficul S-parameter folosește eșantionare sigură pentru zoom și actualizări mai fluide ale curbelor.
- Au fost consolidate personalizarea axelor, marcajelor, legendei și exportului pentru comparații.
- Au fost incluse corecții de performanță și teste pentru detecția importurilor.

## În pregătire — modificări locale, nepublicate

- PySide6, Qt și shiboken actualizate împreună de la 6.11.1 la 6.11.3. Qt 6.11.1 putea provoca un crash nativ la setarea cursorului pe macOS 27; corecția Qt este inclusă în versiunile ulterioare. Launcherul detectează versiunea blocată nouă și actualizează mediul local la următoarea pornire.
- Importul Touchstone/CSV S-parameter rulează în fundal, cu indicator de progres, păstrează graficul anterior cât timp citește fișierul și raportează erorile fără a bloca interfața. Bufferul de numere Touchstone folosește memorie contiguă, iar opțiunile graficului S-parameter se restaurează între porniri.
- Fișierele S-parameter recente se redeschid dintr-un meniu dedicat, cu ultima locație de fișier reținută și listă editabilă. Curbele mari sunt reduse numai pentru desenare prin păstrarea extremelor locale; eșantioanele folosite la analiză și markere rămân complete.
- Importul S-parameter afișează progresul citirii și poate fi anulat; anularea păstrează graficul deja încărcat și reactivează comenzile fără a adăuga fișierul la lista de recente.
- La zoom și redimensionare, desenarea recalculează eșantioanele vizibile din setul complet. Detaliile de frecvență reapar în fereastra mărită, iar sweep-urile descendente își păstrează ordinea.
- Interacțiunile S-parameter sunt grupate într-un singur redraw după schimbări rapide de controale, iar actualizarea curbei în timpul pan/zoom este limitată la ritmul interfeței. Ordinea axei de frecvență este verificată o singură dată per fișier. Recalculările repetate ale înălțimii meniului de setări sunt, de asemenea, reunite într-un singur pas de layout.
- Preseturi de prezentare pentru grafic și comparație: grafic și axe, legendă fixă, bară de culori sau detalii complete. Titlul, legenda, bara de culori și notele de procesare pot fi activate separat.
- Legenda comparației păstrează o poziție explicită și poate fi fixată în colțul ales. Legendele eye cu simboluri proxy sunt copiate din legenda efectivă a sursei.
- Notele despre densitate, persistență și maparea temporală artificială pot fi ascunse din figură fără schimbarea datelor; explicația comparației păstrează contextul transformării.
- Exportul comparației folosește același dialog ca exportul individual: dimensiuni, DPI, fonturi separate, fundal, PNG/JPEG/PDF/SVG, previzualizare, legendă personalizată și panouri externe pentru ambele surse.
- Fără publicare, versiune nouă sau build automat în acest lot de modificări.

## 1.22.9 — 2026-11-17

### Acces vizibil la Ajutor

- Buton Ajutor cu text și pictogramă lângă Setări aplicație, în antetul taburilor. Accesul nu mai depinde de spațiul disponibil la capătul barei principale de instrumente.
- Aceeași acțiune este disponibilă în Instrumente → Ajutor. Scurtătura F1 și ajutorul contextual rămân disponibile.

## 1.22.8 — 2026-11-17

### Mapare temporală artificială după un grafic de referință

- În Instrumente → Măsurat vs. simulat, selectorul Axa X permite A pe axa B (artificial) și B pe axa A (artificial), pentru eye diagram și waveform cu setările din aplicație păstrate.
- Intervalul vizibil al graficului transformat este întins/comprimat și aliniat exact la începutul și sfârșitul referinței. Ambele grafice folosesc unitatea temporală, limitele și pasul axei de referință, în afișare separată sau suprapusă.
- Factorul de scalare și caracterul artificial sunt indicate în figură și explicație, inclusiv în export. Eșantioanele originale, amplitudinile și UI-ul folosit la analiză rămân neschimbate; RMSE pe timp fizic și modul Diferență nu sunt oferite pentru această transformare vizuală.
- Pentru a aplica axa simulatului la măsurat: selectați măsuratul ca A, simulatul ca B, păstrați setările din aplicație și alegeți A pe axa B (artificial). Timp real revine la coordonatele originale.

## 1.22.7 — 2026-11-17

### Comparație eye cu lățime vizuală comună

- Selector Axa X (eye) în Instrumente → Măsurat vs. simulat, cu setările graficelor păstrate: Timp real, UI sau Fereastră (%). Comparație separată sau suprapusă fără repliere sau modificarea datelor și amplitudinilor.
- Fereastră (%) afișează fiecare interval vizibil de la 0 la 100%, la aceeași lățime, chiar dacă duratele și începuturile diferă. Duratele fizice apar pe axe și în explicație, inclusiv la export; axa procentuală nu reprezintă aceeași durată fizică.
- UI folosește durata UI configurată pentru fiecare sursă și o indică explicit pe grafice. Pentru rezultate corecte în UI, durata trebuie configurată corect în fiecare grafic sursă. Modul Timp real rămâne implicit.

## 1.22.6 — 2026-11-16

### Pornire, import și stabilitate

- Detectarea tipului de CSV citește un antet limitat, fără încărcarea întregului waveform ca S-parametri. Eliminată această citire completă din selecția de fișiere și din detectarea înaintea importului; fișierele waveform sunt respinse imediat de cititorul S-parameter. CSV-urile S-parameter sunt parcurse într-un buffer numeric, fără păstrarea tuturor liniilor și rândurilor text în memorie.
- Încărcarea scipy.signal pentru PLL și corelații este amânată până la utilizare. Eliminat un import nefolosit al aceleiași biblioteci. Algoritmii, eșantioanele și precizia datelor rămân aceleași.
- Stilurile identice sunt reutilizate, iar controalele deja stilizate nu mai declanșează reaplicarea globală a aspectului numai pentru că sunt afișate din nou. Fontul interfeței pornește de la fontul sistemului.
- Cache Matplotlib într-un director local stabil al utilizatorului. Loguri pentru etapele pornirii, excepții Python și urme de erori fatale, plus Instrumente → Deschide logurile aplicației. Erorile de import sunt înregistrate; lipsa memoriei primește un mesaj explicit.
- Măsurători locale separate pentru detectarea CSV și pornirea din surse; acestea nu sunt prezentate drept măsurători native ale installerului Windows. Build-urile native exportă timpii de pornire în verificarea smoke-test.
- Verificarea importurilor amânate folosește inițializarea reală a aplicației și un cache Matplotlib temporar gol. Timeout de 180 s pentru prima încărcare pe runner-ele CI, cu urme ale stivei dacă importul se blochează; verificarea că scipy.signal rămâne neîncărcat este păstrată.

## 1.22.5 — 2026-11-16

### Afișarea opțională a istoricului la pornire

- Bifă Nu mai afișa automat la pornire în fereastra Ce este nou / Istoric versiuni. Alegerea se salvează imediat și se aplică și versiunilor viitoare.
- Istoricul poate fi deschis oricând din Instrumente → Istoric versiuni; debifarea opțiunii reactivează afișarea automată pentru versiunile nevizualizate. Verificarea și notificările de actualizare au în continuare setările lor separate.

## 1.22.4 — 2026-11-16

### Pictograma aplicației pe Windows și macOS

- Pictogramă Signal Studio proprie, cu sursă SVG și exporturi PNG 1024 px, ICO cu rezoluții multiple pentru Windows și ICNS pentru macOS.
- Pictograma este configurată în executabilul Windows, installer și scurtăturile Start/Desktop, precum și în bundle-ul macOS, inclusiv varianta bootstrap. Aplicația Qt și fereastra principală folosesc aceeași resursă.
- Identificator AppUserModelID stabil, comun procesului Windows și scurtăturilor instalate, pentru asocierea corectă în taskbar.
- Verificarea installerelor include prezența resurselor de pictogramă. Aspectul în Explorer, Finder și Dock trebuie confirmat pe aplicațiile construite și instalate pe sistemele țintă.
- Corectate importurile testelor de autentificare pentru comanda de discovery folosită în GitHub Actions; verificările pot fi rulate atât separat pe `teste/actualizari`, cât și în suita completă.

## 1.22.3 — 2026-11-16

### Păstrarea autentificării la verificarea actualizărilor

- Tokenurile reînnoite sunt păstrate în memorie înainte de salvarea în Keychain / Windows Credential Manager. O eroare de salvare nu mai abandonează perechea nouă de tokenuri și nu blochează verificarea sau descărcarea; contul rămâne disponibil în sesiunea curentă, cu avertizare și reîncercarea salvării la verificarea următoare.
- Autentificarea restaurată este păstrată și când verificarea release-ului eșuează. Verifică acum nu șterge credentialele și nu pornește o nouă autorizare cu cod.
- Acțiunea explicită de ieșire din cont are un handler separat, fără suprascrierea metodei Qt QObject.disconnect. Mesajele pentru HTTP 401, 403 și 404 disting autentificarea refuzată de permisiuni sau lipsa unui release.
- Verificări GUI cu apăsări repetate pe Verifică, erori de rețea, refresh cu salvare eșuată și restaurarea contului. Pipeline-ul Windows include și citirea/scrierea unui record OAuth de test în Credential Manager; verificarea nativă Windows este separată de rulările locale macOS.

## 1.22.2 — 2026-11-16

### Identificarea versiunii active

- Versiunea aplicației este afișată în titlul ferestrei principale, de exemplu Signal Studio 1.22.2, pentru a confirma imediat versiunea pornită după o actualizare.
- Notele acestei versiuni sunt disponibile în Istoric versiuni și în release-ul GitHub.

## 1.22.1 — 2026-11-16

### Conectivitate GitHub și certificate HTTPS

- Corectată pornirea din surse pe macOS când Python nu găsește certificatele CA implicite. Conexiunile GitHub încarcă suplimentar bundle-ul CA al mediului pip; installerul folosește bundle-ul inclus. Sunt păstrate certificatele implicite ale sistemului, verificarea lanțului și a numelui serverului.
- Mesajele disting DNS, certificate TLS, timeout și acces de rețea blocat, în locul mesajului generic despre lipsa Internetului. Erorile nu afișează tokenuri sau text brut de la proxy.
- Buton Diagnostic conexiune în fereastra de actualizări: verifică separat github.com și api.github.com și arată numărul certificatelor CA încărcate, fără autentificare sau acces la credentialele utilizatorului.

## 1.22.0 — 2026-11-16

### Conectare GitHub pentru actualizări private

- Buton Conectează-te cu GitHub: afișează un cod scurt și deschide browserul pentru autorizarea contului invitat. Utilizatorii nu mai trebuie să creeze și să copieze manual un token personal.
- GitHub App cu Contents read-only, instalată pe repository-ul selectat. Device Flow nu include client secret sau chei private în aplicație. Proprietarul configurează o singură dată Client ID-ul public; fără acesta, interfața afișează cerința de configurare.
- Autentificarea și tokenul de refresh sunt păstrate opțional în Keychain / Windows Credential Manager. Tokenurile expirabile se reînnoiesc înainte de verificarea și descărcarea actualizărilor.
- Copiere cod, redeschidere browser, anulare, reîncercare și afișarea contului conectat. Contul și accesul la repository sunt verificate înaintea adoptării autentificării. Tokenul personal rămâne disponibil în secțiunea Avansat.
- Testele transportului și interfeței folosesc răspunsuri simulate și nu accesează credentialele reale. Autorizarea reală și release-urile private necesită verificare cu înregistrarea GitHub App finalizată.

## 1.21.0 — 2026-11-16

### Comparație cu setările din aplicație

- Măsurat vs. simulat preia implicit afișarea configurată a semnalelor: UI/perioadă, clock/PLL extern, persistență, interval vizibil, deplasări temporale, centrare, unități, paletă, intensitate, grosime, fonturi, markeri și zone. Graficele selectate sunt reutilizate fără reimportul fișierelor sau o nouă pliere cu UI-ul comun al dialogului.
- Se pot alege grafice G1/G2 configurate separat sau canale pregătite pe rând în același grafic. Setările suplimentare de analiză și redare se păstrează per canal și în sesiune.
- Separat păstrează intervalele individuale; Scări comune după graficul A aplică explicit limite comune. Suprapus încadrează ferestrele configurate; Aliniază începutul ferestrelor translatează numai afișarea lui B, fără întinderea perioadei sau normalizarea amplitudinii.
- Preia din nou setările actualizează comparația după modificări în grafice. Debifarea Păstrează setările din aplicație oferă comparația anterioară pe sursele brute.
- Corectat istoricul cu căutare în verificările de interfață, pentru a nu depinde de poziția unei versiuni în listă.

## 1.20.0 — 2026-11-16

### Funcții noi

- Installer desktop Windows pentru utilizatorul curent, cu scurtături și dezinstalare, și aplicație macOS în DMG. Build-urile native includ Python și bibliotecile; nu necesită Python instalat separat.
- Verificare GitHub Releases în fundal și setări pentru notificare, descărcare automată sau instalare la următoarea pornire. Installerul este verificat SHA-256 și este ales după sistem și arhitectură.
- Release-uri private pentru conturile invitate: autentificare individuală, păstrare opțională în Keychain / Windows Credential Manager și descărcare prin API-ul GitHub. Nu se distribuie un token comun în installer și nu se schimbă vizibilitatea repository-ului.
- Istoric integrat cu căutare, bazat pe toate versiunile deja documentate. La prima deschidere a unei versiuni apare Ce este nou; după un salt de versiuni sunt disponibile și schimbările intermediare.
- Export și instalare păstrează sesiunile/datele separat de aplicație. Instalarea update-ului salvează recuperarea sesiunii încărcate înainte de închidere; macOS păstrează copia aplicației precedente.
- Workflow GitHub Actions: build și verificări native Windows/macOS ARM64/Intel, apoi publicarea unui release complet cu note și checksum-uri. O versiune deja publicată nu se suprascrie.

### Corecții și limite de distribuție

- Corectată verificarea descărcărilor private din pipeline: datele de test includ installerul platformei evaluate, cu verificări explicite pentru Windows x64, macOS Intel și Apple Silicon.
- Setările nu mai trimit utilizatorul la un fișier Markdown extern pentru istoricul versiunilor.
- Versiunile vechi păstrează descrierile și datele deja documentate; nu sunt prezentate retroactiv drept release-uri GitHub publicate.
- La lipsa conexiunii, aplicația continuă să funcționeze. Rularea din surse permite verificare/descărcare; instalarea automată necesită distribuția desktop instalată.
- Publicarea release-ului, semnarea/notarizarea și rezultatele verificărilor native sunt evidențe separate de implementarea workflow-ului. Pachetul macOS bootstrap opțional necesită Internet la prima pornire și este etichetat separat de build-ul nativ autonom.

## 1.19.0 — 2026-11-16

- Masurat vs. simulat include canalele eye Population, anterior excluse din lista. Suprapus si Separat folosesc aceleasi scari X/Y si tensiunile originale, cu Vpp pentru fiecare canal. Intensitatea relativa de desen nu normalizeaza tensiunea. Diferenta numerica/RMSE de waveform nu este aplicata histogramelor 2D.
- Waveform poate fi comparat ca eye cu un UI explicit si referinta ideala, semnalate in fereastra; histogramele importate nu sunt repliate sau rescalate. Export PNG/PDF/SVG si exportul in lot accepta ochii suprapusi/separati.
- Etichetele X/Y introduse in setari sunt respectate si cand referinta temporala eye este deplasata sau nivelurile sunt centrate. Nu mai sunt inlocuite cu Timp cu referinta deplasata / Tensiune fata de mijlocul nivelurilor. Deplasarile si metadatele raman intacte.

## 1.18.1 — 2026-10-30

- Claritate eye: bifa Afiseaza nota despre estompare ascunde sau afiseaza textul Vizibilitate pe densitati modificata | masuratori complete. Se aplica si exportului, se salveaza per grafic in sesiune. Nu modifica estomparea sau masuratorile.

## 1.18.0 — 2026-10-30

- Tab separat Claritate eye in panoul unic Vizualizare. Presetul imaginea 3 se numeste acum Evidentiaza tranzitiile; continua sa functioneze pe waveform si CSV eye.
- Cinci slidere 0–100% de vizibilitate per canal, asociate intensitatii culorilor: densitate foarte mica, mica, medie, mare, maxima. Gradientul si mostrele urmaresc paleta activa.
- Estompare prin alpha dupa maparea densitatii, cu trecere graduala intre grupe. Nu schimba RGB-ul punctelor, datele, referinta de expunere sau masuratorile; aceeasi metoda la suprapunere CH si export. Intensitatea nu este o clasificare certa a zgomotului.
- Toate densitatile la 100% anuleaza estomparea. Presetul si Reset vizualizare readuc grupele la 100%. Sesiunile vechi sunt neutre implicit, iar Celule exacte ocoleste reglajele.
- Metadate si sesiuni includ cele cinci valori. Interpolarea pe exporturi mari foloseste temporare limitate. Verificari de continuitate, neutralitate, date/masuratori/cache, independenta canalelor, sesiuni si export PNG/PDF.

## 1.17.1 — 2026-10-30

- Preset: tranzitii clare (imaginea 3) este disponibil si pentru CSV eye importat direct. Nu mai ramane dezactivat pentru histograme si nu cere alte fisiere.
- Stil comun: Densitate continua, Spectrum osciloscop, calitate pentru articol, gamma 0,7, expunere 100%, prag 2%, tranzitii slabe pastrate, finete 0,65, saturatie 99,5%, opacitate 100%. Filtrele vechi si selectiile directionale sunt oprite.
- Waveform: interval central 64 ns. Histograma eye: se afiseaza intreaga diagrama, fara selectie temporala fictiva. Diferenta este explicata langa preset.
- Datele, masuratorile, UI, clock-ul si stilurile individuale ale celorlalte canale sunt pastrate. Verificat prin importul direct al RXEye CSV original si al unui waveform CSV, plus salvare/restaurare.

## 1.17.0 — 2026-10-30

- Buton Ca in imaginea 3 — 64 ns: fereastra centrala 64 ns, ambele tranzitii, Spectrum osciloscop si aceleasi reglaje de intensitate ca RX_persistenta_comparatie.png. Pastreaza clock-ul, PLL si UI.
- Controalele existente Canal selectat, Vizualizare si Aspect sunt reunite intr-un singur panou Vizualizare cu paginile Canal si zgomot, Axe si suprapunere, Redare si fonturi. Fereastra extinsa foloseste exact aceleasi widgeturi, fara copii si fara controale ramase in sectiuni separate.
- Cautarea selecteaza pagina potrivita. Un singur scroll vertical; inchiderea ferestrei readuce panoul in bara laterala fara pierderea setarilor.
- Persistenta 0 revine la captura intreaga. Durata ramane indicata pe grafic/export; masuratorile folosesc intreaga captura.

## 1.16.0 — 2026-10-30

- Ochi complet — persistenta 256 ns: revine la toate directiile, foloseste intervalul central fix si pastreaza clock-ul, PLL, UI si fazele originale. Nu este selectie a celui mai deschis ochi si nu elimina zgomotul din intreaga achizitie.
- Persistenta desen (ns; 0 = toata captura) si Pozitia ferestrei (%) sunt reglabile per canal. 0 arata intervalul complet; 0% pozitie incepe la debut, 100% termina la final. O durata mai mare decat captura arata tot.
- Intervalul de desen este selectat printr-o masca de perechi cronologice, fara legarea punctelor peste goluri. Expunerea este relativa vederii. Graficul include explicit durata vizibila si faptul ca masuratorile folosesc captura intreaga; exportul pastreaza aceasta nota.
- Masuratorile, referinta externa si fisierele originale raman neschimbate la alegerea persistentei. Evenimentele din afara intervalului nu sunt desenate in aceasta vedere, dar raman in date si calcule. Ochiul mai deschis al intervalului nu descrie intreaga achizitie.
- Configuratie salvata in sesiune, resetata de Reset vizualizare; Celule exacte si Semnal in timp o ignora. Actiunea Afiseaza toata captura revine imediat la persistenta 0.
- Verificari pe RX real: ambele directii afisate impreuna, valori numerice si C2/PLL/UI identice cu captura intreaga, restaurarea sesiunii si export PNG/PDF. Experimentele cu 2 UI si izodensitati nu au fost introduse ca remediu.

## 1.15.0 — 2026-10-30

- Tranzitii eye (waveform): Toate tranzitiile, Doar 1→0 sau Doar 0→1, independent per canal. Vederea directionala rasterizeaza numai perechile cronologice din directia aleasa, la faza lor originala fata de C2/PLL. Nu aliniaza fronturile intre ele si nu construieste traiectorii dintr-o histograma.
- Identificare vizuala pe baza crossing-urilor la mijlocul nivelurilor 5/95%, vecinatate temporala de cel mult 0,45 UI, panta reala a perechii si intersectie cu corpul tranzitiei 10–90%. Este o selectie de segmente, nu decodare de biti sau separare certa semnal/zgomot.
- Rasterizatorul accepta o masca de perechi; nu compacteaza punctele si nu leaga esantioane peste segmentele excluse. Cache-ul pastreaza grila completa si cel mult o selectie directionala per canal.
- Masuratorile, histogramele numerice, PLL, UI si esantioanele raman complete/neschimbate la schimbarea acestei vederi. Se pastreaza scarile complete, iar legenda si nota identifica selectia vizuala. Intensitatea culorilor este relativa vederii selectate.
- Setare salvata in sesiune si resetata de Reset vizualizare. Celule exacte si waveform-ul in timp nu folosesc selectia; pentru un CSV eye fara waveform cronologic controlul este indisponibil.
- RX real: 10.056 crossing-uri descrescatoare si 10.056 crescatoare detectate la circa 23,833 mV; 132.784 perechi descendente selectate cu configuratia C2/PLL din exemplu. Rezultatele de masurare ale intregii surse sunt identice intre vederea completa si cea directionala.

## 1.14.0 — 2026-10-30

- Recuperare clock extern: Fronturi externe (fara PLL) sau PLL extern ordin II (Type II). Model liniarizat H(s)=(2*zeta*wn*s+wn²)/(s²+2*zeta*wn*s+wn²), discretizare biliniara pe grila ciclurilor C2. Foloseste numai C2, nu deriva faza din C1.
- Parametri custom fn (frecventa naturala in MHz) si amortizare zeta. Banda -3 dB derivata afisata separat; fn nu este banda -3 dB. Implicit fn=1,5 MHz si zeta=0,707 sunt valori software, nu setarile confirmate ale osciloscopului sau un preset normativ Gen3.
- Presetul Gen3 extern activeaza PLL Type II si pastreaza parametrii custom existenti. UI nominal 125 ps si factor 80; rata estimata este calculata automat din frecventa medie a referintei folosite x factor. Clock-ul brut masurat si rata nominala sunt afisate separat.
- Referinta unica, memorata per clock/configuratie, folosita la pliere, trasare si jitterul de faza fata de clock. Schimbarea parametrilor invalideaza toate cache-urile relevante. Modelul este o setare de masurare si poate schimba valorile jitter/eye.
- Sesiunile includ modelul, parametrii, banda derivata, stabilizarea estimata si numarul de esantioane cu referinta valida. Sesiunile vechi pastreaza modul fara PLL. Nu se elimina automat esantioane de stabilizare; originalele nu sunt rescrise.
- Clock-uri prea scurte, cu perioade duble/lipsa si benzi prea apropiate de frecventa de esantionare a referintei sunt respinse explicit. Modelul nu reprezinta o reproducere validata a PLL-ului LeCroy sau conformitate PCIe.
- Verificari numerice: raspuns -3 dB, urmarirea unei trepte de frecventa, dependenta exclusiva de C2, invalidarea cache-urilor si restaurarea sesiunilor.

## 1.13.1 — 2026-10-30

- Preset PCIe Gen3 / clock extern 100 MHz in Sincronizare. Necesita waveform de date si o referinta externa deja selectata; configureaza UI 125 ps, raport 80:1, prag automat si histerezis 10%. Nu alege un canal in locul utilizatorului, nu aplica CDR, nu modifica amplitudini/offseturi si nu activeaza masti de conformitate.
- Generatia Gen3 si clock-ul extern de pe placa au fost confirmate de utilizator. Sesiuni RX/TX pregatite din waveform-urile originale, salvate si reincarcate cu succes. Integritatea TXT verificata SHA-256; nu se reduce numarul de puncte.
- Captura completa ramane mai inchisa decat exemplele vizuale. Configurarea ratei si curatarea detectorului nu demonstreaza ca forma osciloscopului a fost reprodusa. Referinta de clock si celelalte conditii de masurare raman relevante pentru comparatie.

## 1.13.0 — 2026-10-30

- Clock extern: confirmarea fronturilor cu histerezis configurabil 0–30% din amplitudinea 5/95%, implicit 10% in configuratii noi. Armare sub pragul inferior, confirmare deasupra celui superior, pastrarea ultimului crossing central interpolat din excursia confirmata. Fara netezirea timpilor si fara clock derivat din date.
- Pe C2 real: RX 504 -> 500 fronturi, TX 1003 -> 1000. Sunt respinse trecerile repetate de 18–38 ps si excursia scurta care fragmenta o perioada, in timp ce perioadele normale sunt circa 10 ns. Acest rezultat nu demonstreaza ca tot aspectul ochiului este rezolvat.
- Sincronizarea, rasterul cronologic si jitterul de faza fata de clock folosesc aceeasi setare. Cache-urile sunt invalidate la schimbarea ei. Alinierea la primul front foloseste acelasi detector pentru referinta.
- Sesiunile salveaza procentul. Sesiunile vechi fara camp il restaureaza la 0 pentru reproducerea detectorului anterior. Reset vizualizare pastreaza aceasta setare de analiza.
- Schimbarea confirmarii clock-ului poate schimba plierea si valorile masurate: este o setare de sincronizare, nu filtrare cosmetica. Fisierele si esantioanele raman originale. Generatia/UI si raportul fata de C2 raman de confirmat de utilizator; nu sunt schimbate automat.

## 1.12.0 — 2026-10-29

- Paleta Spectrum osciloscop, inspirata de exemplele vizuale furnizate: densitati rare violet/albastru, intermediare cyan/verde, dense galben/rosu. Este mapare de densitate, nu clasificare fizica semnal/zgomot sau paleta calibrata a unui instrument.
- Cu Pastreaza tranzitiile slabe si paleta de densitate, alpha nu mai reduce suplimentar vizibilitatea punctelor native rare. Transparenta serveste numai antialiasing-ului la marginea suportului; zero populatie ramane transparent. Referinta minima provine din grila completa, independenta de zoom.
- Pragul influenteaza contrastul culorilor in acest mod, fara stergerea punctelor rare. In suprapunerile monocrome CH ramane o estompare mai blanda, pentru a evita acoperirea completa a celuilalt canal.
- Evidentiaza tranzitiile eye activeaza acum si paleta de densitate a canalului selectat si Spectrum osciloscop pentru graficul activ. Culoarea aleasa pentru grafic se salveaza deja in sesiuni; celelalte reglaje raman per canal.
- Masuratorile, UI, referinta clock si esantioanele raman originale. Previzualizarea RX/TX foloseste ipoteza UI 125 ps, neconfirmata.

## 1.11.1 — 2026-10-29

- Corectat presetul de intensitate care ascundea tranzitii reale rare sub pragul global. Pastreaza tranzitiile slabe, activ implicit, foloseste estompare continua fara taiere stricta sub prag; expunerea si gamma nu modifica alpha.
- Compresie moderata a culorilor in modul de pastrare, pentru vizibilitatea densitatilor intermediare fara iluminarea logaritmica agresiva. Densitatea zero ramane transparenta.
- Optiune per canal, salvata in sesiune si decupaje. Sesiunile vechi activeaza pastrarea implicit. Debifarea ofera explicit metoda veche de taiere la prag; nu este recomandata pentru inspectarea tranzitiilor rare.
- Nicio clasificare certa de zgomot si nicio reconstructie de trase lipsa. Originalele, metrologia, axele si configuratia UI/clock raman neschimbate.

## 1.11.0 — 2026-10-29

- Evidentiaza tranzitiile eye: preset de intensitate per canal, accesibil in Vizualizare / Canal si zgomot. Foloseste Densitate continua, opreste filtrele vechi pe canalul selectat si aplica prag relativ 2%, gamma 0,7, expunere 100%.
- Intensitate eye / estompare fundal poate fi debifata pentru comparatie. Prag 0–30% din densitatea de referinta (percentila de saturatie), gamma 0,3–3 si expunere 10–300%. Curba gamma inlocuieste iluminarea logaritmica; alpha are trecere lina la prag. Functioneaza cu histograme, trase cronologice, palete si suprapuneri CH, PNG/PDF.
- Maparea opereaza dupa interpolarea rasterului. Nu modifica date, axe sau metrologie si nu identifica fizic zgomotul. Densitatile rare estompate pot include jitter real; deschiderea vizuala nu este deschiderea masurata.
- Persistenta per canal in sesiuni si metadatele decupajelor, valori validate la incarcare. Reset vizualizare dezactiveaza reglajul; Celule exacte il ocoleste. Referinta de culoare ramane independenta de zoom.

## 1.10.2 — 2026-10-29

- Trase fine si Densitate continua pot reda direct segmentele cronologice ale unui waveform importat, inclusiv dupa plierea fata de clock-ul configurat. Pana acum waveform-ul folosea histograma si in aceste moduri.
- Se conecteaza numai vecini temporali, cu separarea wrap-urilor si a salturilor nerezolvate. Cache limitat la configuratia curenta per canal; schimbarea UI, clock, prag sau offset invalideaza rasterul.
- Fara schimbarea UI, referintei clock, histogramelor de masurare sau esantioanelor. Nu se asociaza automat waveform-uri cu CSV-uri eye existente. Corectata aplicarea dubla a offsetului waveform la redare.
- Graficul exemplu DDR de pe Desktop are trase distincte; o histograma PCIe cu pas de circa 39 ps nu contine ordinea vecinilor. Waveform-urile C1/C2 au pas de circa 6,25 ps, dar rata/UI si asocierea cu captura eye trebuie verificate. Previzualizarea de test la UI 125 ps este o ipoteza, nu o validare a capturii.

## 1.10.1 — 2026-10-29

- Redarea continua integreaza probabilitatea pe suprafata pixelilor in locul desenarii unui numar fix de cuantile. Dispar erorile de esantionare a cuantilelor la zoom/export, iar golurile native de tensiune sunt reprezentate explicit.
- Finete densitate / persistenta (0–3) ajusteaza antialiasing-ul modului Densitate continua in unitati ale grilei native. Implicit 0,65; 1–1,5 pentru aspect mai cursiv. Valorile mari netezesc vizual si detalii reale; calculele raman pe original.
- Perechile de distributii vecine sunt memorate intr-un cache limitat. Setarea foloseste campul existent de netezire din sesiuni; nu necesita conversia sesiunilor.

## 1.10.0 — 2026-10-29

- Afisare fina (DDR / PCIe), in Vizualizare / Canal si zgomot: selecteaza Densitate continua si opreste filtrele vechi pe canalul selectat. Stilul de redare se aplica graficului activ, inclusiv suprapunerilor.
- Pentru histograme rare in timp, interpolare liniara a cuantilelor distributiei intre coloane, urmata de rasterizare la rezolutia vizibila/exportata. Coloanele native goale raman goale. Nu reconstituie trase cronologice si nu creste rezolutia achizitiei.
- Grilele deja dense si trasele cronologice disponibile folosesc interpolare directa. Culori, grosime, opacitate si referinte X/Y se pastreaza. Calculele, mastile si CSV-urile nu folosesc rasterul interpolat.
- Buffer limitat, cuantile memorate numai la nevoie; prelucrare pe blocuri pentru export. Setari incompatibile dezactivate in acest mod. Celule exacte ramane disponibil pentru verificare.

## 1.9.0 — 2026-10-29

- Separare semnal / fundal (model): amestec ponderat de patru benzi gaussiene constranse si un fundal uniform, ajustat pe grila Population. Produce o masca de vizibilitate; nu inlocuieste populatiile cu valori/curbe sintetice.
- Moduri independente per canal: Estompeaza, Ascunde, Harta clasificarii si Original. Pragul, opacitatea fundalului si latimea benzilor sunt reglabile. Zonele nedeterminate sunt pastrate; harta le arata in gri.
- Preset nou: prag model 25%, vizibilitate fundal 8%, largime benzi 4,5%, redare pentru articol. Modelul este o ipoteza vizuala necalibrata, nu clasificare certa a zgomotului sau masuratoare BER.
- Imaginea pentru articol interpoleaza densitatea si masca in aceleasi coordonate; harta are legenda explicita Probabilitate in model (nu BER). Culorile normale ale semnalului nu sunt rescalate cand se schimba numai actiunea/pragul/opacitatea.
- Modelul se pastreaza in cache la reglarea pragului/opacitatii; schimbarea latimii benzilor reface ajustarea. Parametrii sunt salvati in sesiune, in aspectul decupajelor si in raport; matricele modelului nu sunt serializate.
- Verificari sintetice si pe RX/TX reale: populatii si metrologie neschimbate, zone uniforme neclasificate, scalarea populatiilor, cache, export PNG/PDF, harta, decupare exacta, referinta X, sesiuni, reset si Celule exacte.

## 1.8.0 — 2026-10-29

- Reset vizualizare, accesibil din antetul setarilor, bara fiecarui grafic si meniul contextual. Reseteaza stilurile canalelor si referintele/scarile/fonturile graficului activ; pastreaza datele, UI, Vref, centrul de masurare, binning-ul, sincronizarea, adnotarile si celelalte grafice.
- Fereastra Vizualizare grupeaza comenzile in Fereastra si referinta / Canal si zgomot / Redare si fonturi. Valori si stari active sincronizate cu panoul original; reset permanent vizibil, un singur scroll per pagina.
- Decupajele eye pastreaza stilul sursei in metadate verificate: culori, grosime, opacitate, metoda/praguri de filtrare si Calitate pentru articol. Se elimina activarea fortata a altor moduri de culoare/netezire la reimport.
- Detectorul directional foloseste pante in celule native, independente de numarul total de coloane. Decuparea nu mai rescaleaza filtrul.
- Cand sursa initiala este disponibila si verificata prin SHA-256 si egalitatea celulelor, filtrele folosesc contextul grilei originale inainte de selectarea intervalului. Sunt pastrate si referintele de expunere a culorilor; pe RX real, celulele filtrate si maparea RGBA coincid cu aceeasi regiune din sursa completa.
- Reimportul decupajului elimina deplasarea suplimentara a referintei X anterioare, pentru a respecta axa salvata a noii ferestre. Cache-ul contextului pastreaza o singura grila si rezultatele decupate sunt compacte.
- Decuparea nu este denoising; filtrele raman selectii vizuale, nu separare certa semnal/zgomot sau corectie fizica a RX.

## 1.7.7 — 2026-10-29

- Comanda Deplaseaza inceputul eye la 0 muta referinta temporala a intregii ferestre: -2..2 ns devine 0..4 ns, fara decupare sau modificarea datelor.
- Translatie comuna tuturor straturilor eye, markerelor, mastilor si regiunilor; limitele manuale sunt deplasate pastrand latimea, pasul si scara Y. Se aplica si celulelor exacte si redarii pentru articol.
- Deplasarea este per grafic, se pastreaza in sesiune si la export imagine. Anuleaza deplasarea referintei X elimina translatia suplimentara; offseturile surselor si metrologia sunt pastrate.
- Verificari automate pe grafice suprapuse, markere, moduri exact/fine/articol, ns/ps, limite automate/manuale, PNG/PDF, restaurarea sesiunii si anulare.

## 1.7.6 — 2026-10-28

- Presetul RX cu zgomot foloseste acum Trase selective, nu netezirea Fundal adaptiv care producea aspect difuz.
- Selectie de celule native pe baza suportului in mai multe directii pe cinci coloane, folosind media fara extreme. Celulele pastrate isi mentin exact populatia nativa; nu se adauga celule ocupate, nu se construiesc trase si nu se completeaza golurile.
- Prag fundal controleaza percentila suportului; preset 40, reducere 85%, grosime 1,25 si Calitate pentru articol. Expunere vizuala pe populatia selectata: limita inferioara percentila 5, superioara minimum dintre contrastul selectat si percentila 95; culorile sunt intensitati vizuale relative.
- Numai pragurile intre coloane sunt netezite; populatia nativa nu este estompata. Interpolarea de afisare ramane distincta de selectie.
- TX, datele originale, axele, metrologia, BER si mastile sunt pastrate. Selectia poate ascunde evenimente reale rare si nu este clasificare fizica semnal/zgomot.
- Investigatia surselor XMLper a gasit NumSweeps 5866 pentru RX si 923 pentru TX; aceste valori descriu acumularile, nu numar de biti pentru BER. C1/C2 nu au fost asociate automat cu eye, deoarece sursa nu este identificata in export.

## 1.7.5 — 2026-10-28

- Mod Fundal adaptiv: netezire moderata a histogramei, separare Otsu a densitatilor active per coloana, netezirea pragurilor in timp si scadere controlata a fundalului estimat. Se aplica numai unei copii pentru afisare; nu este estimare fizica de zgomot.
- Contrast perceptual moderat pe densitatea reziduala in locul logaritmului agresiv, atat in paleta originala cat si la suprapunerea CH. Redarea pentru articol este pastrata.
- Buton Aplica preset: RX cu zgomot, numai pe canalul selectat: Fundal adaptiv, 85%, prag 40, grosime 1,00 si Calitate pentru articol. TX si limitele axelor raman la setarile utilizatorului.
- Prag fundal este dezactivat in Densitate filtrata, unde anterior parea activ desi nu avea efect. Pragul ramane activ in Contur curat si Fundal adaptiv, cu semnificatiile explicate in ajutor.
- Legenda identifica explicit fundal adaptiv (vizual). Masuratorile, BER, mastile si CSV-urile originale nu sunt modificate; o deschidere vizuala mai mare nu inseamna imbunatatirea semnalului sau EyeHeight.
- Verificari pe RX/TX reale: metrologie si axe neschimbate, setari TX independente, sesiuni, export, distributii uniforme fara ochi inventati, pozitia traseelor sintetice si scalarea populatiilor.

## 1.7.4 — 2026-10-28

- Optiune separata per canal: Calitate pentru articol (anti-pixelare), independenta de filtrare si de Finete imagine 1x/2x/3x.
- Interpolare cubica a densitatii vizibile la rezolutia renderer-ului, inainte de grosime, culoare si alpha. Recalculare la zoom si export; nu mai mareste o portiune din bitmap-ul complet deja colorat.
- Referinta globala de intensitate/grosime este pastrata la zoom. Datele native, axele, masuratorile, BER si mastile raman neschimbate; Celule exacte ocoleste redarea pentru articol.
- Buffer temporar limitat la 8,4 milioane pixeli/strat si cache fara upscalarea intregii grile in acest mod. Setarile sunt pastrate separat pe canal si in sesiune.
- Verificari de coordonate, buget de pixeli, suprapuneri, zoom, limite manuale, independenta fata de filtrare si export PNG/PDF/SVG. Exemple reale RX la 600 DPI in teste/rezultate/claritate_eye.

## 1.7.3 — 2026-10-28

- Mod Contur curat pentru PCIe eye: netezire adaptata grilei pe tensiune/timp, prag local de fundal inainte de colorarea logaritmica si transparenta progresiva. Reduce dungile orizontale vizibile in capturile RX/TX la zoom 0–2 ns.
- Prag fundal reglabil separat per canal (0–70% din densitatea locala de referinta); nu reprezinta tensiune sau procent de esantioane eliminate.
- Buton Aplica preset: eye curat: Contur curat, netezire 85%, prag 25%, finete 2x si grosime 0,60. Pastreaza axele, amplitudinea, culoarea si masuratorile. Celule exacte este schimbat explicit la Fluent cand se aplica presetul.
- Modul anterior Densitate filtrata ramane disponibil; debifarea claritatii revine la grila originala. Toate aceste filtre sunt cosmetice si pot ascunde evenimente reale rare.
- Sesiuni, suprapuneri CH, palete originale/personalizate si export imagine compatibile cu noul mod. Limita de memorie a rasterului este pastrata; masuratorile, BER si mastile folosesc date originale.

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
