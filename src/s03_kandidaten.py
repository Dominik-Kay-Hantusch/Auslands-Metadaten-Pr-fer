"""Schritt 3 - Kandidaten: Interpreten aus den deutschen Charts, deren Titel auch im Ausland laufen.

Nur diese Interpreten fragen wir in Schritt 4 bei MusicBrainz nach ihrer Herkunft.
Das spart Anfragen. Grenze: Ein deutscher Titel, der nur im Ausland chartet, fehlt.
Ergebnis: data/interim/interpreten_kandidaten.csv
Aufruf:  python -m src.s03_kandidaten
"""
from __future__ import annotations

import pandas as pd

from . import config, daten


def kandidaten(charts: pd.DataFrame, q: dict) -> pd.DataFrame:
    in_de = set(charts.loc[charts["land"] == config.HEIMATLAND, "titel_id"])
    ausland = charts[~charts["land"].isin(config.AUSGESCHLOSSENE_LAENDER)
                     & charts["titel_id"].isin(in_de)].copy()
    if ausland.empty:
        return pd.DataFrame(columns=["interpret", "titel_anzahl", "auslandsnutzung"])
    ausland["nutzung"] = daten.nutzung(ausland, q)
    je_titel = ausland.groupby("titel_id").agg(nutzung=("nutzung", "sum"),
                                               interpreten=("interpreten", "first"))
    zeilen = [{"interpret": name, "titel_id": tid, "nutzung": int(r.nutzung)}
              for tid, r in je_titel.iterrows()
              for name in daten.interpreten_liste(r.interpreten, q["interpreten_trenner"])]
    tabelle = (pd.DataFrame(zeilen).groupby("interpret")
               .agg(titel_anzahl=("titel_id", "nunique"), auslandsnutzung=("nutzung", "sum"))
               .reset_index()
               .sort_values(["auslandsnutzung", "interpret"], ascending=[False, True]))
    return tabelle


def main(argv: list[str] | None = None) -> None:
    q = config.quelle()
    tabelle = kandidaten(daten.lade_charts(), q)
    ziel = config.INTERIM / "interpreten_kandidaten.csv"
    tabelle.to_csv(ziel, index=False)
    print(f"Kandidaten: {len(tabelle)} Interpreten -> {ziel}")
    print(tabelle.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
