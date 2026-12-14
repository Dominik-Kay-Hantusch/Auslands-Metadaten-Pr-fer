"""Schritt 9 - Gegenprobe: Rechnen SQL-View und Python dasselbe?

Vergleicht Cat_ID und Priorität aus data/export/pruefliste.csv (SQL)
mit der Python-Umsetzung in src/bewertung.py.
Aufruf:  python -m src.s09_vergleich
"""
from __future__ import annotations

import sys

import pandas as pd

from . import bewertung, config


def vergleiche(export: pd.DataFrame, titel: pd.DataFrame, abgleich: pd.DataFrame) -> pd.DataFrame:
    erwartet = bewertung.bewerte(titel, abgleich)
    sql = export[["titel_id", "cat_id", "prioritaet"]].copy()
    sql["cat_id"] = sql["cat_id"].astype(int)
    tabelle = sql.merge(erwartet, on="titel_id", suffixes=("_sql", "_python"), how="outer")
    tabelle["gleich"] = ((tabelle["cat_id_sql"] == tabelle["cat_id_python"])
                         & (tabelle["prioritaet_sql"] == tabelle["prioritaet_python"]))
    return tabelle


def main(argv: list[str] | None = None) -> None:
    export = pd.read_csv(config.EXPORT / "pruefliste.csv", dtype={"titel_id": str})
    titel = pd.read_csv(config.SAMPLE / "stichprobe_v1.csv", dtype={"titel_id": str})
    abgleich = pd.read_csv(config.INTERIM / "abgleich.csv", dtype={"titel_id": str})
    tabelle = vergleiche(export, titel, abgleich)
    gleich = int(tabelle["gleich"].sum())
    print(f"SQL und Python stimmen überein: {gleich}/{len(tabelle)}")
    if gleich != len(tabelle):
        print(tabelle[~tabelle["gleich"]].to_string(index=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
