# Utilizare practica si directii de imbunatatire

## Implementat in 1.1.0

- **Un singur scroll pentru setari:** cautarea ramane fixa deasupra; sectiunile pot fi pliate, extinse si filtrate. Ctrl+K aduce cautarea in prim-plan. Nu mai exista cate un scroll in fiecare tab interior.
- **Lizibilitate:** teme albastra/alba/neagra, font UI si pictograme configurabile, preset-uri de densitate. Fundalul graficului poate ramane diferit de tema interfetei. Tema si fonturile UI sunt preferinte globale; fonturile graficelor si exportul se pastreaza in sesiune.
- **Comparatie:** copiaza X, Y sau ambele axe; foloseste pasul 0.1/0.25/0.5/1 sau alt preset. Valorile preset-urilor sunt in ns si V, conform etichetelor editorului. Pasul este distanta dintre gradatii, nu un pas de reesantionare.
- **Grila discreta:** intensitate independenta, numai linii principale sau cruce la zero. Aceste setari nu schimba ocuparea bin-urilor sau jitterul masurat.
- **Actiuni langa grafic:** meniul la click dreapta ofera Reset zoom, numai X/Y, editorul de scari si exportul.
- **Raport selectiv:** alege exact caracteristicile si canalele/campurile legendei, ascunde N/A optional si regleaza latimea panoului. Tabelul de caracteristici identifica semnalul selectat; legenda poate identifica toate canalele suprapuse.
- **Fonturi de export predictibile:** 0 = automat; o valoare explicita in px inseamna dimensiunea finala in imagine, independent de DPI. Scara procentuala se aplica modului automat. Fontul de tabele controleaza tabelul lateral si lista markerilor; fontul markerilor controleaza etichetele de pe grafic.
- **Verificare inainte de salvare:** Previzualizare permite incadrare si 50/100/200%. La 100%, poti evalua textul la dimensiunea reala in pixeli. Raportul este randat cu setarile efective; fisierele temporare sunt curatate.

## Cum pregatesti un raport clar

1. Suprapune canalele si seteaza aceleasi limite X/Y. Foloseste CH + nume si rolul Masurat/Simulat pentru identificare.
2. Alege o grila slaba, cu gradatii de 0.25 sau 0.5 daca sunt potrivite intervalului afisat.
3. In Export, activeaza Raport curat, apoi Text mare. Dimensiunea devine 2560 x 1440; Publicatie 4K foloseste 3840 x 2160.
4. La Caracteristici alege Aleg eu caracteristicile, deschide lista si bifeaza numai masuratorile necesare. N/A inseamna indisponibil, nu zero.
5. Simplifica legenda la CH + nume + rol daca descrierea completa este prea lunga. Canalele scoase din legenda raman desenate pe grafic; nu sunt eliminate din date.
6. Verifica Previzualizare la 100%. Daca informatia nu incape, mareste inaltimea/latimea panoului, redu fontul sau selecteaza mai putine randuri. Nu sunt sterse randuri pe ascuns.

## Surse de inspiratie consultate

Documentatia oficiala [Keysight Display Setup](https://helpfiles.keysight.com/scopes/FlexDCA-UG/Content/Topics/Display/c_display_db.htm) separa afisarea de memoria de achizitie si prezinta reglaje pentru grila si densitate. In Signal Studio am aplicat principiul separarii prezentarii de datele importate.

[Keysight / Agilent Infiniium Quick Start Guide](https://www.keysight.com/zz/en/assets/9018-04651/quick-start-guides/9018-04651.pdf), sectiunea despre meniuri contextuale, include acces rapid la incadrare, grila si zoom. Meniul la click dreapta din Signal Studio este o adaptare pentru analiza offline.

Aplicatia lucreaza cu capturi importate. Nu simuleaza achizitie live, nu inventeaza esantioane si nu introduce o persistenta temporala artificiala intr-o histograma deja acumulata.

## Idei pentru o etapa urmatoare (neimplementate)

- Operatii matematice A-B pe waveform-uri sincronizate, cu regula explicita pentru interpolare si unitati.
- Histograme marginale de tensiune/timp si comparatii statistice pe ROI.
- Undo/redo pentru editarile markerilor si setarile de analiza.
- Seturi reutilizabile de masuratori pe proiect si rapoarte cu mai multe pagini pentru toate graficele.
- Validare nativa Windows/AEDT pe tipuri reprezentative de fisiere si masurarea timpului de import.

Aceste functii necesita reguli si verificari proprii; lista este un roadmap, nu o declaratie ca sunt deja disponibile.
