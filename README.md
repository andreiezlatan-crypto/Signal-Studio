# Programe pentru masuratori si Ansys

## Convertor Ansys

Folder: [Convertor Ansys](Convertor%20Ansys/).

Pornire: [Porneste convertorul.command](Convertor%20Ansys/Porneste%20convertorul.command).

Contine convertorul, interfata, testele, copiile initiale, ghidul de import
si fisierele CSV pregatite pentru import rapid.

## Signal Studio

Folder: [Signal Studio](Signal%20Studio/).

Pornire: [Porneste analizorul.command](Signal%20Studio/Porneste%20analizorul.command).

Contine analizorul grafic, modulul propriu de citire CSV, mediul Python
`.venv`, exemplele, mastile, testele si ghidul de utilizare.
Include si convertorul Ansys intr-un tab nativ, plus un spatiu de lucru
cu unul, doua sau trei grafice independente, tabele proprii si aranjament redimensionabil.
Tabul separat Creare Population genereaza o histograma cu numarari reale
dintr-un CSV waveform precum WRITE.csv, folosind UI-ul introdus explicit.

Cele doua programe nu se importa unul pe celalalt. Fiecare lansator trebuie
pastrat in folderul propriului program.

In fiecare program, verificarile sunt separate in `teste/`, cu subfoldere
pe categorii. Imaginile si rapoartele generate la testarea Signal Studio
sunt in `Signal Studio/teste/rezultate/`.
