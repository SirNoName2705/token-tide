# Token Tide auf Home Assistant OS

Die App startet auf x86-64 im Einrichtungsmodus. Home Assistant baut das Image auf dem Server. Dabei lädt es die festgelegten Versionen von Antigravity und Codex aus den offiziellen Releases und prüft die Archive. Auf dem PC braucht dafür kein Dienst zu laufen.

## Lokal installieren

1. Entpacke das Installationsarchiv. Kopiere den enthaltenen Ordner `token_tide` in die HAOS-Freigabe `local_apps`, zum Beispiel über Samba. Am Ende liegen `/local_apps/token_tide/config.yaml`, `Dockerfile`, `haos/` und `src/` nebeneinander im App-Ordner. Der offizielle File Editor bindet diesen Ordner nicht ein. Die offizielle App Terminal & SSH bindet ihn unter `/local_apps` ein (bei älteren Versionen unter `/addons`). Wenn du mit einem Git-Checkout arbeitest, kannst du das Archiv dort mit `git archive --format=zip --prefix=token_tide/ -o /tmp/token-tide-haos.zip HEAD` erzeugen.
2. Öffne in Home Assistant **Einstellungen → Apps → App-Store**. Suche nach **Token Tide** unter den lokalen Apps. Falls der Eintrag fehlt, suche im Menü des Stores nach Updates und lade die Seite neu. Je nach HA-Version heißen Apps noch Add-ons.
3. Klicke auf **Installieren**, warte auf den Build und dann auf **Starten**. Der erste Build braucht Internetzugang. Bei einem Buildfehler zeigt das Supervisor-Protokoll den betroffenen Download.
4. Lass den Modus zunächst auf **setup** und öffne **Weboberfläche öffnen**. In diesem Modus kannst du dich anmelden und die Quotas prüfen.

## Auf dem Server anmelden

- Wähle **1** für Antigravity. Öffne die angezeigte Google-Adresse in einem neuen Browser-Tab, melde dich mit deinem persönlichen Google-Konto an und füge den zurückgegebenen Code im offenen App-Terminal ein. [Google-Anleitung](https://antigravity.google/docs/cli-install)
- Wähle **2** für Codex. Öffne die angezeigte OpenAI-Adresse und bestätige dort den vom Terminal angezeigten Gerätecode. Falls der Geräte-Login deaktiviert ist, aktiviere ihn in den Sicherheitseinstellungen deines ChatGPT-Kontos. [OpenAI-Anleitung](https://developers.openai.com/codex/auth/)
- Lass das App-Terminal bis zum Abschluss der Anmeldung geöffnet. Wähle danach **3** für die Quotas und **4** für einen Probelauf. Ein Probelauf zeigt auch einen fälligen Trigger an und verbraucht dabei keine Modellnutzung.
- Starte die App im Setup-Modus noch einmal neu und prüfe mit **3**, ob beide Konten weiterhin erkannt werden. Anmeldungen liegen im privaten App-Speicher unter `/data/home`, der Scheduler-Zustand unter `/data/state`. Behandle App-Backups wie Zugangsdaten.

## Zeitplan ändern und aktivieren

Unter **Konfiguration** sind die Ziele und das Prüfintervall editierbar. Für ein Ziel um 09:00 mit einer Stunde Restzeit trägst du `09:00`, `1h` und `3h` ein. Der ideale Start ist dann um 05:00 in der Home-Assistant-Zeitzone. Weitere Ziele lassen sich der Liste hinzufügen. Änderungen speichern und die App neu starten.

Sobald der Probelauf passt, beende einen eventuell laufenden PC-Daemon oder deaktiviere seinen Timer. Wähle in der App **mode → run**, speichere und starte sie neu. Jetzt prüft der Scheduler sofort und kann bei einem fälligen Fenster einen echten Minimal-Prompt senden. Aktiviere **Beim Booten starten** für den Dauerbetrieb. Entscheidungen erscheinen im App-Protokoll. Für eine erneute Anmeldung wieder **setup** wählen und neu starten.
