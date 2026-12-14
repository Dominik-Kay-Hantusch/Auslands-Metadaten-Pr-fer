"""Schritt 4 - Herkunft der Interpreten über MusicBrainz bestimmen.

Automatisch übernommen wird nur ein eindeutiger Treffer (gleicher Name, Suchwert >= 90,
Land bekannt). Alles andere landet in data/manuell/herkunft_pruefen.csv.
Dort trägst du in 'land_entscheidung' DE, XX (anderes Land) oder UNKLAR ein und
startest den Schritt erneut. Gespeicherte Antworten machen den zweiten Lauf schnell.
Ergebnis: data/interim/interpreten_herkunft.csv
Aufruf:  python -m src.s04_herkunft
"""
from __future__ import annotations

import pandas as pd

from . import config
from .matching import bewerte_interpret_suche
from .mb_client import MusicBrainzClient

PRUEF_SPALTEN = ["interpret", "auslandsnutzung", "vorschlag_mbid", "vorschlag_name",
                 "vorschlag_land", "land_entscheidung", "notiz"]


def lade_manuelle(pfad) -> pd.DataFrame:
    if not pfad.exists():
        return pd.DataFrame(columns=PRUEF_SPALTEN)
    return pd.read_csv(pfad, dtype=str, keep_default_na=False)


def main(argv: list[str] | None = None, client=None) -> None:
    pfad_kand = config.INTERIM / "interpreten_kandidaten.csv"
    if not pfad_kand.exists():
        raise SystemExit("Bitte zuerst: python -m src.s03_kandidaten")
    kand = pd.read_csv(pfad_kand, dtype={"interpret": str}, keep_default_na=False)
    pruef_pfad = config.MANUELL / "herkunft_pruefen.csv"
    manuell = lade_manuelle(pruef_pfad)
    entschieden = {r.interpret: r for r in manuell.itertuples()
                   if r.land_entscheidung.strip().upper() in ("DE", "XX", "UNKLAR")}
    client = client or MusicBrainzClient.aus_config()

    ergebnisse, offen = [], []
    for i, row in enumerate(kand.itertuples(), 1):
        if row.interpret in entschieden:
            e = entschieden[row.interpret]
            land = e.land_entscheidung.strip().upper()
            ergebnisse.append({"interpret": row.interpret, "mb_artist_id": e.vorschlag_mbid,
                               "land": "" if land == "UNKLAR" else land, "score": "",
                               "entscheidung": "MANUELL"})
            continue
        bewertung = bewerte_interpret_suche(row.interpret, client.suche_interpret(row.interpret))
        ergebnisse.append({"interpret": row.interpret, **{k: bewertung[k] for k in
                           ("mb_artist_id", "land", "score", "entscheidung")}})
        if bewertung["entscheidung"] == "UNKLAR":
            offen.append({"interpret": row.interpret, "auslandsnutzung": row.auslandsnutzung,
                          "vorschlag_mbid": bewertung["mb_artist_id"],
                          "vorschlag_name": bewertung["mb_name"],
                          "vorschlag_land": bewertung["land"], "land_entscheidung": "", "notiz": ""})
        if i % 10 == 0:
            print(f"  {i}/{len(kand)} Interpreten geprüft")

    herkunft = pd.DataFrame(ergebnisse)
    herkunft.to_csv(config.INTERIM / "interpreten_herkunft.csv", index=False)

    # Prüfliste: frühere Entscheidungen behalten, neue offene Fälle anhängen
    bisher = manuell[manuell["interpret"].isin(entschieden.keys())]
    neu = pd.DataFrame(offen, columns=PRUEF_SPALTEN)
    pruef = pd.concat([bisher, neu], ignore_index=True)
    pruef["auslandsnutzung"] = pd.to_numeric(pruef["auslandsnutzung"], errors="coerce")
    pruef = pruef.sort_values("auslandsnutzung", ascending=False)
    config.MANUELL.mkdir(parents=True, exist_ok=True)
    pruef.to_csv(pruef_pfad, index=False)

    zaehlung = herkunft["land"].replace("", "unklar").value_counts()
    print(f"Interpreten: {len(herkunft)} | aus {config.HEIMATLAND}: {int(zaehlung.get(config.HEIMATLAND, 0))}"
          f" | unklar: {int(zaehlung.get('unklar', 0))}")
    print(f"Offene Fälle zum Prüfen: {len(neu)} -> {pruef_pfad}")


if __name__ == "__main__":
    main()
