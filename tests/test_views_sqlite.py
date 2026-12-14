"""Prüft die SQL-Views gegen die Python-Logik, ohne MySQL (SQLite als Ersatz).

Die MySQL-Befehle werden dafür minimal angepasst (Zeichensatz, Engine).
Window Functions, CTEs und CASE verhalten sich in beiden Datenbanken gleich.
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.abfrage import baue_abfrage
from src.bewertung import bewerte

ROOT = Path(__file__).resolve().parents[1]


def mysql_zu_sqlite(sql: str) -> str:
    sql = re.sub(r"(?im)^\s*CREATE DATABASE.*?;\s*$", "", sql)
    sql = re.sub(r"(?im)^\s*USE\s+\w+;\s*$", "", sql)
    for muster in (r"ENGINE=\w+", r"DEFAULT CHARSET=\w+", r"CHARACTER SET \w+", r"COLLATE \w+"):
        sql = re.sub(muster, "", sql)
    return sql


def lade_schema(verbindung: sqlite3.Connection) -> None:
    for datei in ("01_schema.sql", "02_views.sql"):
        verbindung.executescript(mysql_zu_sqlite((ROOT / "sql" / datei).read_text(encoding="utf-8")))


STATUS = ["VOLLSTAENDIG", "OHNE_ISWC", "OHNE_URHEBER", "OHNE_WERK", "NICHT_GEFUNDEN", "MEHRDEUTIG"]


@pytest.fixture
def db():
    verbindung = sqlite3.connect(":memory:")
    lade_schema(verbindung)
    titel = pd.DataFrame({
        "titel_id": [f"id{i:02d}" for i in range(12)], "rang_stichprobe": range(1, 13),
        "titel": [f"Titel {i}" for i in range(12)], "interpreten": ["Beispiel Band"] * 12,
        "messgroesse": "chartpunkte", "nutzung_ausland": [1000, 900, 900, 800, 700, 600, 500, 400, 300, 200, 100, 50],
        "laender_anzahl": 2, "top_land": "AT", "charteintraege_ausland": [5, 9, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        "ist_newcomer": [1, 0] * 6})
    titel.to_sql("titel", verbindung, if_exists="append", index=False)
    abgleich = pd.DataFrame({"titel_id": [f"id{i:02d}" for i in range(11)],      # id11 ohne Abgleich
                             "status": [STATUS[i % 6] for i in range(11)], "trefferart": "TEXT",
                             "urheber_anzahl": 0})
    abgleich.to_sql("abgleich", verbindung, if_exists="append", index=False)
    yield verbindung, titel, abgleich
    verbindung.close()


def test_view_und_python_rechnen_gleich(db):
    verbindung, titel, abgleich = db
    sql = pd.read_sql("SELECT titel_id, cat_id, prioritaet FROM v_pruefliste", verbindung)
    python = bewerte(titel, abgleich)
    vergleich = sql.merge(python, on="titel_id", suffixes=("_sql", "_py"))
    assert len(vergleich) == 12
    assert (vergleich["cat_id_sql"] == vergleich["cat_id_py"]).all()
    assert (vergleich["prioritaet_sql"] == vergleich["prioritaet_py"]).all()


def test_ntile_gruppengroessen(db):
    verbindung, _, _ = db
    groessen = pd.read_sql("SELECT cat_id, COUNT(*) AS n FROM v_pruefliste GROUP BY cat_id", verbindung)
    assert list(groessen["n"]) == [3, 3, 2, 2, 2]


def test_filterabfrage_mit_parametern(db):
    verbindung, _, _ = db
    sql, params = baue_abfrage({"prioritaet": "A", "suche": "titel"})
    zeilen = pd.read_sql(sql, verbindung, params=params)
    assert len(zeilen) > 0 and (zeilen["prioritaet"] == "A").all()


def test_suche_ist_sicher_gegen_injektion(db):
    verbindung, _, _ = db
    sql, params = baue_abfrage({"suche": "x' OR 1=1 --"})
    assert pd.read_sql(sql, verbindung, params=params).empty


def test_kontext_und_auslandseingaenge(db):
    verbindung, _, _ = db
    ref = ROOT / "data" / "reference"
    pd.read_csv(ref / "gema_kennzahlen_2024_2025.csv").to_sql("ref_kennzahl", verbindung,
                                                              if_exists="append", index=False)
    pd.read_csv(ref / "auslandseingaenge_2025.csv").to_sql("ref_auslandseingang", verbindung,
                                                           if_exists="append", index=False)
    k = pd.read_sql("SELECT * FROM v_kontext_kennzahlen", verbindung).set_index("kennzahl")
    assert k.loc["Gesamterträge", "veraenderung_prozent"] == pytest.approx(0.4)
    assert k.loc["Gesamtaufwendungen", "veraenderung_prozent"] == pytest.approx(-5.3)
    assert pd.isna(k.loc["Kostensatz", "veraenderung_prozent"])        # Prozentpunkte, kein %
    a = pd.read_sql("SELECT * FROM v_auslandseingaenge", verbindung)
    assert a["anteil_prozent"].sum() == pytest.approx(100, abs=0.5)
