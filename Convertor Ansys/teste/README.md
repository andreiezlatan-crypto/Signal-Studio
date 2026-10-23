# Teste Convertor Ansys

- `conversie/`: citire CSV, formate, unitati si conversie.
- `preseturi/`: configuratiile si sugestiile interfetei.
- `reducere_puncte/`: limitarea punctelor si pastrarea populatiilor.
- `inspectie_sursa/`: numararea punctelor si verificarea sursei.

Ruleaza din folderul principal **Convertor Ansys**:

```sh
python3 -m unittest -v
```

Testele folosesc fisiere temporare care se sterg automat. Orice rezultat
persistent nou trebuie pus in `teste/rezultate/<categorie>/`, separat de cod.
