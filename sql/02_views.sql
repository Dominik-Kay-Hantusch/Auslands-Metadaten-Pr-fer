-- 02_views.sql - Bewertungslogik und Auswertungen als Views (MySQL 8)
-- Ausführen als Administrator nach 01_schema.sql.

USE metadaten_pruefer;

-- Prüfliste: Cat_ID (Fünftel nach Nutzung), Schwere der Lücke und Priorität je Titel.
-- NTILE(5) teilt die Titel in fünf gleich große Gruppen, 1 = meiste Nutzung im Ausland.
DROP VIEW IF EXISTS v_pruefliste;
CREATE VIEW v_pruefliste AS
WITH basis AS (
  SELECT t.titel_id, t.rang_stichprobe, t.titel, t.interpreten, t.isrc, t.messgroesse,
         t.nutzung_ausland, t.streams_ausland, t.laender_anzahl, t.top_land,
         t.charteintraege_ausland, t.erster_charttag, t.ist_newcomer,
         a.status, a.trefferart, a.aufnahme_mbid, a.aufnahme_titel, a.werk_mbid, a.iswc,
         a.urheber_anzahl, a.urheber_rollen, a.kandidaten_anzahl, a.regel, a.notiz,
         NTILE(5) OVER (ORDER BY t.nutzung_ausland DESC, t.charteintraege_ausland DESC,
                        t.titel_id) AS cat_id
  FROM titel t
  LEFT JOIN abgleich a ON a.titel_id = t.titel_id
),
mit_schwere AS (
  SELECT b.*,
         CASE b.status
           WHEN 'VOLLSTAENDIG'   THEN 0
           WHEN 'OHNE_ISWC'      THEN 1
           WHEN 'OHNE_URHEBER'   THEN 2
           WHEN 'OHNE_WERK'      THEN 2
           WHEN 'NICHT_GEFUNDEN' THEN 3
           ELSE NULL
         END AS schwere
  FROM basis b
)
SELECT m.*,
       CASE
         WHEN m.schwere IS NULL THEN 'offen'
         WHEN m.schwere = 0 THEN 'keine'
         WHEN m.schwere >= 2 AND m.cat_id <= 2 THEN 'A'
         WHEN m.schwere >= 2 AND m.cat_id = 3 THEN 'B'
         WHEN m.schwere >= 2 THEN 'C'
         WHEN m.cat_id <= 2 THEN 'B'
         ELSE 'C'
       END AS prioritaet
FROM mit_schwere m;

-- Kennzahlen 2024 -> 2025 mit Veränderung (bei Prozentwerten nur in Prozentpunkten)
DROP VIEW IF EXISTS v_kontext_kennzahlen;
CREATE VIEW v_kontext_kennzahlen AS
SELECT kennzahl, einheit, wert_2024, wert_2025,
       wert_2025 - wert_2024 AS veraenderung_absolut,
       CASE WHEN einheit = '%' THEN NULL
            ELSE ROUND(100.0 * (wert_2025 - wert_2024) / wert_2024, 1)
       END AS veraenderung_prozent,
       quelle, seite
FROM ref_kennzahl;

-- Nutzung der Stichprobe je Land
DROP VIEW IF EXISTS v_laender;
CREATE VIEW v_laender AS
SELECT land,
       COUNT(DISTINCT titel_id) AS titel_anzahl,
       SUM(nutzung) AS nutzung,
       MAX(messgroesse) AS messgroesse
FROM titel_land
GROUP BY land;

-- Auslandseingänge 2025 mit Anteil am Gesamtbetrag
DROP VIEW IF EXISTS v_auslandseingaenge;
CREATE VIEW v_auslandseingaenge AS
SELECT gesellschaft, land, sparte_a_teur, sparte_a_vr_teur, kabel_ausland_teur, gesamt_teur,
       ROUND(100.0 * gesamt_teur / (SELECT SUM(gesamt_teur) FROM ref_auslandseingang), 1)
         AS anteil_prozent,
       seite
FROM ref_auslandseingang;
