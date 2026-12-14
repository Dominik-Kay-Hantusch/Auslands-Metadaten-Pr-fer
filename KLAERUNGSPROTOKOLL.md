# Klärungsprotokoll

Fragen, die ich einem Fachbereich für Auslandserträge stellen würde. Bis zur Antwort gilt die genannte Annahme.
Die Annahmen und die Priorisierungsregeln (Cat_ID, Schwere, Priorität) verantworte ich; der Fachbereich kann sie ändern.
Die Rollen sind Funktionsbeschreibungen, keine Abteilungsnamen der GEMA. Gespräche mit Urhebern oder Testpersonen kennzeichne ich als solche, nie als Gespräche mit GEMA-Stakeholdern.

| Nr. | Frage (an wen) | Hängt davon ab | Annahme bis zur Klärung | Umgang im Werkzeug | Status | Antwort, Datum, Quelle |
| --- | --- | --- | --- | --- | --- | --- |
| K1 | Wie prüft der Fachbereich, ob Partnergesellschaften GEMA-Werke erkennen? (Auslandserträge) | Bedeutung des Lückenstatus | Öffentliche Lücke = Anlass zum Prüfen, kein Beleg für fehlende Zahlung | Beschriftung „öffentlich nicht nachweisbar“ | offen | |
| K2 | Welche Kommission gilt für Zahlungen, die ab 2026 für Nutzungen aus 2025 eingehen, und gibt es weitere Abzüge? Öffentlich bekannt: bis zu 5 % laut Transparenzbericht 2025 (S. 53); laut GEMA-Hilfeseite bis Ende 2025 Sparte A 5 %, A VR 2 %, seit 1.1.2026 je Land 0 %, 2 % oder 6 %. (Auslandserträge, Rechnungswesen) | Szenario-Formel | nur die Kommission; Standard 5 % (Stand 2025), für 2026 Satz des Landes eintragen | Feld „Kommission der GEMA“, änderbar; Sätze in data/reference/parameter.csv | offen | |
| K3 | Wie hoch sind die Kostenabzüge der Partnergesellschaften, und wo ist das geregelt? (Auslandserträge) | Szenario-Formel | Eingabe des Fachbereichs | Feld „Abzug der Partnergesellschaft“ | offen | |
| K4 | Mit welchen Kennungen werden Aufnahme, Werk und Urheber im Auslandsgeschäft verbunden (ISRC, ISWC, weitere)? (Dokumentation) | Statusregeln | ISRC → Werk → ISWC → Urheber | Regeln im Zuordnungsprotokoll | offen | |
| K5 | Welche Länder sind für Auslandserträge am wichtigsten, und passt das zu Chartdaten? (Auslandserträge) | Kontext, Filter | Gegenüberstellung, kein Zusammenhang belegt | Tableau: Länder der Stichprobe neben Auslandseingängen | offen | |
| K6 | Ab welcher Nutzung ist ein Titel prüfrelevant: Fünftel der Stichprobe oder feste Schwellen? (Auslandserträge) | Cat_ID | Fünftel (NTILE 5) | Grenzen in der Prüfliste sichtbar | offen | |
| K7 | Stehen die Auslandseingänge auf S. 53 vor oder nach der Kommission von bis zu 5 %? (Rechnungswesen) | Kontext 84.973 T€ | offen | nur als Richtung gezeigt | offen | |
| K8 | Warum fehlen SACEM und SDRM in der Eingangstabelle (S. 53), und wie hängt das mit der Zentrallizenzierung zusammen (Fußnote S. 55)? (Auslandserträge) | Kontext | Tabellen nicht direkt vergleichbar | kein Saldo je Land | offen | |
| K9 | Ist „deutscher Interpret“ eine brauchbare Näherung für GEMA-Repertoire, oder gibt es eine bessere öffentliche? (Dokumentation) | Stichprobe | Näherung, offen benannt | Hinweis im README | offen | |
