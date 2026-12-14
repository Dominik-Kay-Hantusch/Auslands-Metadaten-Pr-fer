# Kurzanleitung für den Fachbereich

**Wofür?** Das Werkzeug zeigt, bei welchen im Ausland gehörten Titeln deutscher Interpreten die Kette Aufnahme → Werk → Urheber in öffentlichen Daten (MusicBrainz) lückenhaft ist – und welche du zuerst prüfen solltest.

## 1. Starten
Doppelklick auf `start.bat` (falls eingerichtet) oder im Projektordner: `python -m src.app`.
Oben steht die Datenquelle: **MySQL** (aktuell) oder **CSV-Schnappschuss** (Offline-Modus, Stand des letzten Exports).
Die Oberfläche liest nur: Du kannst beim Filtern und Ansehen keine Daten verändern.

## 2. Prüfliste lesen
| Spalte | Bedeutung |
| --- | --- |
| Priorität | **A** = zuerst prüfen (viel gehört, große Lücke), dann B, C. „offen“ = Treffer mehrdeutig, „keine“ = Kette vollständig. |
| Cat_ID | 1 = Fünftel mit der meisten Nutzung im Ausland, 5 = mit der wenigsten |
| Status | Wo die Kette reißt: ohne ISWC, ohne Urheber, ohne Werk, nicht gefunden |
| Trefferart | Wie sicher die Aufnahme gefunden wurde |

Zeilen mit Priorität A sind rot hinterlegt, B gelb, „keine“ grün; die Farblegende steht unter der Tabelle. Klick auf eine Spaltenüberschrift sortiert.

**Was bedeutet das?** Die Maus auf eine Überschrift (z. B. Cat_ID) zeigt unten eine kurze Erklärung. Der Knopf **Hilfe & Begriffe** oder **F1** öffnet alle Begriffe in einem eigenen Fenster, das neben der Arbeit offen bleiben kann. Im Detail eines Titels steht unter „Begründung der Einstufung“, warum er diese Priorität hat.

**Schrift zu klein oder zu groß?** **A−** / **A+** oben rechts, oder Strg mit Plus, Minus oder Mausrad; Strg + 0 stellt den Standard wieder her. Die Einstellung gilt für beide Fenster und bleibt gespeichert. Ist das Fenster schmal, verschwinden zuerst Nebenspalten aus der Tabelle; die Statuszeile nennt sie, und ihre Werte stehen weiter im Detail.

## 3. Filtern
Auswahl treffen, dann **Filter anwenden**. **Zurücksetzen** zeigt wieder alle Titel. Die Suche findet Teile von Titeln oder Interpreten.

## 4. Details ansehen
Zeile anklicken: Unten erscheint die Kette mit ISRC, Aufnahme, Werk, ISWC und Urheber-Rollen. **In MusicBrainz öffnen** zeigt den öffentlichen Eintrag.

## 5. Szenario rechnen (nur mit Streamdaten)
Beim aktuellen Datenstand (Chartpunkte, keine Streams) ist der Rechner ausgeschaltet.

Reiter **Szenario**: Erlös pro Stream (niedrig, mittel, hoch), Abzug der Partnergesellschaft und GEMA-Anteil eintragen. Komma oder Punkt sind beide erlaubt. Die Kommission der GEMA ist mit der Obergrenze von 5 % vorbelegt (Transparenzbericht 2025, S. 53). Das Ergebnis ist eine **Spanne unter Annahmen**, keine Ausschüttung.

## 6. Exportieren
**Export CSV** speichert die aktuell gefilterte Liste. Die Datei öffnet sich in Excel mit korrekten Umlauten.

## Wichtig
„Öffentlich nicht nachweisbar“ heißt **nicht** „bei der GEMA nicht erfasst“. Das Werkzeug zeigt, wo sich ein Blick lohnt – die Prüfung selbst bleibt beim Fachbereich.
