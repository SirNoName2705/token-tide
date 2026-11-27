<!-- From `blueprint/facets/python-cli/src/AGENTS.md` -->

# Python Source Rules (`src/AGENTS.md`)

Ergänzt die Root-`AGENTS.md` für allen Python-Code in `src/`:

1. **Kein `print()` verwenden:** Nutze für Ausgaben einen zentralen Logger in einer eigenen Logger-Datei, der mit Timestamp in den `/logs`-Ordner loggt, und importiere ihn in den Sub-Modulen.
2. **Saubere Modul-Trennung:** Trenne unterschiedliche Werkzeuge/Domänen-Operationen in eigene Dateien statt alles in ein Skript zu werfen.
