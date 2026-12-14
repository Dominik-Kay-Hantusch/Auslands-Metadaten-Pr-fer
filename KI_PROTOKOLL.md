# KI-Protokoll

KI (Claude) ist in diesem Projekt kontrollierter Sparringspartner und Review-Instanz: Sie liefert Entwürfe, Recherche-Vorschläge und Befunde. Entschieden und verantwortet wird von mir.

## Rollenverteilung
| Thema | Bei mir (Projektverantwortung) | KI (Claude, Claude Code) |
| --- | --- | --- |
| Fragestellung, Fachlogik, Priorisierungsregeln | festlegen und verantworten | Sparring |
| Code und Tests | über die Übernahme entscheiden | Entwürfe und Fehlerkorrekturen |
| Herkunft einzelner Interpreten | Vorschläge übernehmen oder ändern | Recherche mit Quelle je Fall |
| Review | über Befunde entscheiden | Befunde liefern |
| Abnahme | liegt bei mir (Nutzertest noch offen) | keine |

## Grundsätze
- **Datensparsamkeit:** nur öffentliche Quellen ([DATENQUELLEN.md](DATENQUELLEN.md)), keine internen oder vertraulichen Daten. Öffentliche Titel- und Interpretennamen wurden in einzelnen Schritten im Klartext verarbeitet; die Spalte „Eingabe“ weist das aus.
- **Pseudonymisierung:** `python -m src.s10_pseudonymisieren` ersetzt Namen vor einer KI-Prüfung durch Tokens und entfernt öffentliche Kennungen (mit Tests; Restrisiko siehe R2).
- **Prüfung:** gegen eine Quelle oder einen Test. Wo meine eigene Kontrolle noch fehlt, steht es in der Zeile und unter „Offene eigene Prüfungen“.

## Einsätze
Testzahlen in den Zeilen sind die Stände zum jeweiligen Zeitpunkt; aktuell 53.

| Datum | Aufgabe | Werkzeug | Eingabe (pseudonymisiert?) | Vorschlag der KI | Wie geprüft | Entscheidung |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11/12 | Sparring zu Vorgehen und Umsetzung | Claude | öffentliche Berichte, keine Personendaten | Entwürfe für Projektplan, Anleitung, Skripte und Tests | jede Datei ausgeführt, Tests laufen lassen, Zahlen gegen den Bericht geprüft | angepasst und übernommen (Stand: Version 1.0-rc1) |
| 2026-11 | Aussage zur Kommission auf Auslandseingänge | Claude | Transparenzbericht | Formulierung „Tabelle vor der Kommission“ | Abgleich mit S. 53: Der Bericht sagt das nicht | korrigiert: „vor oder nach ist offen“ (K7) |
| 2026-12 | Kommission ab 2026 ergänzen | Claude | öffentliche GEMA-Hilfeseite | Sätze 0 % / 2 % / 6 % je Land in data/reference/parameter.csv | Quelle selbst öffnen und Werte vergleichen (noch zu tun) | offen, bis selbst geprüft (K2) |
| 2026-12-14 | Fehler im Abgleich (s06): „&“ fehlte im Suchtext, Titel wurden fälschlich nicht gefunden; dazu Handentscheidung für Rang 21 „Sjonglerer“ | Claude Code | Code und öffentliche MusicBrainz-Daten (nicht pseudonymisiert: Titel und Interpretennamen) | Such-String in src/s06_abgleich.py behält „&“ (src/matching.py unverändert); Aufnahme 3679873d für „Bausa & Baloosh“ eintragen | s06 neu gelaufen: nur Ränge 18, 21, 29 geändert, je von „nicht gefunden“ auf „ohne Werk“; eigene Kontrolle in MusicBrainz noch offen. Zusätzlich Unit-Test tests/test_abgleich.py: „&“ kommt bei der Titelsuche an | übernommen |
| 2026-12 | MusicBrainz-Client (src/mb_client.py): Wiederholung bei Überlastung | Claude Code | Code, keine Daten | bei HTTP 429/503 bis zu 8 Versuche, Wartezeit 1 s, 2 s, dann je 4 s; jede erfolgreiche Antwort in den Cache | Unit-Test tests/test_mb_client.py (503, 503, 200: Pausen 1 und 2 s, zweiter Abruf aus dem Cache). Nicht wiederholt werden Zeitüberschreitungen, Verbindungsfehler und 500/502/504 | übernommen |
| 2026-12-14 | Herkunft der offenen Interpreten (s04): 52 offene Fälle plus 1 Korrektur eines automatischen Treffers (Luciano) = 53 Einzelfallentscheidungen außerhalb der Automatik | Claude Code | Interpretennamen, öffentliche Daten aus MusicBrainz, Wikidata und Websuche (nicht pseudonymisiert) | je Fall DE, XX oder UNKLAR mit Quelle in data/manuell/herkunft_pruefen.csv: DE 27, XX 18, UNKLAR 8. Luciano: Der automatische Treffer war ein Reggae-Sänger (JM), richtig ist der deutsche Rapper (DE) | s04-Log: 52 offene Fälle; bei 53/53 passt der Link in der Notiz zur MBID; 53/53 stehen so in interpreten_herkunft.csv. Eigene inhaltliche Kontrolle der Quellen noch offen. Unsicher: WizTheMc (in Kapstadt geboren), YAKARY (nur eine Boulevardquelle). 41 weitere DE-Treffer kamen automatisch und wurden nicht einzeln geprüft | übernommen; eigene Quellenkontrolle offen |
| 2026-12-14 | Pseudonymisierung (s10), Review und 5er-Stichprobe | Claude Code | pseudonymisierte Datei, daneben Klartextdateien und MusicBrainz (nicht pseudonymisiert) | Befunde im Abschnitt unten; Stichprobe in README.md unter „Qualitätskontrolle“ | Skriptprüfungen, s09 (50/50), pytest (49 passed), MusicBrainz live und Cache | offene Befunde siehe unten |
| 2026-12-14 | Audit vor dem ersten Commit: Doku-Aussagen, Kennzahlen, Datenschutz | Claude Code | Projektdateien und lokale Chartdaten (Titel und Interpreten im Klartext); Zugangsdaten nur vom Programm genutzt, nicht angezeigt | Rollenverteilung ergänzt, widersprüchliche Aussagen korrigiert, Lizenz der Chartquelle nachgetragen | pytest (53 passed); Status und Prioritäten getrennt vom Projektcode nachgerechnet, Live-View und CSV-Export je 50/50; Lese-Benutzer hat nur SELECT; Offline-Rückfall bei nicht erreichbarer Datenbank | gesichtet und übernommen |

