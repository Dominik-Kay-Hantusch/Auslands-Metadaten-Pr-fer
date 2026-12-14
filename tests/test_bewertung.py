"""Tests für Cat_ID, Schwere und Priorität (src/bewertung.py)."""
from collections import Counter

import pandas as pd

from src.bewertung import bewerte, cat_ids, prioritaet, schwere


def test_ntile_25_titel_fuenf_gleiche_gruppen():
    werte = [(f"t{i:02d}", 100 - i, 0) for i in range(25)]
    c = cat_ids(werte)
    assert Counter(c.values()) == {1: 5, 2: 5, 3: 5, 4: 5, 5: 5}
    assert c["t00"] == 1 and c["t24"] == 5


def test_ntile_27_titel_groessere_gruppen_zuerst():
    werte = [(f"t{i:02d}", 100 - i, 0) for i in range(27)]
    assert sorted(Counter(cat_ids(werte).values()).items()) == [(1, 6), (2, 6), (3, 5), (4, 5), (5, 5)]


def test_ntile_weniger_als_fuenf_titel():
    assert cat_ids([("a", 3, 0), ("b", 2, 0), ("c", 1, 0)]) == {"a": 1, "b": 2, "c": 3}


def test_gleichstand_erst_eintraege_dann_titel_id():
    werte = [("b", 10, 5), ("a", 10, 5), ("c", 10, 9), ("d", 1, 0), ("e", 0, 0)]
    c = cat_ids(werte)
    assert c["c"] == 1 and c["a"] == 2 and c["b"] == 3


def test_schwere():
    assert schwere("VOLLSTAENDIG") == 0
    assert schwere("OHNE_ISWC") == 1
    assert schwere("OHNE_WERK") == 2 and schwere("OHNE_URHEBER") == 2
    assert schwere("NICHT_GEFUNDEN") == 3
    assert schwere("MEHRDEUTIG") is None and schwere(None) is None


def test_prioritaetsmatrix():
    assert prioritaet(1, 3) == "A" and prioritaet(2, 2) == "A"
    assert prioritaet(3, 2) == "B" and prioritaet(4, 3) == "C"
    assert prioritaet(1, 1) == "B" and prioritaet(3, 1) == "C"
    assert prioritaet(1, 0) == "keine"
    assert prioritaet(1, None) == "offen"


def test_titel_ohne_abgleich_ist_offen():
    titel = pd.DataFrame({"titel_id": ["x", "y"], "nutzung_ausland": [10, 5],
                          "charteintraege_ausland": [1, 1]})
    abgleich = pd.DataFrame({"titel_id": ["x"], "status": ["OHNE_WERK"]})
    erg = bewerte(titel, abgleich).set_index("titel_id")
    assert erg.loc["x", "prioritaet"] == "A"
    assert erg.loc["y", "prioritaet"] == "offen"
