# Comenzi rapide și analiză comparativă

Funcțiile de mai jos se găsesc în bara fiecărui grafic și în meniul **Instrumente** din bara principală.

## Bara rapidă

Deasupra graficului poți schimba unitățile X/Y, grosimea și culoarea liniei. **Limite…** permite introducerea exactă a minimului și maximului pentru ambele axe. La S-parameters apar magnitudinea în dB, faza sau componentele reală/imaginară, iar X este în GHz. Comenzile se aplică numai graficului și canalului selectate.

## Import S-parameters fără blocarea interfeței

În **Analiză S-parameter**, Touchstone și CSV se citesc în fundal. Bara de progres indică importul, iar graficul încărcat anterior rămâne vizibil până când noul fișier este gata. Preferințele de plot — reprezentare, prag, axe, fonturi, culori, markere și legendă — se păstrează la următoarea pornire. **Reset stil** revine la limitele și aspectul automat.

La un import lung, bara arată progresul citirii și poți apăsa **Anulează importul**. Graficul anterior și lista de fișiere recente rămân neschimbate.

Butonul **Recente** redeschide până la opt fișiere S-parameter folosite anterior și păstrează ultima locație din dialogul de import. Calea unui fișier mutat apare dezactivată; **Șterge lista** golește istoricul. Pentru desenarea fișierelor mari, aplicația păstrează minimele și maximele locale într-un număr limitat de puncte vizuale. Datele complete rămân disponibile pentru selectarea parametrului, ghidajul minim și cursorul de frecvență.

După zoom sau redimensionarea graficului, punctele vizuale sunt recalculate din frecvențele originale din zona afișată, inclusiv vecinii de la margini. Astfel zoom-ul readuce rezoluția locală fără modificarea datelor.

Schimbările rapide ale controalelor sunt grupate într-o singură actualizare vizuală. Pan, zoom și redimensionarea meniului de setări sunt actualizate la ritmul interfeței, pentru a evita pâlpâirea și reconstrucțiile repetate ale figurii.

## Undo și Redo

Săgețile din bara principală sau **Instrumente → Anulează / Refă modificarea** operează pe graficul activ. Scurtături: Cmd+Z / Cmd+Shift+Z pe macOS, Ctrl+Z / Ctrl+Shift+Z. Istoricul păstrează până la 80 de stări pentru fiecare canal din fiecare grafic și include aspectul, axele, decalajele, markerii și zonele. Nu este un istoric al fișierelor și nu modifică eșantioanele originale.

## Cursorii A/B

Apasă **A**, apoi click pe curbă. Repetă pentru **B**. Cursorii se fixează pe eșantionul cel mai apropiat pe X. Poți trage liniile verticale pentru a-i muta; valorile și diferențele apar sub bara rapidă. Pentru waveform se afișează Δt și ΔV, pentru S-parameters Δf și ΔY în dB, grade sau coeficient. În afișarea reală/imaginară, cursorii urmăresc componenta reală. Histogramele eye nu au cursor de curbă A/B; markerii și zonele eye existente rămân disponibili în setări.

## Măsurat vs. simulat

**Instrumente → Măsurat vs. simulat…**: alege două canale compatibile. Modurile sunt suprapus, separat cu aceleași scări și diferență A−B. Curbele afișate folosesc punctele originale. Diferența folosește interpolare liniară numai pe intervalul comun, fără extrapolare sau ajustarea întârzierii. Se afișează RMSE și diferența absolută maximă. Pentru S-parameters trebuie ales același parametru pe ambele surse.

## Preseturi și copierea aspectului

**Preseturi personale…** salvează un stil sub un nume ales. Poți selecta separat linia/culoarea, fonturile, axele și etichetele. Preseturile rămân disponibile la următoarea pornire. **Copiază aspectul între grafice…** aplică aceleași categorii unor grafice alese. Clock-ul, UI-ul și decalajul temporal nu sunt copiate. Axele temporale și cele de frecvență sunt verificate pentru compatibilitate.

## Salvare automată și sesiuni recente

La fiecare 45 de secunde se salvează atomic configurația sesiunii, dacă există canale și nu rulează un import/restaurare. Starea salvării apare jos, în dreapta. La următoarea pornire apare opțiunea **Reia sesiunea**; este disponibilă și din Instrumente. O sesiune goală nu înlocuiește ultima sesiune salvată. Fișierele originale trebuie să rămână disponibile: salvarea automată reține referințele și setările, nu duplică măsurătorile. Sesiunile JSON salvate sau deschise manual apar în **Sesiuni recente**.

## Export în lot

**Instrumente → Export în lot…**: selectează graficele, PNG/PDF și dimensiunea Full HD sau 4K. Opțional uniformizezi scările pentru grafice compatibile și incluzi comparația suprapusă, separată și diferența. Fiecare rulare creează un subfolder nou, cu imaginile, raportul PDF și un `manifest.json` care descrie sursele, scările și comparația. Vederile de pe ecran sunt restabilite după export.
