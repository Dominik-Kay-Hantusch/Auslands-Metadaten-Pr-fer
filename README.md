# Auslands-Metadaten-Prüfer

**Welche im Ausland gehörten Titel deutscher Interpreten lassen sich mit öffentlichen Daten nicht bis zu Werk und Urhebern zurückverfolgen – und welche sollte ein Fachbereich zuerst prüfen?**

Wird ein Werk eines GEMA-Mitglieds im Ausland genutzt, fließt das Geld oft über eine Partnergesellschaft an die GEMA zurück. 2025 kamen so 84.973 T€ aus dem Ausland (GEMA-Transparenzbericht 2025, S. 53). Damit das klappt, muss die Kette **Aufnahme (ISRC) → Werk (ISWC) → Urheber** eindeutig sein. Man kann sich das wie ein Paket vorstellen, das über drei Standorte läuft: Erst wenn jede Station stimmt, geht es im Zielgebiet in die Zustellung.

Dieses Projekt prüft diese Kette für die im Ausland meistgehörten Titel deutscher Interpreten mit öffentlichen Daten und ordnet die Lücken nach Priorität. Das Business-Intelligence-Konzept dahinter soll die Abläufe der Zuordnung leicht nachvollziehbar machen. Es zeigt außerdem, wie ich mich als Außenstehender in die Prozesse eines fremden Unternehmens hineindenke: offene Fragen festhalten, Regeln offenlegen und Ergebnisse so aufbereiten, dass ein Fachbereich ohne Technikkenntnisse damit arbeiten kann. Zeitraum und Datenstand stehen unter „Ergebnisse“.

> Wichtig: „öffentlich nicht nachweisbar“ heißt **nicht** „bei der GEMA nicht erfasst“. MusicBrainz ist eine offene Datenbank, kein Rechte-Register.
>
> Unabhängiges Portfolio-Projekt auf Basis öffentlicher Quellen; kein Auftrag und keine Freigabe der GEMA.

## Auf einen Blick
**50 Einträge geprüft → 49 mit Lücke in öffentlichen Daten → 17 davon Priorität A**

- **Fokus für den Fachbereich:** Statt 49 Lücken gleichzeitig zu prüfen, beginnt er mit 17 (große Lücke bei hoher Nutzung im Ausland); danach folgen 11 × B und 21 × C.
- **Nachvollziehbare Regeln:** Bewertung als SQL-View und in Python, 50/50 identisch; 53 automatisierte Tests bestanden.
- **Nur lesende Oberfläche:** Der Datenbank-Benutzer hat ausschließlich Leserechte; Farblegende und Begründung je Titel erklären die Einstufung.
- **KI kontrolliert eingesetzt:** Entwürfe, Recherche und Review durch KI, Entscheidung und Verantwortung beim Autor; offene eigene Prüfungen stehen im [KI-Protokoll](KI_PROTOKOLL.md).

## Was das Werkzeug kann
- Prüfliste mit Priorität A/B/C aus Nutzung im Ausland (Cat_ID 1–5) und Schwere der Lücke
- Filter nach Priorität, Cat_ID, Status, Trefferart, Newcomer und Suchtext
- Detailansicht der Kette je Titel mit Link zu MusicBrainz
- Szenario-Rechner mit Spanne (nur mit Streamdaten), Annahmen sichtbar gekennzeichnet
- Export als CSV, Offline-Modus ohne Datenbank
- Bedienbar für Fachfremde ohne SQL- oder MySQL-Kenntnisse

<!-- TODO: Screenshot docs/screenshot_pruefliste.png einfügen -->

## Ergebnisse (Stand 14.12.2026)
| Kennzahl | Wert |
| --- | --- |
| Titel in der Stichprobe | 50 (Spotify-IDs; 48 verschiedene Titel) |
| davon vollständig nachweisbar | 1 |
| ohne ISWC / ohne Urheber / ohne Werk / nicht gefunden | 6 / 1 / 41 / 1 |
| mehrdeutig | 0 |
| Trefferart: Titel + Interpret + Dauer / Titel + Interpret / von Hand / kein Treffer | 47 / 1 / 1 / 1 |
| Priorität A / B / C / keine | 17 / 11 / 21 / 1 |
| Gegenprobe SQL-View = Python | 50/50 |
| Zeit für 10 Titel ohne / mit Werkzeug (Nutzertest) | noch nicht gemessen ([Testplan](NUTZERTEST.md)) |

