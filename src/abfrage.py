"""Filter der Oberfläche -> SQL-Abfrage mit Parametern (und dasselbe für den CSV-Modus).

Nutzereingaben landen nie im SQL-Text, sondern immer als Parameter.
Das schützt vor SQL-Injection: Eine Eingabe wie  x' OR 1=1 --  bleibt einfach Text.
"""
from __future__ import annotations

import pandas as pd

GLEICH_FILTER = {"prioritaet": "prioritaet", "cat_id": "cat_id",
                 "status": "status", "trefferart": "trefferart"}
LEER = (None, "", "Alle")


def _escape_like(text: str) -> str:
    """Macht % und _ in der Suche zu normalen Zeichen (Escape-Zeichen ist '!')."""
    return text.replace("!", "!!").replace("%", "!%").replace("_", "!_")


def baue_abfrage(filter_werte: dict) -> tuple[str, dict]:
    """Baut 'SELECT ... WHERE ...' mit benannten Parametern (:name)."""
    bedingungen, params = [], {}
    for schluessel, wert in filter_werte.items():
        if schluessel in GLEICH_FILTER:
            if wert in LEER:
                continue
            bedingungen.append(f"{GLEICH_FILTER[schluessel]} = :{schluessel}")
            params[schluessel] = int(wert) if schluessel == "cat_id" else str(wert)
        elif schluessel == "nur_newcomer":
            if wert:
                bedingungen.append("ist_newcomer = 1")
        elif schluessel == "suche":
            if wert in LEER or not str(wert).strip():
                continue
            bedingungen.append("(LOWER(titel) LIKE :suche ESCAPE '!' "
                               "OR LOWER(interpreten) LIKE :suche ESCAPE '!')")
            params["suche"] = f"%{_escape_like(str(wert).strip().lower())}%"
        else:
            raise ValueError(f"Unbekannter Filter: {schluessel}")
    sql = "SELECT * FROM v_pruefliste"
    if bedingungen:
        sql += " WHERE " + " AND ".join(bedingungen)
    return sql + " ORDER BY rang_stichprobe", params


def filtere_dataframe(df: pd.DataFrame, filter_werte: dict) -> pd.DataFrame:
    """Dieselben Filter für den Offline-Modus (CSV statt Datenbank)."""
    ergebnis = df
    for schluessel, wert in filter_werte.items():
        if schluessel in GLEICH_FILTER:
            if wert in LEER:
                continue
            spalte = ergebnis[GLEICH_FILTER[schluessel]]
            ziel = int(wert) if schluessel == "cat_id" else str(wert)
            ergebnis = ergebnis[(spalte.astype(int) if schluessel == "cat_id" else spalte.astype(str)) == ziel]
        elif schluessel == "nur_newcomer":
            if wert:
                ergebnis = ergebnis[pd.to_numeric(ergebnis["ist_newcomer"], errors="coerce") == 1]
        elif schluessel == "suche":
            if wert in LEER or not str(wert).strip():
                continue
            s = str(wert).strip().lower()
            treffer = (ergebnis["titel"].str.lower().str.contains(s, regex=False)
                       | ergebnis["interpreten"].str.lower().str.contains(s, regex=False))
            ergebnis = ergebnis[treffer]
        else:
            raise ValueError(f"Unbekannter Filter: {schluessel}")
    return ergebnis.sort_values("rang_stichprobe")
