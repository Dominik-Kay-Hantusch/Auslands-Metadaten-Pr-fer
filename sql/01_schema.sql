-- 01_schema.sql - Tabellen des Auslands-Metadaten-Prüfers (MySQL 8)
-- Ausführen als Administrator (root) in MySQL Workbench: Datei öffnen, Blitz-Symbol klicken.
-- Achtung: Das Skript löscht vorhandene Tabellen und legt sie neu an.

CREATE DATABASE IF NOT EXISTS metadaten_pruefer CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE metadaten_pruefer;

DROP VIEW IF EXISTS v_pruefliste;
DROP VIEW IF EXISTS v_kontext_kennzahlen;
DROP VIEW IF EXISTS v_laender;
DROP VIEW IF EXISTS v_auslandseingaenge;
DROP TABLE IF EXISTS titel_land;
DROP TABLE IF EXISTS abgleich;
DROP TABLE IF EXISTS titel;
DROP TABLE IF EXISTS ref_auslandseingang;
DROP TABLE IF EXISTS ref_parameter;
DROP TABLE IF EXISTS ref_kennzahl;

-- Kennzahlen aus den GEMA-Berichten 2024/2025 (nur Kontext, keine Verknüpfung mit Titeln)
CREATE TABLE ref_kennzahl (
  kennzahl   VARCHAR(60)   NOT NULL PRIMARY KEY,
  einheit    VARCHAR(10)   NOT NULL,
  wert_2024  DECIMAL(14,2) NOT NULL,
  wert_2025  DECIMAL(14,2) NOT NULL,
  quelle     VARCHAR(160)  NOT NULL,
  seite      VARCHAR(20)   NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Belegte Parameter für den Szenario-Rechner (mit Quelle und Seite)
CREATE TABLE ref_parameter (
  parameter_id VARCHAR(40)   NOT NULL PRIMARY KEY,
  name         VARCHAR(120)  NOT NULL,
  wert         DECIMAL(10,4) NOT NULL,
  einheit      VARCHAR(10)   NOT NULL,
  quelle       VARCHAR(160)  NOT NULL,
  seite        VARCHAR(20)   NULL,
  hinweis      VARCHAR(255)  NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Auslandseingänge 2025 je Partnergesellschaft (Transparenzbericht S. 53), in T€
CREATE TABLE ref_auslandseingang (
  gesellschaft       VARCHAR(80) NOT NULL PRIMARY KEY,
  land               VARCHAR(60) NULL,
  sparte_a_teur      INT NOT NULL,
  sparte_a_vr_teur   INT NOT NULL,
  kabel_ausland_teur INT NOT NULL,
  gesamt_teur        INT NOT NULL,
  seite              VARCHAR(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Stichprobe: Titel deutscher Interpreten mit Nutzung im Ausland
CREATE TABLE titel (
  titel_id               VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL PRIMARY KEY,
  rang_stichprobe        INT NOT NULL,
  titel                  VARCHAR(300) NOT NULL,
  interpreten            VARCHAR(500) NOT NULL,
  dauer_ms               INT NULL,
  isrc                   VARCHAR(15) NULL,
  messgroesse            VARCHAR(12) NOT NULL,   -- 'streams' oder 'chartpunkte'
  nutzung_ausland        BIGINT NOT NULL,
  streams_ausland        BIGINT NULL,
  laender_anzahl         INT NOT NULL,
  top_land               VARCHAR(8) NOT NULL,
  charteintraege_ausland INT NOT NULL,
  erster_charttag        DATE NULL,
  ist_newcomer           TINYINT NULL            -- 1 = erstmals 2025 in den Charts, NULL = unbekannt
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Nutzung je Titel und Land (nur Ausland)
CREATE TABLE titel_land (
  titel_id    VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  land        VARCHAR(8)  NOT NULL,
  nutzung     BIGINT      NOT NULL,
  charttage   INT         NOT NULL,
  messgroesse VARCHAR(12) NOT NULL,
  PRIMARY KEY (titel_id, land),
  FOREIGN KEY (titel_id) REFERENCES titel (titel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Ergebnis des MusicBrainz-Abgleichs (keine Urhebernamen, nur Anzahl und Rollen)
CREATE TABLE abgleich (
  titel_id          VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL PRIMARY KEY,
  status            VARCHAR(20)  NOT NULL,   -- VOLLSTAENDIG, OHNE_ISWC, OHNE_URHEBER, OHNE_WERK, NICHT_GEFUNDEN, MEHRDEUTIG
  trefferart        VARCHAR(20)  NOT NULL,   -- ISRC, TEXT_DAUER, TEXT, MANUELL, MEHRDEUTIG, KEIN_TREFFER
  aufnahme_mbid     CHAR(36)     NULL,
  aufnahme_titel    VARCHAR(300) NULL,
  werk_mbid         VARCHAR(400) NULL,       -- mehrere Werke mit ';' getrennt
  iswc              VARCHAR(200) NULL,
  urheber_anzahl    INT          NOT NULL,
  urheber_rollen    VARCHAR(100) NULL,
  kandidaten_anzahl INT          NULL,
  regel             VARCHAR(200) NULL,
  abgerufen_am      VARCHAR(25)  NULL,
  notiz             VARCHAR(500) NULL,
  FOREIGN KEY (titel_id) REFERENCES titel (titel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
