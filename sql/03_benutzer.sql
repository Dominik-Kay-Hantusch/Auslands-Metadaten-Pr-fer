-- 03_benutzer.sql - Zwei Benutzer mit unterschiedlichen Rechten (MySQL 8)
-- Ausführen als Administrator (root). VORHER die beiden Passwörter ändern
-- und dieselben Passwörter in die Datei .env eintragen.

CREATE USER IF NOT EXISTS 'pruefer_etl'@'localhost' IDENTIFIED BY 'HIER_PASSWORT_1';
CREATE USER IF NOT EXISTS 'pruefer_leser'@'localhost' IDENTIFIED BY 'HIER_PASSWORT_2';

-- Laden: lesen, einfügen, löschen - aber keine Tabellen anlegen oder ändern
GRANT SELECT, INSERT, UPDATE, DELETE ON metadaten_pruefer.* TO 'pruefer_etl'@'localhost';

-- Oberfläche und Export: nur lesen
GRANT SELECT ON metadaten_pruefer.* TO 'pruefer_leser'@'localhost';

-- Kontrolle
SHOW GRANTS FOR 'pruefer_etl'@'localhost';
SHOW GRANTS FOR 'pruefer_leser'@'localhost';
