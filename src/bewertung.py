"""Bewertungslogik in Python: Cat_ID, Schwere und Priorität.

Dieselbe Logik steht als SQL-View in sql/02_views.sql. Schritt 9 vergleicht beide.
Zwei unabhängige Umsetzungen, die dasselbe Ergebnis liefern, sind ein guter Fehlerschutz.
"""
from __future__ import annotations

import pandas as pd

SCHWERE = {
    "VOLLSTAENDIG": 0,
    "OHNE_ISWC": 1,
    "OHNE_URHEBER": 2,
    "OHNE_WERK": 2,
    "NICHT_GEFUNDEN": 3,
    "MEHRDEUTIG": None,   # erst nach manueller Entscheidung bewertbar
}


def cat_ids(werte: list[tuple[str, float, int]]) -> dict[str, int]:
    """Teilt Titel in fünf gleich große Gruppen nach Nutzung (1 = meiste Nutzung).

    werte: Liste aus (titel_id, nutzung, einträge im Ausland).
    Entspricht NTILE(5) OVER (ORDER BY nutzung DESC, einträge DESC, titel_id) in SQL:
    Bei n Titeln sind die Gruppen höchstens um einen Titel verschieden groß,
    die größeren Gruppen kommen zuerst. Gleichstand lösen Einträge und Titel-ID auf.
    """
    sortiert = sorted(werte, key=lambda x: (-x[1], -x[2], x[0]))
    q, rest = divmod(len(sortiert), 5)
    ergebnis, i = {}, 0
    for gruppe in range(1, 6):
        for _ in range(q + (1 if gruppe <= rest else 0)):
            ergebnis[sortiert[i][0]] = gruppe
            i += 1
    return ergebnis


def schwere(status) -> int | None:
    """0 = vollständig ... 3 = nicht gefunden; None = mehrdeutig oder fehlt."""
    if not isinstance(status, str):
        return None
    return SCHWERE.get(status)


def prioritaet(cat_id: int, schwere_wert: int | None) -> str:
    """Prioritätsmatrix: Nutzung (Cat_ID) x Schwere der Lücke."""
    if schwere_wert is None:
        return "offen"
    if schwere_wert == 0:
        return "keine"
    if schwere_wert >= 2:
        return "A" if cat_id <= 2 else ("B" if cat_id == 3 else "C")
    return "B" if cat_id <= 2 else "C"   # Schwere 1: nur die ISWC fehlt


def bewerte(titel: pd.DataFrame, abgleich: pd.DataFrame) -> pd.DataFrame:
    """Berechnet Cat_ID, Schwere und Priorität für alle Titel der Stichprobe."""
    nutzung = pd.to_numeric(titel["nutzung_ausland"])
    eintraege = pd.to_numeric(titel["charteintraege_ausland"])
    cats = cat_ids(list(zip(titel["titel_id"], nutzung, eintraege)))
    status = dict(zip(abgleich["titel_id"], abgleich["status"]))
    zeilen = []
    for tid in titel["titel_id"]:
        s = schwere(status.get(tid))
        zeilen.append({"titel_id": tid, "cat_id": cats[tid], "schwere": s,
                       "prioritaet": prioritaet(cats[tid], s)})
    return pd.DataFrame(zeilen)
