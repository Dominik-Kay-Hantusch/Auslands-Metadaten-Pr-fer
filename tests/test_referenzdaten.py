"""Prüft die Zahlen aus den GEMA-Berichten (data/reference) auf innere Stimmigkeit."""
from pathlib import Path

import pandas as pd

REF = Path(__file__).resolve().parents[1] / "data" / "reference"


def test_summenprobe_ertraege_minus_aufwand_gleich_verteilungssumme():
    k = pd.read_csv(REF / "gema_kennzahlen_2024_2025.csv").set_index("kennzahl")
    for jahr in ("wert_2024", "wert_2025"):
        rest = k.loc["Gesamterträge", jahr] - k.loc["Gesamtaufwendungen", jahr]
        assert abs(rest - k.loc["Verteilungssumme", jahr]) <= 2   # Rundung in T€


def test_auslandseingaenge_zeilen_addieren_sich():
    a = pd.read_csv(REF / "auslandseingaenge_2025.csv")
    teile = a["sparte_a_teur"] + a["sparte_a_vr_teur"] + a["kabel_ausland_teur"]
    assert ((teile - a["gesamt_teur"]).abs() <= 1).all()


def test_auslandseingaenge_spalten_gegen_gedruckte_summen():
    a = pd.read_csv(REF / "auslandseingaenge_2025.csv")
    gedruckt = {"sparte_a_teur": 59020, "sparte_a_vr_teur": 14747,
                "kabel_ausland_teur": 11207, "gesamt_teur": 84973}   # Transparenzbericht S. 53
    erlaubt = 0.5 * (len(a) + 1)     # jede Zeile kann um bis zu 0,5 T€ gerundet sein
    for spalte, summe in gedruckt.items():
        assert abs(a[spalte].sum() - summe) <= erlaubt


def test_parameter_kommission_ausland():
    p = pd.read_csv(REF / "parameter.csv", dtype={"seite": str}).set_index("parameter_id")
    assert p.loc["kommission_ausland", "wert"] == 5
    assert str(p.loc["kommission_ausland", "seite"]) == "53"
