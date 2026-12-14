"""Kleine Hilfsfunktionen, die mehrere Schritte gemeinsam nutzen."""
from __future__ import annotations

import pandas as pd

from . import config


def interpreten_liste(text: str, trenner: str = ", ") -> list[str]:
    """Zerlegt 'A, B' in ['A', 'B']. Leere Teile fallen weg."""
    if not isinstance(text, str):
        return []
    return [teil.strip() for teil in text.split(trenner) if teil.strip()]


def chartpunkte(rang: pd.Series, listenlaenge: int) -> pd.Series:
    """Platz 1 bekommt die meisten Punkte, der letzte Platz einen Punkt.

    Beispiel Top 50: Platz 1 = 50 Punkte, Platz 50 = 1 Punkt. Summiert über alle
    Tage und Länder ergibt das ein Maß für die Nutzung, wenn keine Streams vorliegen.
    """
    return (listenlaenge + 1 - rang).clip(lower=1)


def lade_charts() -> pd.DataFrame:
    """Liest die vereinheitlichten Chartdaten aus Schritt 2."""
    pfad = config.INTERIM / f"charts_{config.JAHR}.csv"
    if not pfad.exists():
        raise SystemExit(f"{pfad} fehlt. Bitte zuerst: python -m src.s02_normalisieren")
    charts = pd.read_csv(pfad, dtype=str, keep_default_na=False)
    charts["rang"] = pd.to_numeric(charts["rang"], errors="coerce").astype("Int64")
    charts["dauer_ms"] = pd.to_numeric(charts["dauer_ms"], errors="coerce")
    charts["streams"] = pd.to_numeric(charts["streams"], errors="coerce")
    return charts


def messgroesse(charts: pd.DataFrame) -> str:
    """'streams', wenn die Quelle Streams liefert, sonst 'chartpunkte'."""
    return "streams" if charts["streams"].notna().any() else "chartpunkte"


def nutzung(charts: pd.DataFrame, quelle: dict) -> pd.Series:
    """Nutzung je Chartzeile: Streams, wenn vorhanden, sonst Chartpunkte."""
    if messgroesse(charts) == "streams":
        return charts["streams"].fillna(0).astype("int64")
    return chartpunkte(charts["rang"].astype("int64"), quelle["listenlaenge"])
