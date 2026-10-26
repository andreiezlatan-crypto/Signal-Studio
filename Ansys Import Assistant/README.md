# Ansys Import Assistant — fara pierderi

Unealta separata de Signal Studio, pentru AEDT 2026 pe Windows.
Nu agrega, nu reduce rezolutia, nu elimina celule zero si nu transforma
histograma intr-un waveform fictiv. Pastreaza si sursa originala integral.

Interfata de pregatire: `Porneste pregatirea.command` pe Mac sau
`Porneste pregatirea.bat` pe Windows (Python 3 cu Tkinter). Pachetele
deja pregatite sunt in `rezultate/`; scripturile din ele se ruleaza
direct din AEDT, fara Python extern sau PyAEDT.

Pregatire din terminal (Python 3.10+, numai biblioteca standard):

```sh
python prepare_import.py "masurare.CSV" "rezultate/masurare_integrala"
```

Formate acceptate explicit: eye-grid LeCroy cu metadate sau tabel
`Time_s,Voltage_V,Population`. Datele sunt procesate cu Decimal si SQLite,
fara conversie float sau rotunjire. Exportul se verifica celula cu celula.
Un folder rezultat existent este refuzat; alege un nume nou.

Pe Windows, copiaza intregul pachet pregatit si ruleaza din AEDT
**Tools > Run Script > IMPORTA_INTEGRAL_LINK.py**. Alternativa COPY
foloseste acelasi fisier integral. Vezi [GHID_IMPORT.txt](GHID_IMPORT.txt).
Nu avem AEDT nativ pe Mac pentru a valida importul si randarea finala;
Link poate amana citirea, fara a garanta rezolvarea unui crash.

Testele sunt in `teste/`; artefactele de test trebuie pastrate in
`teste/rezultate/`. `rezultate/` contine pachetele reale pentru utilizator.

```sh
python -m unittest discover -s teste -p 'test_*.py'
```
