"""Schritt 1 - Datenprofil: Was steckt in einer Chartdatei?

Liest die Datei in Teilen (auch mehrere GB passen so in den Arbeitsspeicher)
und zeigt Spalten, Zeilenzahl, Beispielzeilen, Zeitraum und Länder.

Aufruf:
  python -m src.s01_profil --datei data/raw/universal_top_spotify_songs.csv --datum snapshot_date --land country
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

WICHTIGE_BEGRIFFE = ("stream", "isrc", "rank", "date", "country", "region", "artist", "duration", "url", "id")


def profil(datei: Path, datum: str | None = None, land: str | None = None,
           teilgroesse: int = 200_000) -> dict:
    zeilen, spalten, beispiel = 0, None, None
    min_datum = max_datum = None
    laender: set[str] = set()
    for teil in pd.read_csv(datei, chunksize=teilgroesse, dtype=str, keep_default_na=False):
        if spalten is None:
            spalten, beispiel = list(teil.columns), teil.head(3)
        zeilen += len(teil)
        if datum and datum in teil.columns:
            d = pd.to_datetime(teil[datum], errors="coerce").dropna()
            if not d.empty:
                min_datum = d.min() if min_datum is None else min(min_datum, d.min())
                max_datum = d.max() if max_datum is None else max(max_datum, d.max())
        if land and land in teil.columns:
            laender.update(teil[land].unique().tolist())
    return {"zeilen": zeilen, "spalten": spalten or [], "beispiel": beispiel,
            "von": min_datum, "bis": max_datum, "laender": sorted(laender)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Profil einer Chartdatei")
    parser.add_argument("--datei", required=True, type=Path)
    parser.add_argument("--datum", help="Name der Datumsspalte (optional)")
    parser.add_argument("--land", help="Name der Länderspalte (optional)")
    args = parser.parse_args(argv)
    if not args.datei.exists():
        raise SystemExit(f"Datei nicht gefunden: {args.datei}")

    p = profil(args.datei, args.datum, args.land)
    print(f"Datei:  {args.datei.name}")
    print(f"Zeilen: {p['zeilen']:,}".replace(",", "."))
    print("Spalten (<- = wahrscheinlich wichtig):")
    for s in p["spalten"]:
        marker = "  <-" if any(b in s.lower() for b in WICHTIGE_BEGRIFFE) else ""
        print(f"  {s}{marker}")
    print("Beispielzeilen:")
    with pd.option_context("display.max_columns", 12, "display.width", 160):
        print(p["beispiel"])
    if args.datum:
        print(f"Zeitraum: {p['von']:%Y-%m-%d} bis {p['bis']:%Y-%m-%d}" if p["von"] is not None
              else "Zeitraum: Datumsspalte nicht lesbar - Namen prüfen")
    if args.land:
        print(f"Länder ({len(p['laender'])}): {', '.join(str(x) or '(leer)' for x in p['laender'])}")


if __name__ == "__main__":
    main()
