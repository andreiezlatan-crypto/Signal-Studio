# Personalizarea graficelor S-parameter

Selectează canalul, apoi secțiunea **S-param**. Toate opțiunile de mai jos sunt păstrate pentru canalul din graficul activ, în sesiuni și în salvarea automată.

## Pas X și Y

În **Frecvență, dB / fază și axe** găsești:

- **Pas X (GHz)**: `0,5` pentru gradații din 0,5 în 0,5 GHz.
- **Pas Y**: `5` pentru gradații din 5 în 5 dB sau grade, după afișare.
- `0` înseamnă pas automat.
- Subdiviziuni și numărul de zecimale pentru fiecare axă; `−1` înseamnă zecimale automate.

Poți introduce pașii și din **Limite…** în bara graficului. Aceste valori controlează axele, nu pasul măsurătorii. Dacă pasul ar genera peste 250 de intervale în fereastra vizibilă, gradațiile sunt rărite pentru a păstra interfața utilizabilă.

## Ascunderea informației despre minim

În **Minim automat și prag** poți controla separat:

- Punctul minim.
- Linia verticală și linia orizontală prin minim.
- Eticheta numerică lângă punct.
- În grupul **Legendă**, **Include minimul în legendă** permite ascunderea doar a rândului cu minimul din casetă.
- Linia de prag și intrarea ei din legendă, independent de minim.
- Culorile, stilul și grosimea ghidajelor automate.

Calculul minimului rămâne disponibil în tabelul de măsurători chiar dacă reprezentarea sa este ascunsă.

## Oricâte markere și adnotări

Apasă **Adnotări…** în bara graficului sau **Gestionează markere, zone, ghidaje și texte…** din setări. Editorul are patru liste: markere, zone colorate, linii de ghidaj și texte. Nu există un plafon fix în aplicație; timpul de desenare depinde de numărul de elemente și de resursele calculatorului.

Poți adăuga, edita, duplica, ascunde și șterge elemente. Fiecare marker are nume, frecvență, culoare, simbol, mărime, ghidaje verticale/orizontale, etichetă, font și deplasarea etichetei. Se fixează pe cel mai apropiat eșantion finit. Poți alege dacă apare în legendă și dacă eticheta include coordonatele. Etichetele markerilor apropiați se distribuie automat; pentru poziționare exactă poți dezactiva distribuirea și seta deplasările X/Y.

**Adaugă markere prin click** permite clickuri succesive pe grafic. Dezactivează butonul pentru a muta markerii existenți prin tragerea liniilor lor verticale. A/B rămân disponibili separat pentru diferențe între două puncte.

## Zone, ghidaje și text

Zonele pot fi benzi verticale, benzi orizontale sau dreptunghiuri, fiecare cu propriul interval, nume, culoare, opacitate și vizibilitate în legendă. **Desenează zone prin drag** creează succesiv benzi X. Editorul permite configurarea exactă a tuturor formelor.

Ghidajele pot fi orizontale sau verticale, cu valori, culori, grosimi și stiluri diferite. Textele au coordonate, culoare, font și unghi de rotire. Y este în unitatea afișată: dB, grade sau coeficient; la schimbarea reprezentării verifică adnotările definite manual.

## Legendă, grilă și export

În **Legendă** poți alege separat dacă apar curba, minimul și pragul. Textele sunt editabile în orice limbă. Implicit, pragul este `Threshold {value} dB`, iar minimul `Minimum {frequency} GHz / {value} dB`. `{value}` se înlocuiește cu valoarea numerică, iar `{frequency}` cu frecvența minimului în GHz. Dacă scrii doar `Threshold`, apare exact acest text. Numele markerilor, zonelor și ghidajelor se editează în Adnotări, unde fiecare are și propria opțiune de includere în legendă.

Poți alege poziția, inclusiv în exterior, chenarul, opacitatea și numărul de coloane sau poți ascunde complet legenda. Numele curbei se setează tot în **Legendă**; etichetele axelor se personalizează în **Titlu și etichete S-parameter**.

În **Grilă și subdiviziuni** alegi axele pe care apare, grila secundară, stilul și opacitatea. Aceste setări se aplică independent de grila globală a aplicației.

Preseturile și copierea aspectului pot include separat pasul axelor, respectiv grila, legenda și adnotările S-parameter. Exportul păstrează adnotările și culorile lor; opțiunile de export pentru markere și zone permit și omiterea acestora. Undo/Redo include modificările colecțiilor de adnotări. Eșantioanele importate nu sunt modificate.
