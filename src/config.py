"""Zentrale Einstellungen des Projekts.

Alles, was sich zwischen Rechnern unterscheidet (Passwörter, Kontaktadresse,
Schlüssel), steht in der Datei .env. Diese Datei kommt nie ins Repository.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# ---------------------------------------------------------------- Ordner
DATA = ROOT / "data"
RAW = DATA / "raw"                       # Rohdaten von Kaggle (nicht im Repository)
INTERIM = DATA / "interim"               # Zwischenergebnisse (nicht im Repository)
CACHE = DATA / "cache" / "musicbrainz"   # gespeicherte API-Antworten (nicht im Repository)
MANUELL = DATA / "manuell"               # deine manuellen Entscheidungen (im Repository)
SAMPLE = DATA / "sample"                 # eingefrorene Stichprobe
EXPORT = DATA / "export"                 # CSV für Tableau und den Offline-Modus
REFERENCE = DATA / "reference"           # Zahlen aus den GEMA-Berichten
KI = DATA / "ki"                         # pseudonymisierte Dateien für KI-Prüfungen

# ---------------------------------------------------------------- Fachliche Regeln
JAHR = 2025                    # Auswertungsjahr
HEIMATLAND = "DE"              # Interpreten aus diesem Land bilden die Stichprobe
STICHPROBE_MAX = 50            # so viele Titel werden abgeglichen (Ränge 1-50)
STICHPROBE_PFLICHT = 25        # Ränge 1-25 sind Pflicht, 26-50 Reserve
AUSGESCHLOSSENE_LAENDER = {HEIMATLAND, "GLOBAL"}   # zählen nicht als Ausland

# ---------------------------------------------------------------- Chartquellen
# CHARTQUELLE in .env wählt eine der beiden Beschreibungen unten aus.
CHARTQUELLE = os.getenv("CHARTQUELLE", "B").strip().upper()

QUELLEN = {
    # Kaggle: "Top Spotify Songs in 73 Countries (Daily Updated)" - Ränge, keine Streams
    "B": {
        "datei": RAW / "universal_top_spotify_songs.csv",
        "spalten": {
            "datum": "snapshot_date",
            "land": "country",
            "rang": "daily_rank",
            "titel_id": "spotify_id",
            "titel": "name",
            "interpreten": "artists",
            "dauer_ms": "duration_ms",
            "streams": None,
            "isrc": None,
        },
        "listenlaenge": 50,
        "interpreten_trenner": ", ",
        "land_ist_name": False,
        "filter": {},
    },
    # Kaggle: "Spotify Charts Daily Updated" - Streams. SPALTEN NACH DEM PROFIL (Schritt 1) ANPASSEN!
    "A": {
        "datei": RAW / "spotify_charts.csv",
        "spalten": {
            "datum": "date",
            "land": "region",
            "rang": "rank",
            "titel_id": "url",
            "titel": "title",
            "interpreten": "artist",
            "dauer_ms": None,
            "streams": "streams",
            "isrc": None,
        },
        "listenlaenge": 200,
        "interpreten_trenner": ", ",
        "land_ist_name": True,
        "filter": {"chart": "top200"},
    },
}


def quelle() -> dict:
    """Gibt die Beschreibung der gewählten Chartquelle zurück."""
    if CHARTQUELLE not in QUELLEN:
        raise SystemExit(f"CHARTQUELLE={CHARTQUELLE} ist unbekannt. Erlaubt: {', '.join(QUELLEN)}")
    return QUELLEN[CHARTQUELLE]


# Ländernamen (wie Spotify sie schreibt) -> ISO-Code. Nur nötig, wenn land_ist_name=True.
LAENDERNAMEN = {
    "global": "GLOBAL", "argentina": "AR", "australia": "AU", "austria": "AT",
    "belarus": "BY", "belgium": "BE", "bolivia": "BO", "brazil": "BR",
    "bulgaria": "BG", "canada": "CA", "chile": "CL", "colombia": "CO",
    "costa rica": "CR", "czech republic": "CZ", "czechia": "CZ", "denmark": "DK",
    "dominican republic": "DO", "ecuador": "EC", "egypt": "EG", "el salvador": "SV",
    "estonia": "EE", "finland": "FI", "france": "FR", "germany": "DE",
    "greece": "GR", "guatemala": "GT", "honduras": "HN", "hong kong": "HK",
    "hungary": "HU", "iceland": "IS", "india": "IN", "indonesia": "ID",
    "ireland": "IE", "israel": "IL", "italy": "IT", "japan": "JP",
    "kazakhstan": "KZ", "latvia": "LV", "lithuania": "LT", "luxembourg": "LU",
    "malaysia": "MY", "mexico": "MX", "morocco": "MA", "netherlands": "NL",
    "new zealand": "NZ", "nicaragua": "NI", "nigeria": "NG", "norway": "NO",
    "pakistan": "PK", "panama": "PA", "paraguay": "PY", "peru": "PE",
    "philippines": "PH", "poland": "PL", "portugal": "PT", "romania": "RO",
    "saudi arabia": "SA", "singapore": "SG", "slovakia": "SK", "south africa": "ZA",
    "south korea": "KR", "spain": "ES", "sweden": "SE", "switzerland": "CH",
    "taiwan": "TW", "thailand": "TH", "turkey": "TR", "ukraine": "UA",
    "united arab emirates": "AE", "united kingdom": "GB", "united states": "US",
    "uruguay": "UY", "venezuela": "VE", "vietnam": "VN",
}

# ---------------------------------------------------------------- MusicBrainz
MB_APP = "auslands-metadaten-pruefer"
MB_VERSION = "1.0"
MB_KONTAKT = os.getenv("MB_KONTAKT", "").strip()
MB_PAUSE_SEKUNDEN = 1.1        # MusicBrainz erlaubt etwa eine Anfrage pro Sekunde
URHEBER_ROLLEN = {"composer", "lyricist", "writer", "librettist"}

# ---------------------------------------------------------------- Datenbank
DB = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "name": os.getenv("DB_NAME", "metadaten_pruefer"),
    "etl_user": os.getenv("DB_ETL_USER", "pruefer_etl"),
    "etl_passwort": os.getenv("DB_ETL_PASSWORT", ""),
    "lese_user": os.getenv("DB_LESE_USER", "pruefer_leser"),
    "lese_passwort": os.getenv("DB_LESE_PASSWORT", ""),
}

PSEUDO_SCHLUESSEL = os.getenv("PSEUDO_SCHLUESSEL", "").strip()

# ---------------------------------------------------------------- Anzeige-Texte
# In Daten und SQL stehen kurze Codes, in der Oberfläche lesbare Texte.
STATUS_LABEL = {
    "VOLLSTAENDIG": "vollständig",
    "OHNE_ISWC": "ohne ISWC",
    "OHNE_URHEBER": "ohne Urheber",
    "OHNE_WERK": "ohne Werk",
    "NICHT_GEFUNDEN": "nicht gefunden",
    "MEHRDEUTIG": "mehrdeutig",
}
TREFFER_LABEL = {
    "ISRC": "ISRC exakt",
    "TEXT_DAUER": "Titel + Interpret + Dauer",
    "TEXT": "Titel + Interpret",
    "MANUELL": "von Hand entschieden",
    "MEHRDEUTIG": "mehrdeutig",
    "KEIN_TREFFER": "kein Treffer",
}
