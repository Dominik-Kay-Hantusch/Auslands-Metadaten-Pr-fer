"""Tests für die Filterabfrage (src/abfrage.py)."""
import pandas as pd
import pytest

from src.abfrage import baue_abfrage, filtere_dataframe


def test_ohne_filter():
    sql, params = baue_abfrage({"prioritaet": "Alle", "suche": ""})
    assert sql == "SELECT * FROM v_pruefliste ORDER BY rang_stichprobe" and params == {}


def test_eingaben_landen_nur_in_parametern():
    sql, params = baue_abfrage({"prioritaet": "A", "suche": "x' OR 1=1 --"})
    assert "OR 1=1" not in sql and ":suche" in sql and ":prioritaet" in sql
    assert params["prioritaet"] == "A"
    assert params["suche"] == "%x' or 1=1 --%"


def test_prozentzeichen_in_der_suche_werden_maskiert():
    assert baue_abfrage({"suche": "50%"})[1]["suche"] == "%50!%%"


def test_unbekannter_filter_wird_abgelehnt():
    with pytest.raises(ValueError):
        baue_abfrage({"drop_table": "x"})


def test_filtere_dataframe_wie_sql():
    df = pd.DataFrame({
        "rang_stichprobe": [2, 1, 3], "titel": ["Lied B", "Lied A", "Song C"],
        "interpreten": ["X", "Y", "Z"], "prioritaet": ["A", "B", "A"], "cat_id": [1, 1, 2],
        "status": ["OHNE_WERK", "OHNE_ISWC", "NICHT_GEFUNDEN"], "trefferart": ["TEXT", "ISRC", "KEIN_TREFFER"],
        "ist_newcomer": [1, 0, None]})
    assert list(filtere_dataframe(df, {"prioritaet": "A"})["rang_stichprobe"]) == [2, 3]
    assert list(filtere_dataframe(df, {"cat_id": "1"})["rang_stichprobe"]) == [1, 2]
    assert list(filtere_dataframe(df, {"suche": "lied"})["rang_stichprobe"]) == [1, 2]
    assert list(filtere_dataframe(df, {"nur_newcomer": True})["rang_stichprobe"]) == [2]