Datenbasis: 1.1. bis 9.3.2025, Messgröße Chartpunkte (keine Streams). Chartdaten: [Top Spotify Songs in 73 Countries](https://www.kaggle.com/datasets/asaniczka/top-spotify-songs-in-73-countries-daily-updated) von asaniczka (Kaggle, ODC-By).

## Qualitätskontrolle

### 5er-Stichprobe (Ränge 3, 11, 19, 27, 35)
Am 14.12.2026 wurde die zugeordnete Aufnahme per Titel live bei MusicBrainz abgerufen und mit dem Cache verglichen (automatisiert mit Claude Code, anschließend von Hand gesichtet).

| Rang | Titel | Abweichung der Dauer | Werke live / Cache | Ergebnis |
| --- | --- | --- | --- | --- |
| 3 | SABÍA QUE NO | 34 ms | 0 / 0 | „ohne Werk“ bestätigt |
| 11 | MNG | 0 ms | 0 / 0 | „ohne Werk“ bestätigt |
| 19 | Angels Sippen Mashup | 0 ms | 0 / 0 | „ohne Werk“ bestätigt |
| 27 | PLAYBOYBUNNIES | 0 ms | 0 / 0 | „ohne Werk“ bestätigt |
| 35 | LICHTER AUS | 10 ms | 0 / 0 | „ohne Werk“ bestätigt |

**5 von 5 bestätigt:** Titel, Interpreten und Dauer passen, Cache und Live-Stand sind gleich. Eine zusätzliche Werk-Suche mit Titel und erstem Interpreten ergab bei allen fünf keinen Treffer (ein Werk ohne verknüpften Interpreten kann diese Suche übersehen).

### Beobachtungen aus der Stichprobe
- **Doppelte Titel:** „Wackelkontakt“ (Rang 2 und 33) und „Angels Sippen Mashup“ (Rang 19 und 28) stehen je zweimal mit verschiedenen Spotify-IDs, aber derselben MusicBrainz-Aufnahme in der Liste. Die Nutzung verteilt sich, deshalb weichen die Prioritäten ab (B/C und A/B). Die Kennzahlen zählen beide Einträge.
- **Gemeinsames Werk:** Von den 6 Einträgen „ohne ISWC“ gehören 3 zum selben Werk „Wackelkontakt“ (Original zweimal, ein Remix).
- **Zweite Aufnahme:** Zu „LICHTER AUS“ gibt es eine weitere Aufnahme in MusicBrainz, ebenfalls ohne Werk.
- **ISRC:** Die Chartquelle liefert keine ISRC. Bei 4 der 5 geprüften Aufnahmen ist aber zumindest in MusicBrainz eine hinterlegt.

Weitere Grenzfälle und offene Punkte stehen im [KI-Protokoll](KI_PROTOKOLL.md), Abschnitt „Reviewer-Prüfung“.

## Schnellstart
```
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q                         # erwartet: 53 passed
```
Danach `.env.example` nach `.env` kopieren, Werte eintragen und die Schritte ausführen:

| Schritt | Befehl | Ergebnis |
| --- | --- | --- |
| 1 Profil | `python -m src.s01_profil --datei data/raw/<datei>.csv --datum snapshot_date --land country` | Spalten, Zeitraum, Länder |
| 2 Normalisieren | `python -m src.s02_normalisieren` | data/interim/charts_2025.csv |
| 3 Kandidaten | `python -m src.s03_kandidaten` | Interpreten aus DE-Charts mit Auslandsnutzung |
| 4 Herkunft | `python -m src.s04_herkunft` | Herkunft je Interpret (MusicBrainz) |
| 5 Stichprobe | `python -m src.s05_stichprobe` | eingefrorene Stichprobe + SHA-256 |
| 6 Abgleich | `python -m src.s06_abgleich` | Status und Trefferart je Titel |
| 7 Laden | `python -m src.s07_laden` | Tabellen in MySQL |
| 8 Export | `python -m src.s08_export` | CSV für Tableau und Offline-Modus |
| 9 Gegenprobe | `python -m src.s09_vergleich` | SQL und Python stimmen überein |
| Werkzeug | `python -m src.app` | Oberfläche für den Fachbereich |

### MySQL-Benutzer: auf 127.0.0.1 achten
Vor Schritt 7 in MySQL als Administrator `sql/01_schema.sql`, `sql/02_views.sql` und `sql/03_benutzer.sql` ausführen (Passwörter vorher ändern und in `.env` eintragen).

Die App verbindet sich mit `DB_HOST=127.0.0.1`, `03_benutzer.sql` legt die Benutzer aber als `@'localhost'` an. Je nach MySQL-Einstellung gilt das nicht als dasselbe; dann kommt „Access denied“. In diesem Fall in `03_benutzer.sql` überall `'localhost'` durch `'127.0.0.1'` ersetzen (in `CREATE USER`, `GRANT` und `SHOW GRANTS`) und das Skript erneut ausführen.

## Aufbau
Rohdaten (Kaggle) → pandas (Schritte 1–5) → MusicBrainz (Schritte 4 und 6, mit Cache) → MySQL (Tabellen + Views, Schritt 7) → Tkinter-Oberfläche; CSV-Export für Tableau Public (Dashboard noch nicht verlinkt).
Die Bewertungslogik steht als SQL-View (`sql/02_views.sql`) und zusätzlich in Python (`src/bewertung.py`); Schritt 9 vergleicht beide.

## Grenzen
- Öffentliche Daten (Katalog- vs. Neuheiten-Effekt): MusicBrainz ist gemeinschaftlich gepflegt und unvollständig. Aktuelle Chart-Releases (2024/2025) sind dort meist nur auf Aufnahme-Ebene angelegt (`41/50 ohne Werk`), während ältere Katalogtitel wie „Nur ein Wort“ (2005) vollständig bis zu ISWC und Urhebern verknüpft sind. Die Stichprobe aus aktuellen Chart-Titeln ist bewusst gewählt, um Nutzen, Prozess und Herangehensweise in den Vordergrund zu stellen.
- Näherung über Interpretenherkunft: Durch die Regel „mindestens ein deutscher Interpret“ enthält die Stichprobe auch internationale Kollaborationen (z. B. *Topic* oder *Adam Port* mit internationalen Gastsängern). Zudem ist der Interpret nicht zwingend Urheber (GVL vs. GEMA), und Acts aus Österreich oder der Schweiz gehören in der Regel zur AKM bzw. SUISA (Klärungsfrage K9). Gerade solche Fälle zeigen, wie wichtig klare Kommunikationswege und die Zusammenarbeit zwischen den Fachabteilungen sind.
- Stichprobe: 50 Einträge, nur beschreibend, keine Hochrechnung.
- Ohne ISRC in der Chartquelle wurde jede Aufnahme über Titel und Interpret gesucht (ein Fall von Hand).
- Zeitraum: 2025 ist nur vom 1.1. bis 9.3. abgedeckt (siehe DATENQUELLEN.md).
- Szenario-Rechner: Annahmen des Fachbereichs, keine Ausschüttung. Die Kommission ist mit 5 % vorbelegt (Stand Berichtsjahr 2025); seit 1.1.2026 gilt laut GEMA je Land 0 %, 2 % oder 6 % (siehe data/reference/parameter.csv; eigene Prüfung dieser Sätze noch offen, K2).
- Ausbaumöglichkeit: Ein zweiter Kaggle-Datensatz mit Streams ist noch nicht eingebunden; mit ihm könnte der Szenario-Rechner künftig Euro-Szenarien rechnen.

## Dokumentation
- [ANFORDERUNGEN.md](ANFORDERUNGEN.md) – User Stories mit Akzeptanzkriterien
- [KLAERUNGSPROTOKOLL.md](KLAERUNGSPROTOKOLL.md) – offene Fragen an den Fachbereich
- [NUTZERTEST.md](NUTZERTEST.md) – Test mit Nicht-Technikern und Zeitmessung
- [KI_PROTOKOLL.md](KI_PROTOKOLL.md) – Rollenverteilung, KI-Einsatz, Prüfungen und offene Punkte
- [KURZANLEITUNG.md](KURZANLEITUNG.md) – Bedienung in sechs Schritten
- [GLOSSAR.md](GLOSSAR.md) – Fachbegriffe einfach erklärt
- [DATENQUELLEN.md](DATENQUELLEN.md) – Quellen, Lizenzen, Versionen
<!-- TODO: Link zum Tableau-Dashboard ergänzen -->

## Autor
Dominik-Kay Hantusch · Code unter MIT-Lizenz, Daten nach den Bedingungen der Quellen.

## Danke fürs Lesen
Schön, dass du dir die Zeit genommen hast, bis hierhin zu lesen.
