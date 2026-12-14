# Datenquellen

| Quelle | Wofür | Lizenz / Bedingungen | Version / Stand | Im Repository? |
| --- | --- | --- | --- | --- |
| GEMA Transparenzbericht 2025 | Auslandseingänge (S. 53), Kommission (S. 53), Kostenquoten (S. 41–42), nicht verteilbare Beträge (S. 49) | öffentliche Veröffentlichung | Geschäftsjahr 2025 | nur abgeleitete Zahlen in data/reference |
| GEMA Lagebericht 2025 (mit Testat) | Aufwendungen, Risikobericht | öffentliche Veröffentlichung | Geschäftsjahr 2025 | nein |
| GEMA „Zahlen auf einen Blick“ 2025, Infoblatt 2025 | Kennzahlen 2024/2025 | öffentliche Veröffentlichung | 2025 | nur abgeleitete Zahlen |
| Kaggle: [Top Spotify Songs in 73 Countries](https://www.kaggle.com/datasets/asaniczka/top-spotify-songs-in-73-countries-daily-updated) (asaniczka) | Chartränge je Land | ODC Attribution License (ODC-By), laut Kaggle-Seite (abgerufen 14.12.2026) | Datei mit Stand bis 2025-03-09 (online inzwischen neuer) | Rohdaten nein |
| Kaggle: Spotify Charts Daily Updated (gonzalopezgil) | Streams je Land (falls vorhanden) | laut Kaggle-Seite CC BY-SA 4.0; nicht geprüft | nicht verwendet (Quelle B gewählt) | nein |
| MusicBrainz API | Aufnahme, Werk, ISWC, Urheber-Rollen | Kerndaten CC0 | Abrufzeit je Antwort im Cache | Cache nein |
| GEMA-Hilfeseite „Welche Abzüge werden von den Erträgen vorgenommen?“ | Kommission auf Auslandseinnahmen bis Ende 2025 und ab 1.1.2026 | öffentliche Webseite | abgerufen 1.12.2026 | nur abgeleitete Werte in data/reference/parameter.csv |
| GEMA-Website „International“ (Musikurheber → Tantiemen) | neue Auslandsverteilung ab 1.4.2027, ICE Share Picture | öffentliche Webseite | abgerufen 1.12.2026 | nein, nur Kontext |

## Datenprofil
- Gewählte Quelle: B – Kaggle „Top Spotify Songs in 73 Countries“ (asaniczka), Datei universal_top_spotify_songs.csv, 1.800.525 Zeilen
- Zeitraum im Datensatz: 2023-10-18 bis 2025-03-09
- Zeitraum 2025: 2025-01-01 bis 2025-03-09 (245.020 Zeilen)
- Länder 2025: 72 Länder plus die globale Liste (GLOBAL zählt nicht als Ausland)
- Messgröße: Chartpunkte (Rang 1 = 50 Punkte, Rang 50 = 1 Punkt); die Quelle enthält keine Streams
- Abgleichweg: Titel und Interpret (die Quelle enthält keine ISRC)

### Go/No-Go (Prüfpunkt P1): Go
- 2025-Daten liegen aus 72 Ländern vor.
- Die MusicBrainz-Probe (14.12.2026, Titel „Fata Morgana“, Nina Chuba) liefert ein verknüpftes Werk mit den Urheber-Rollen composer und lyricist. Eine ISWC ist an diesem Werk nicht hinterlegt.
- Grenzen: 2025 ist nur vom 1. Januar bis 9. März abgedeckt, also kein volles Jahr. Ohne Streams bleibt der Szenario-Rechner ausgeschaltet.

## Stichprobe
- Datei: data/sample/stichprobe_v1.csv, SHA-256: `c02543487d09f84a3445c4db7c3b4dff528a56848f8ac0959707924a639c8d08` (auch in data/sample/stichprobe_v1.sha256)
- Weitergabe: Vorsorglich (Lizenz, Datensparsamkeit) kommen die Chart-CSVs nicht ins Repository (data/sample/*.csv und data/export/*.csv stehen in .gitignore). Enthalten sind nur die Prüfsumme und abgeleitete Werte (Kennzahlen in der Doku, Nutzung je Interpret in data/manuell). Neu erzeugen lassen sie sich aus den Rohdaten mit den Schritten im README; die Prüfsumme passt nur bei derselben Datensatzversion.

## Hinweis zur Datenqualität
Die Gesamtaufwendungen 2025 stehen einmal mit 188.247 T€ (Tabelle „Auf einen Blick“) und einmal mit 188.248 T€ (Lagebericht, Transparenzbericht S. 42) in den Berichten. Der Unterschied ist Rundung. Verwendet wird 188.248 T€, weil diese Zahl zur ausgewiesenen Veränderung von −10.456 T€ passt.
