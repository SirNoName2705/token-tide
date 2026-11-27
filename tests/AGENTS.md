<!-- From `blueprint/facets/testing/tests/AGENTS.md` -->

# Testing Rules (`tests/AGENTS.md`)

Ergänzt die Root-`AGENTS.md` für alle Test-Aktivitäten:

1. **Token-sparsames Testen:** Schreibe und starte nicht blind Unmengen an Unit-Tests für trivialen Code.
2. **Test-Kaskade (Priorität):**
   - **1. Scenario / E2E (`tests/scenarios/`):** Primäre Validierung wichtiger Workflows (oft auch direkt durch den Menschen).
   - **2. Integration (`tests/integration/`):** Dort anlegen, wo bei E2E-Tests wiederholt Fehler an Schnittstellen auftreten.
   - **3. Unit (`tests/unit/`):** Erst anlegen, wenn Integrationstests oft brechen oder isolierte Logik subtil/regressionsanfällig ist.
3. **Teure / langlaufende Tests:** Niemals mechanisch nach jeder kleinen Änderung ausführen – nur wenn die getestete Komponente direkt geändert wurde oder ein Release-Gate es verlangt.
