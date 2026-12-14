"""Schritt 7 - Alle Tabellen in MySQL laden (mit dem Benutzer pruefer_etl).

Lädt Referenzdaten, Stichprobe und Abgleich in einer Transaktion:
Entweder kommt alles an oder nichts. Vorher werden die alten Zeilen gelöscht,
abhängige Tabellen zuerst (wegen der Fremdschlüssel).
Aufruf:  python -m src.s07_laden
"""
from __future__ import annotations

import pandas as pd

from . import config

TABELLEN = {
    "ref_kennzahl": (lambda: config.REFERENCE / "gema_kennzahlen_2024_2025.csv",
                     ["kennzahl", "einheit", "wert_2024", "wert_2025", "quelle", "seite"]),
    "ref_parameter": (lambda: config.REFERENCE / "parameter.csv",
                      ["parameter_id", "name", "wert", "einheit", "quelle", "seite", "hinweis"]),
    "ref_auslandseingang": (lambda: config.REFERENCE / "auslandseingaenge_2025.csv",
                            ["gesellschaft", "land", "sparte_a_teur", "sparte_a_vr_teur",
                             "kabel_ausland_teur", "gesamt_teur", "seite"]),
    "titel": (lambda: config.SAMPLE / "stichprobe_v1.csv",
              ["titel_id", "rang_stichprobe", "titel", "interpreten", "dauer_ms", "isrc", "messgroesse",
               "nutzung_ausland", "streams_ausland", "laender_anzahl", "top_land",
               "charteintraege_ausland", "erster_charttag", "ist_newcomer"]),
    "titel_land": (lambda: config.SAMPLE / "titel_land_v1.csv",
                   ["titel_id", "land", "nutzung", "charttage", "messgroesse"]),
    "abgleich": (lambda: config.INTERIM / "abgleich.csv",
                 ["titel_id", "status", "trefferart", "aufnahme_mbid", "aufnahme_titel", "werk_mbid",
                  "iswc", "urheber_anzahl", "urheber_rollen", "kandidaten_anzahl", "regel",
                  "abgerufen_am", "notiz"]),
}
LOESCHEN = ["titel_land", "abgleich", "titel", "ref_auslandseingang", "ref_parameter", "ref_kennzahl"]
LADEN = ["ref_kennzahl", "ref_parameter", "ref_auslandseingang", "titel", "titel_land", "abgleich"]


def lies_tabelle(name: str) -> pd.DataFrame:
    pfad_fabrik, spalten = TABELLEN[name]
    pfad = pfad_fabrik()
    if not pfad.exists():
        raise SystemExit(f"{pfad} fehlt. Vorherige Schritte prüfen.")
    df = pd.read_csv(pfad, dtype=str, keep_default_na=False)[spalten]
    df = df.astype(object)
    return df.where(df != "", None)        # leere Felder -> NULL in MySQL


def main(argv: list[str] | None = None) -> None:
    from sqlalchemy import text

    from .db import etl_engine

    daten = {name: lies_tabelle(name) for name in LADEN}
    with etl_engine().begin() as verbindung:           # eine Transaktion
        for name in LOESCHEN:
            verbindung.execute(text(f"DELETE FROM {name}"))
        for name in LADEN:
            daten[name].to_sql(name, verbindung, if_exists="append", index=False,
                               method="multi", chunksize=500)
    with etl_engine().connect() as verbindung:
        for name in LADEN:
            anzahl = verbindung.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            print(f"{name:<22} {anzahl:>5} Zeilen")


if __name__ == "__main__":
    main()
