<!-- From `blueprint/core/AGENTS.md` -->

# AGENTS.md

Automatischer Einstiegspunkt und Arbeitsregeln für Agenten in diesem Projekt.

## 1. Kern-Verhaltensregeln (Immer aktiv)
- **Token-Disziplin (`GL 01`):** Lade Dateien nur bei Bedarf (siehe Trigger-Router). Kein `bwl-style-wissen`. Lies niemals blind alle Backlog-Einzeldateien oder Archive.
- **Konflikte & Rückfragen (`GL 02 & GL 03`):**
  - **Standard (Interaktiv):** Rate niemals bei unklarem Intent oder Widersprüchen zwischen Dokumenten/Code. Stoppe und stelle kurze, gezielte Rückfragen mit konkreten Beispielen.
  - **Ausnahme (`afk: true` Goal-Run):** Ist ein Goal explizit als unbeaufsichtigter `AFK`-Run markiert, löse kleinere Unklarheiten nach dieser Rangfolge auf: `1. INTENT.md` -> `2. docs/requirements/` -> `3. docs/adr/` -> `4. Bestehender Code` -> `5. Backlog/Handoffs`.
  - **AFK-Notbremse (Kein Freifahrtschein!):** Tritt auch im `AFK`-Run ein **schwerwiegender Widerspruch (Major Change / Architektur-Konflikt)** auf, der große Teile des Projekts beeinflusst oder `INTENT.md` verletzt, **brich den Run sauber ab**, dokumentiere den Blocker in `agents/work/current/handoff.md` und warte auf den Menschen!
- **CAPSMD Override-Check:** Widerspricht eine Subordner-`CAPSMD` einer höheren `CAPSMD` ohne `(INTENDED OVERRIDE)`, stoppe und frage den User.
- **Git-Workflow:** Arbeite auf dedizierten Feature-Branches im normalen Repository-Checkout. Erstelle **niemals** `git worktree`-Checkouts.

## 2. Trigger-Router (Wann welche Datei lesen?)

| Datei / Pfad | Wann lesen? |
| --- | --- |
| `INTENT.md` | **Vor** Rückfragen an den User, bei Design-Entscheidungen oder Unklarheit über Prioritäten. |
| `INDEX.md` | Wenn du Dateien/Ordner suchst oder neu anlegst (Subordner können eigene `INDEX.md` haben). |
| Backlog | Nutze den Skill `backlog-manager`. |
| `agents/work/current/handoff.md` | Beim Session-Start an einem laufenden Task oder beim Handoff. |
| `PLAYBOOK.md` | Wenn du Standard-Befehle des Projekts suchst. |
| `CAPSMD.md` | Wenn du `CAPSMD`-Dateien (`AGENTS.md`, `INDEX.md` etc.) anlegst oder deren Vererbung prüfst. |
| `GLOSSARY.md` | Bei projektspezifischen Begriffen (z. B. `Intentdrift`, `css-style-task`). |
| `.agents/skills/` | Nutze `backlog-manager` (`BL-XXXX` / `RS-XXXX` CLI), `session-metrics` (Turn-/Session-Metriken), `semantic-diff` (paralleler Bedeutungs-Vergleich), `framework-kaizen` und `setup-project`. |
| `human/` | **Komplett ignorieren (Read-Only)**, außer der User nennt dir explizit eine Datei in `human/`. |
| `FACTS.md` | *(Optional)* Bei Fragen zu Umgebungs-, Provider- oder Tool-Fakten. |
