# Teste Signal Studio

Fisierele de verificare sunt separate de codul aplicatiei:

- `analiza_semnal/`: statistici, sincronizare, eye, jitter si masca.
- `afisare_grafice/`: randare, interpolare si opacitate.
- `export_grafice/`: formate, fundaluri, rezolutie si restaurarea graficului.
- `ajutor/`: cautarea si continutul ghidului.
- `conversie_ansys/`: convertorul integrat, valori negative, preseturi si pastrarea populatiilor.
- `interfata/`: scenarii complete pentru aplicatie si centrul de ajutor.
- `rezultate/interfata/`: imagini, rapoarte si sesiuni produse la verificari.
- `rezultate/ajutor/`: capturi produse de verificarea ajutorului.
- `rezultate/workspace/`: verificari pentru trei grafice si convertorul din tab.
- `rezultate/doua_grafice/`: inchidere, redeschidere, doua panouri si importul AEYEPROBE.
- `rezultate/creare_population/`: tabul separat, capturi si CSV-uri de verificare.
  `WRITE_TEST_ui2500ps_population.csv` foloseste UI=2500 ps numai ca parametru
  de test; acesta nu confirma UI-ul real configurat in Ansys.

Ruleaza din folderul principal **Signal Studio**:

```sh
.venv/bin/python -m unittest -v
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_gui
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_help_gui
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_workspace
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_two_plots
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_population_tab
```

Pentru verificari viitoare, adauga testele in categoria potrivita si scrie
orice rezultat persistent in `teste/rezultate/<categorie>/`.
Fisierele temporare se creeaza cu `tempfile` si se sterg la finalul testului.
