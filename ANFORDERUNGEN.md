# Anforderungen als User Stories

Rolle in allen Stories: Sachbearbeiter:in im Bereich Auslandserträge (angenommene Rolle, keine echte Stakeholder-Aussage).
Nachweise mit „Nutzertest“ sind geplant; der Test steht noch aus ([NUTZERTEST.md](NUTZERTEST.md)).

| Nr. | User Story | Akzeptanzkriterien | Nachweis |
| --- | --- | --- | --- |
| US1 | Als Sachbearbeiter:in möchte ich Titel nach Priorität filtern, damit ich mit den wichtigsten Fällen beginne. | Filter „A“ zeigt nur Priorität A. Die Zahl der Titel steht in der Statuszeile. „Zurücksetzen“ zeigt wieder alle. | Nutzertest A1, test_abfrage.py |
| US2 | Als Sachbearbeiter:in möchte ich je Titel die Kette Aufnahme → Werk → ISWC → Urheber sehen, damit ich die Lücke verstehe. | Die Detailansicht zeigt ISRC, Aufnahme, Werk, ISWC, Zahl und Rollen der Urheber, Trefferart und Regel. Ein Knopf öffnet den MusicBrainz-Eintrag. | Nutzertest A2 |
| US3 | Als Sachbearbeiter:in möchte ich sehen, wie sicher ein Treffer ist, damit ich unsichere Fälle zuerst kontrolliere. | Die Trefferart steht in der Tabelle und ist filterbar. Mehrdeutige Treffer haben Priorität „offen“. | test_matching.py |
| US4 | Als Sachbearbeiter:in möchte ich Szenarien mit eigenen Annahmen rechnen, damit ich Prioritäten abwägen kann. | Eingaben mit Komma funktionieren. Das Ergebnis erscheint als Spanne (niedrig, mittel, hoch). Belegte und angenommene Werte sind getrennt gekennzeichnet. Ohne Streamdaten ist der Rechner aus. | test_szenario.py, Nutzertest A3 |
| US5 | Als Sachbearbeiter:in möchte ich die gefilterte Liste exportieren, damit ich sie weitergeben kann. | Export als CSV mit dem aktuellen Filter; Umlaute bleiben in Excel lesbar. | Nutzertest A4 |
| US6 | Als Sachbearbeiter:in möchte ich auch ohne Datenbank arbeiten, damit eine Störung die Arbeit nicht stoppt. | Ist MySQL nicht erreichbar, lädt das Werkzeug den CSV-Schnappschuss und zeigt „Offline-Modus“ an. | Laden bei nicht erreichbarer Datenbank geprüft (14.12.2026, ohne Sichtprüfung der Anzeige); test_abfrage.py |
| US7 | Als Datenschutz-verantwortliche Person möchte ich, dass Namen vor einer KI-Prüfung ersetzt werden, damit keine Klarnamen das Haus verlassen. | Namen werden zu festen Tokens. Die Zuordnung bleibt lokal. Unbekannte Tokens in einer KI-Antwort werden gemeldet. | test_pseudonym.py |
| US8 | Als Fachbereichsleitung möchte ich nachvollziehbare Zahlen, damit ich den Ergebnissen trauen kann. | Jede Berichtszahl hat Quelle und Seite. Summenprobe und Spaltensummen sind als Tests hinterlegt. SQL und Python liefern dieselbe Bewertung. | test_referenzdaten.py, s09_vergleich |
