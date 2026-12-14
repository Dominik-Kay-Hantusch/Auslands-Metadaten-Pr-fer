"""Schritt 8 - Views als CSV exportieren (für Tableau und den Offline-Modus der Oberfläche).

Liest mit dem Benutzer pruefer_leser (nur Leserechte).
Ergebnis: data/export/*.csv
Aufruf:  python -m src.s08_export
"""
from __future__ import annotations

import pandas as pd

from . import config

ABFRAGEN = {
    "pruefliste.csv": "SELECT * FROM v_pruefliste ORDER BY rang_stichprobe",
    "kontext_kennzahlen.csv": "SELECT * FROM v_kontext_kennzahlen",
    "laender.csv": "SELECT * FROM v_laender ORDER BY nutzung DESC",
    "auslandseingaenge.csv": "SELECT * FROM v_auslandseingaenge ORDER BY gesamt_teur DESC",
    "titel_land.csv": "SELECT * FROM titel_land ORDER BY titel_id, land",
}


def main(argv: list[str] | None = None) -> None:
    from sqlalchemy import text

    from .db import lese_engine

    config.EXPORT.mkdir(parents=True, exist_ok=True)
    with lese_engine().connect() as verbindung:
        for datei, sql in ABFRAGEN.items():
            df = pd.read_sql(text(sql), verbindung)
            df.to_csv(config.EXPORT / datei, index=False, encoding="utf-8")
            print(f"{datei:<26} {len(df):>4} Zeilen")
    liste = pd.read_csv(config.EXPORT / "pruefliste.csv")
    print("\nPriorität:")
    print(liste["prioritaet"].value_counts().reindex(["A", "B", "C", "offen", "keine"], fill_value=0)
          .to_string())


if __name__ == "__main__":
    main()
