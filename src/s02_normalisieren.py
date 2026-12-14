"""Schritt 2 - Chartdaten vereinheitlichen.

Liest die gewählte Quelle (CHARTQUELLE in .env, Beschreibung in config.py) in Teilen
und bringt alle Spalten auf einheitliche Namen. Ergebnis:
  data/interim/charts_2025.csv        alle Chartzeilen des Auswertungsjahres
  data/interim/erster_charttag.csv    erster Charttag je Titel über den ganzen Datensatz
  data/interim/datenbasis.json        Zeitraum, Zeilen, Länder, Messgröße (für das README)
Aufruf:  python -m src.s02_normalisieren
"""
from __future__ import annotations

import json
import re

import pandas as pd

from . import config

TRACK_ID = re.compile(r"track[/:]([A-Za-z0-9]{22})")


def land_code(wert: str, ist_name: bool) -> str:
    """Einheitlicher Ländercode. Leere Angaben bedeuten die globale Liste."""
    text = (wert or "").strip()
    if not text or text.lower() in ("global", "nan"):
        return "GLOBAL"
    if ist_name:
        return config.LAENDERNAMEN.get(text.lower(), text.upper())
    return text.upper()


def titel_id_aus(wert: str) -> str:
    """Spotify-Titel-ID aus einer ID, einem Link oder einer URI."""
    treffer = TRACK_ID.search(wert or "")
    return treffer.group(1) if treffer else (wert or "").strip()


def normalisiere_teil(teil: pd.DataFrame, q: dict) -> pd.DataFrame:
    def spalte(name: str) -> pd.Series:
        quelle = q["spalten"].get(name)
        if quelle is None:
            return pd.Series([""] * len(teil), index=teil.index, dtype="object")
        if quelle not in teil.columns:
            raise SystemExit(f"Spalte '{quelle}' fehlt in der Datei. "
                             "Passe QUELLEN in src/config.py an (siehe Profil aus Schritt 1).")
        return teil[quelle].astype("object")

    datum = pd.to_datetime(spalte("datum"), errors="coerce")
    out = pd.DataFrame({
        "datum": datum.dt.strftime("%Y-%m-%d"),
        "land": spalte("land").map(lambda w: land_code(w, q["land_ist_name"])),
        "rang": pd.to_numeric(spalte("rang"), errors="coerce"),
        "titel_id": spalte("titel_id").map(titel_id_aus),
        "titel": spalte("titel").map(lambda t: (t or "").strip()),
        "interpreten": spalte("interpreten").map(lambda t: (t or "").strip()),
        "dauer_ms": pd.to_numeric(spalte("dauer_ms"), errors="coerce"),
        "streams": pd.to_numeric(spalte("streams"), errors="coerce"),
        "isrc": spalte("isrc").map(lambda t: (t or "").strip().upper()),
    })
    out = out.dropna(subset=["datum", "rang"])
    out = out[out["titel_id"] != ""].copy()
    out["rang"] = out["rang"].astype(int)
    return out


def main(argv: list[str] | None = None) -> None:
    q = config.quelle()
    if not q["datei"].exists():
        raise SystemExit(f"Datei fehlt: {q['datei']}. Bitte von Kaggle laden und in data/raw ablegen.")
    config.INTERIM.mkdir(parents=True, exist_ok=True)

    jahr_teile, erste, zeilen_gesamt = [], [], 0
    beginn = ende = None
    for teil in pd.read_csv(q["datei"], chunksize=200_000, dtype=str, keep_default_na=False):
        for spalte, wert in q["filter"].items():
            teil = teil[teil[spalte] == wert]
        norm = normalisiere_teil(teil, q)
        if norm.empty:
            continue
        zeilen_gesamt += len(norm)
        beginn = norm["datum"].min() if beginn is None else min(beginn, norm["datum"].min())
        ende = norm["datum"].max() if ende is None else max(ende, norm["datum"].max())
        erste.append(norm.groupby("titel_id")["datum"].min())
        jahr_teile.append(norm[norm["datum"].str.startswith(str(config.JAHR))])

    if not jahr_teile:
        raise SystemExit("Keine Zeilen gelesen. Filter und Spaltennamen in config.py prüfen.")
    charts = pd.concat(jahr_teile, ignore_index=True)
    if charts.empty:
        raise SystemExit(f"Keine Zeilen aus {config.JAHR}. Zeitraum der Datei prüfen (Schritt 1).")
    erster = pd.concat(erste).groupby(level=0).min().rename("erster_charttag").reset_index()
    erster.columns = ["titel_id", "erster_charttag"]

    messgroesse = "streams" if charts["streams"].notna().any() else "chartpunkte"
    charts.to_csv(config.INTERIM / f"charts_{config.JAHR}.csv", index=False)
    erster.to_csv(config.INTERIM / "erster_charttag.csv", index=False)
    basis = {
        "quelle": config.CHARTQUELLE, "datei": q["datei"].name,
        "datensatz_von": beginn, "datensatz_bis": ende, "zeilen_gesamt": zeilen_gesamt,
        "jahr": config.JAHR, "jahr_von": charts["datum"].min(), "jahr_bis": charts["datum"].max(),
        "zeilen_jahr": len(charts), "laender_jahr": sorted(charts["land"].unique().tolist()),
        "messgroesse": messgroesse,
    }
    (config.INTERIM / "datenbasis.json").write_text(json.dumps(basis, indent=2, ensure_ascii=False),
                                                    encoding="utf-8")
    print(f"Zeilen im Datensatz: {zeilen_gesamt:,}".replace(",", "."))
    print(f"Datensatz: {beginn} bis {ende}")
    print(f"Zeilen {config.JAHR}: {len(charts):,}".replace(",", ".")
          + f"  ({basis['jahr_von']} bis {basis['jahr_bis']})")
    print(f"Länder {config.JAHR}: {len(basis['laender_jahr'])}")
    print(f"Messgröße: {messgroesse}")


if __name__ == "__main__":
    main()
