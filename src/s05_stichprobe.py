"""Schritt 5 - Stichprobe ziehen und einfrieren.

Regel (Stichprobenregel v1.0):
- Titel mit mindestens einem beteiligten Interpreten aus Deutschland (Schritt 4),
- Nutzung nur im Ausland (Deutschland und die globale Liste zählen nicht),
- Rang nach Nutzung im Ausland; bei Gleichstand mehr Einträge im Ausland, dann Titel-ID,
- Ränge 1-25 sind Pflicht, 26-50 Reserve.
Die Stichprobe wird eingefroren, BEVOR es Ergebnisse gibt. So lässt sie sich
nicht nachträglich schönrechnen. Ein zweiter Lauf bricht ab (außer mit --neu).
Ergebnis: data/sample/stichprobe_v1.csv, titel_land_v1.csv, stichprobe_v1.sha256
Aufruf:  python -m src.s05_stichprobe
"""
from __future__ import annotations

import argparse
import hashlib
import json

import pandas as pd

from . import config, daten

SPALTEN = ["rang_stichprobe", "titel_id", "titel", "interpreten", "dauer_ms", "isrc", "messgroesse",
           "nutzung_ausland", "streams_ausland", "laender_anzahl", "top_land",
           "charteintraege_ausland", "erster_charttag", "ist_newcomer"]


def erster_nicht_leerer(werte: pd.Series) -> str:
    for w in werte:
        if isinstance(w, str) and w.strip():
            return w.strip()
    return ""


def ziehe_stichprobe(charts: pd.DataFrame, herkunft: pd.DataFrame, erster: pd.DataFrame,
                     datenbeginn: str, q: dict) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    deutsche = set(herkunft.loc[herkunft["land"] == config.HEIMATLAND, "interpret"])
    ausland = charts[~charts["land"].isin(config.AUSGESCHLOSSENE_LAENDER)].copy()
    ist_deutsch = ausland["interpreten"].map(
        lambda t: any(n in deutsche for n in daten.interpreten_liste(t, q["interpreten_trenner"])))
    ausland = ausland[ist_deutsch].copy()
    if ausland.empty:
        raise SystemExit("Keine Titel deutscher Interpreten im Ausland gefunden. "
                         "Schritt 4 (Herkunft) und die Prüfliste kontrollieren.")
    messung = daten.messgroesse(ausland)
    ausland["nutzung"] = daten.nutzung(ausland, q)

    je_land = (ausland.groupby(["titel_id", "land"])
               .agg(nutzung=("nutzung", "sum"), charttage=("datum", "nunique")).reset_index())
    top = (je_land.sort_values(["titel_id", "nutzung", "land"], ascending=[True, False, True])
           .drop_duplicates("titel_id")[["titel_id", "land"]].rename(columns={"land": "top_land"}))
    je_titel = (ausland.groupby("titel_id")
                .agg(titel=("titel", "first"), interpreten=("interpreten", "first"),
                     dauer_ms=("dauer_ms", "max"), isrc=("isrc", erster_nicht_leerer),
                     nutzung_ausland=("nutzung", "sum"), charteintraege_ausland=("datum", "count"),
                     laender_anzahl=("land", "nunique"))
                .reset_index().merge(top, on="titel_id"))
    alle_titel = len(je_titel)

    je_titel = je_titel.sort_values(["nutzung_ausland", "charteintraege_ausland", "titel_id"],
                                    ascending=[False, False, True]).head(config.STICHPROBE_MAX)
    je_titel.insert(0, "rang_stichprobe", range(1, len(je_titel) + 1))
    je_titel["messgroesse"] = messung
    je_titel["streams_ausland"] = je_titel["nutzung_ausland"] if messung == "streams" else pd.NA
    je_titel = je_titel.merge(erster, on="titel_id", how="left")
    stichtag = f"{config.JAHR}-01-01"
    if datenbeginn >= stichtag:
        je_titel["ist_newcomer"] = pd.NA      # Daten beginnen zu spät: unbekannt
    else:
        je_titel["ist_newcomer"] = (je_titel["erster_charttag"] >= stichtag).astype(int)
    je_titel["dauer_ms"] = je_titel["dauer_ms"].astype("Int64")

    titel_land = je_land[je_land["titel_id"].isin(je_titel["titel_id"])].copy()
    titel_land["messgroesse"] = messung
    return je_titel[SPALTEN], titel_land, alle_titel


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Stichprobe ziehen und einfrieren")
    parser.add_argument("--neu", action="store_true", help="vorhandene Stichprobe überschreiben")
    args = parser.parse_args(argv)
    ziel = config.SAMPLE / "stichprobe_v1.csv"
    if ziel.exists() and not args.neu:
        raise SystemExit("Stichprobe v1 ist schon eingefroren. Nur mit --neu überschreiben "
                         "und die Änderung im README begründen.")

    q = config.quelle()
    herkunft = pd.read_csv(config.INTERIM / "interpreten_herkunft.csv", dtype=str, keep_default_na=False)
    erster = pd.read_csv(config.INTERIM / "erster_charttag.csv", dtype=str)
    basis = json.loads((config.INTERIM / "datenbasis.json").read_text(encoding="utf-8"))
    stichprobe, titel_land, alle = ziehe_stichprobe(daten.lade_charts(), herkunft, erster,
                                                    basis["datensatz_von"], q)

    config.SAMPLE.mkdir(parents=True, exist_ok=True)
    stichprobe.to_csv(ziel, index=False)
    titel_land.to_csv(config.SAMPLE / "titel_land_v1.csv", index=False)
    pruefsumme = hashlib.sha256(ziel.read_bytes()).hexdigest()
    (config.SAMPLE / "stichprobe_v1.sha256").write_text(f"{pruefsumme}  stichprobe_v1.csv\n", encoding="utf-8")

    print(f"Titel deutscher Interpreten mit Nutzung im Ausland: {alle}")
    print(f"Stichprobe: {len(stichprobe)} Titel (Pflicht: Ränge 1-{config.STICHPROBE_PFLICHT})")
    if len(stichprobe) < config.STICHPROBE_PFLICHT:
        print("WARNUNG: weniger als 25 Titel. Im README als Grenze vermerken.")
    print(f"Messgröße: {stichprobe['messgroesse'].iloc[0]}")
    print(f"SHA-256: {pruefsumme}")
    print(stichprobe[["rang_stichprobe", "titel", "interpreten", "nutzung_ausland", "top_land"]]
          .head(10).to_string(index=False))


if __name__ == "__main__":
    main()
