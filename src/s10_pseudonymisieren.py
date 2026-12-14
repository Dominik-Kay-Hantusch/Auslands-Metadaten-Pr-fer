"""Schritt 10 - Daten pseudonymisieren, bevor sie in ein KI-Werkzeug gehen.

Hin:    python -m src.s10_pseudonymisieren --ein data/export/pruefliste.csv --aus data/ki/pruefliste_pseudo.csv
Zurück: python -m src.s10_pseudonymisieren --zurueck data/ki/antwort.txt

Ersetzt Titel (TRK_...), Interpreten (ART_..., einzeln) und Werk-IDs (WRK_...) durch Tokens.
Weitergegeben werden nur die Spalten aus FREIGEGEBEN. Alles andere fällt weg, vor allem
öffentliche Kennungen (Spotify-ID, ISRC, MBID, ISWC) und Freitexte (regel, notiz).
Grenze: Nutzungszahlen und Datum bleiben. Wer die Chartdaten hat, kann Titel daran erkennen.
Die Zuordnung Token -> Name liegt in data/ki/zuordnung.csv und bleibt auf deinem Rechner.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from . import config, daten
from .pseudonym import Pseudonymisierer

ZUORDNUNG = "zuordnung.csv"
FREIGEGEBEN = [                        # neue Spalten gehen erst hinaus, wenn sie hier stehen
    "rang_stichprobe", "titel", "interpreten", "messgroesse", "nutzung_ausland", "streams_ausland",
    "laender_anzahl", "top_land", "charteintraege_ausland", "erster_charttag", "ist_newcomer",
    "status", "trefferart", "werk_mbid", "urheber_anzahl", "urheber_rollen", "kandidaten_anzahl",
    "cat_id", "schwere", "prioritaet",
]


def schluessel() -> bytes:
    if len(config.PSEUDO_SCHLUESSEL) < 32:
        raise SystemExit("PSEUDO_SCHLUESSEL fehlt oder ist zu kurz. Erzeugen mit:\n"
                         "  python -c \"import secrets; print(secrets.token_hex(32))\"\n"
                         "und in .env eintragen.")
    return config.PSEUDO_SCHLUESSEL.encode("utf-8")


def pseudonymisiere(df: pd.DataFrame, p: Pseudonymisierer, trenner: str) -> pd.DataFrame:
    aus = df[[c for c in df.columns if c in FREIGEGEBEN]].copy()
    aus["titel"] = aus["titel"].map(lambda t: p.ersetze(t, "TRK"))
    aus["interpreten"] = aus["interpreten"].map(
        lambda t: " | ".join(p.ersetze(n, "ART") for n in daten.interpreten_liste(t, trenner)))
    if "werk_mbid" in aus.columns:     # gleiches Werk bleibt erkennbar, die Kennung nicht
        aus["werk_mbid"] = aus["werk_mbid"].map(
            lambda t: ";".join(p.ersetze(w, "WRK") for w in daten.interpreten_liste(t, ";")))
    return aus


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Pseudonymisieren und zurückübersetzen")
    parser.add_argument("--ein", type=Path)
    parser.add_argument("--aus", type=Path)
    parser.add_argument("--zurueck", type=Path, help="Textdatei mit KI-Antwort zurückübersetzen")
    args = parser.parse_args(argv)
    p = Pseudonymisierer(schluessel())
    zuordnung = config.KI / ZUORDNUNG
    if zuordnung.exists():
        p.lade(zuordnung)

    if args.zurueck:
        text, unbekannt = p.zurueck(args.zurueck.read_text(encoding="utf-8"))
        ziel = args.zurueck.with_name(args.zurueck.stem + "_klar.txt")
        ziel.write_text(text, encoding="utf-8")
        print(f"Zurückübersetzt -> {ziel}")
        if unbekannt:
            print(f"ACHTUNG: {len(unbekannt)} unbekannte Tokens (von der KI verändert oder erfunden): "
                  f"{', '.join(sorted(set(unbekannt)))}")
        return

    if not (args.ein and args.aus):
        raise SystemExit("Bitte --ein und --aus angeben (oder --zurueck).")
    df = pd.read_csv(args.ein, dtype=str, keep_default_na=False)
    aus = pseudonymisiere(df, p, config.quelle()["interpreten_trenner"])
    args.aus.parent.mkdir(parents=True, exist_ok=True)
    aus.to_csv(args.aus, index=False)
    p.speichere(zuordnung)
    print(f"{len(aus)} Zeilen pseudonymisiert -> {args.aus}")
    print(f"Zuordnung (nur lokal, nie teilen): {zuordnung}")


if __name__ == "__main__":
    main()