## Offene eigene Prüfungen
- Kommissionssätze ab 2026 auf der GEMA-Hilfeseite vergleichen (K2).
- Ränge 18, 21 und 29 selbst in MusicBrainz ansehen.
- Quellen der 53 Herkunftsentscheidungen inhaltlich prüfen, zuerst WizTheMc und YAKARY.
- Reviewer-Befunde R6, R7 und R10 (unten).

## Reviewer-Prüfung vom 14.12.2026

Geprüft: data/ki/pruefliste_pseudo.csv, sql/02_views.sql, src/matching.py.

| Nr. | Wo | Befund | Stand |
| --- | --- | --- | --- |
| R1 | pruefliste_pseudo.csv | Alle 50 Titel und alle Interpreten in den Namensspalten sind Tokens. Aber: In der Spalte `regel` steht bei Rang 21 die Handentscheidung mit zwei Interpretennamen im Klartext. Das widerspricht dem Zweck der Pseudonymisierung. | **behoben am 14.12.2026:** s10 gibt nur noch freigegebene Spalten aus, `regel` und `notiz` fallen weg. Test in tests/test_pseudonym.py (pytest: 50 passed); neu erzeugte Datei ohne Klarnamen |
| R2 | pruefliste_pseudo.csv | `titel_id` (Spotify-ID, 50 Zeilen), `aufnahme_mbid` (49), `werk_mbid` (8) und `iswc` (1) bleiben stehen. Darüber lässt sich jeder Titel öffentlich nachschlagen, die Tokens allein schützen also nicht. | **behoben am 14.12.2026:** diese Kennungen (und `isrc`) fallen weg, `werk_mbid` wird zu WRK-Tokens. Restrisiko: Nutzungszahlen und Datum bleiben; wer die Chartdaten hat, kann Titel daran erkennen |
| R3 | pruefliste_pseudo.csv | Zwei Titel kommen doppelt vor (gleicher Token, gleiche Aufnahme, verschiedene Spotify-ID): „Angels Sippen Mashup“ Rang 19 (A) und 28 (B), „Wackelkontakt“ Rang 2 (B) und 33 (C). Dieselbe Aufnahme hat damit zwei Prioritäten; zusammen hätte das Mashup 737 Punkte und läge in Cat_ID 2 (A). | dokumentiert; Stichprobe bleibt eingefroren |
| R4 | 02_views.sql | NTILE(5) trennt hart: Rang 20 (433 Punkte) ist A, Rang 21 (426) ist B. An den Grenzen 10/11, 20/21, 30/31 und 40/41 gibt es keinen Gleichstand, die Titel-ID entscheidet dort also nichts. | so gewollt |
| R5 | 02_views.sql | Schwere 2 und 3 ergeben dieselbe Priorität. „offen“ umfasst sowohl mehrdeutige als auch noch nicht abgeglichene Titel (derzeit 0). SQL und Python stimmen 50/50 überein. | so gewollt, bekannt |
| R6 | matching.py | Versions-Lücken: „Song (Club Mix)“ gilt als „Song“ („mix“ fehlt in VERSIONS_HINWEISE); „Wenn der Himmel weint“ und „… 2“ erreichen 0,955 (≥ 0,90); Titel nur aus Klammern wie „(Intro)“ und „(Outro)“ werden leer und damit gleich (1,0). Interpret und Dauer filtern zusätzlich. In den 49 zugeordneten Aufnahmetiteln ist kein solcher Fall zu sehen. | **offen** |
| R7 | matching.py | `status_aus_kette` meldet VOLLSTAENDIG auch dann, wenn Urheber an einem Werk und die ISWC an einem anderen hängen. Derzeit hat kein Titel mehrere Werke. | **offen** |
| R8 | 03_benutzer.sql | Das Skript legt die Benutzer als `@'localhost'` an, die lokale Datenbank führt den Lese-Benutzer aber als `@'127.0.0.1'`. | Hinweis in README.md; Skript unverändert |
| R9 | s06_abgleich.py | Trefferart „Titel + Interpret + Dauer“ auch dann, wenn die Aufnahme in MusicBrainz keine Dauer hat (Rang 39 „Rote Flaggen“), die Dauer also nie verglichen wurde. | **behoben am 14.12.2026:** dann „Titel + Interpret“. Test in tests/test_abgleich.py (pytest: 51 passed); s06 nur aus dem Cache neu erzeugt, außer dem Abrufzeitpunkt änderte sich nur diese Zelle; s07, s08, s09 (50/50) und s10 nachgezogen |
| R10 | s06_abgleich.py | `abgerufen_am` hält den Zeitpunkt des Laufs fest, nicht den des Abrufs. Nach einem Lauf aus dem Cache ist der ursprüngliche Abrufzeitpunkt nur noch im Cache zu sehen. | **offen** |
