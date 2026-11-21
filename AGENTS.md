# Organizarea fisierelor de verificare

Nu publica si nu declansa builduri dupa fiecare modificare mica. Grupeaza schimbarile local si ruleaza build/publicare numai cand utilizatorul cere sau aproba un lot de modificari.

Pastreaza testele separat de fisierele principale ale fiecarui program.

- Pune testele in `<program>/teste/<categorie>/`, cu nume explicite pentru categorie.
- Pune capturile, imaginile, sesiunile si rapoartele produse de teste in
  `<program>/teste/rezultate/<categorie>/`. Pentru rezultate temporare foloseste
  `tempfile` si curata-le la final.
- Nu adauga scripturi de test sau rezultate de verificare in radacina programului.
- Pastreaza datele demonstrative folosite de interfata in `examples/`, iar
  pictogramele si celelalte resurse ale aplicatiei in `assets/`.
- Dupa mutarea testelor, actualizeaza importurile, caile si comenzile din ghiduri.
- Ruleaza testele din folderul principal al programului; verificarile GUI se
  executa ca module Python, de exemplu `-m teste.interfata.check_gui`.
