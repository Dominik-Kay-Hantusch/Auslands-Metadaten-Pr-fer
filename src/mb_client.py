"""Kleiner Client für die öffentliche MusicBrainz-API (Webservice Version 2).

Regeln von MusicBrainz, die der Client einhält:
- höchstens etwa eine Anfrage pro Sekunde,
- ein User-Agent mit Name, Version und Kontaktadresse.
Jede Antwort wird in data/cache/musicbrainz gespeichert. Ein zweiter Lauf fragt
nichts doppelt ab und ist dadurch schnell und reproduzierbar.

Probe:  python -m src.mb_client --test "Titel" "Interpret"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config

BASIS_URL = "https://musicbrainz.org/ws/2/"


def phrase(text: str) -> str:
    """Setzt Text für die Suche in Anführungszeichen (Lucene-Syntax)."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class MusicBrainzClient:
    def __init__(self, kontakt: str, cache_ordner: Path, pause: float = 1.1):
        if "@" not in (kontakt or ""):
            raise SystemExit("MB_KONTAKT fehlt in .env. MusicBrainz verlangt eine Kontaktadresse.")
        self.session = requests.Session()
        self.session.headers["User-Agent"] = f"{config.MB_APP}/{config.MB_VERSION} ( {kontakt} )"
        self.session.headers["Accept"] = "application/json"
        self.cache = Path(cache_ordner)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.pause = pause
        self._letzte = 0.0
        self.anfragen = 0

    @classmethod
    def aus_config(cls) -> "MusicBrainzClient":
        return cls(config.MB_KONTAKT, config.CACHE, config.MB_PAUSE_SEKUNDEN)

    def _cache_datei(self, pfad: str, params: dict) -> Path:
        schluessel = pfad + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
        return self.cache / (hashlib.sha256(schluessel.encode("utf-8")).hexdigest() + ".json")

    def hole(self, pfad: str, **params) -> dict | None:
        """GET-Anfrage mit Cache, Pause und Wiederholung bei Überlastung (503)."""
        params = {**params, "fmt": "json"}
        datei = self._cache_datei(pfad, params)
        if datei.exists():
            return json.loads(datei.read_text(encoding="utf-8"))["daten"]
        for versuch in range(8):
            warten = self.pause - (time.monotonic() - self._letzte)
            if warten > 0:
                time.sleep(warten)
            antwort = self.session.get(BASIS_URL + pfad, params=params, timeout=30)
            self._letzte = time.monotonic()
            self.anfragen += 1
            if antwort.status_code in (429, 503):       # überlastet: kurz warten (1, 2, dann 4 s)
                time.sleep(min(2 ** versuch, 4))
                continue
            if antwort.status_code == 404:
                daten = None
            else:
                antwort.raise_for_status()
                daten = antwort.json()
            datei.write_text(json.dumps({
                "abgerufen_am": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "pfad": pfad, "params": params, "daten": daten,
            }, ensure_ascii=False, indent=1), encoding="utf-8")
            return daten
        raise RuntimeError(f"MusicBrainz antwortet nicht: {pfad}. Später erneut starten.")

    # ------------------------------------------------------------ Anfragen
    def suche_interpret(self, name: str) -> dict | None:
        return self.hole("artist", query=f"artist:{phrase(name)}", limit=5)

    def suche_aufnahme(self, titel: str, interpret: str) -> dict | None:
        return self.hole("recording", query=f"recording:{phrase(titel)} AND artist:{phrase(interpret)}",
                         limit=10)

    def isrc(self, isrc: str) -> dict | None:
        return self.hole(f"isrc/{isrc}")

    def aufnahme(self, mbid: str) -> dict | None:
        return self.hole(f"recording/{mbid}", inc="work-rels+artist-credits+isrcs")

    def werk(self, mbid: str) -> dict | None:
        return self.hole(f"work/{mbid}", inc="artist-rels")


def werke_von(aufnahme: dict | None) -> list[dict]:
    """Alle Werke, mit denen eine Aufnahme in MusicBrainz verknüpft ist."""
    if not aufnahme:
        return []
    return [rel["work"] for rel in aufnahme.get("relations", [])
            if rel.get("target-type") == "work" and rel.get("work")]


def urheber_von(werk: dict | None) -> list[tuple[str, str]]:
    """(Rolle, Artist-ID) aller Urheber-Beziehungen eines Werks. Namen speichern wir nicht."""
    if not werk:
        return []
    return [(rel.get("type", ""), (rel.get("artist") or {}).get("id", ""))
            for rel in werk.get("relations", [])
            if rel.get("target-type") == "artist" and rel.get("type") in config.URHEBER_ROLLEN]


def namen_aus_credit(kandidat: dict) -> list[str]:
    """Interpretennamen aus dem 'artist-credit' einer Aufnahme."""
    namen = []
    for teil in kandidat.get("artist-credit", []) or []:
        if isinstance(teil, dict):
            namen.append(teil.get("name") or (teil.get("artist") or {}).get("name", ""))
    return [n for n in namen if n]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MusicBrainz-Probe für einen Titel")
    parser.add_argument("--test", nargs=2, metavar=("TITEL", "INTERPRET"), required=True)
    args = parser.parse_args(argv)
    titel, interpret = args.test
    client = MusicBrainzClient.aus_config()

    suche = client.suche_aufnahme(titel, interpret) or {}
    kandidaten = suche.get("recordings", [])
    print(f"Kandidaten für '{titel}' von '{interpret}': {len(kandidaten)}")
    for k in kandidaten[:3]:
        print(f"  {k.get('id')} | {k.get('title')} | {', '.join(namen_aus_credit(k))} "
              f"| Länge {k.get('length')} ms | Score {k.get('score')}")
    if not kandidaten:
        print("Kein Treffer. Schreibweise prüfen oder anderen Titel testen.")
        return
    details = client.aufnahme(kandidaten[0]["id"])
    werke = werke_von(details)
    print(f"Verknüpfte Werke der ersten Aufnahme: {len(werke)}")
    for w in werke:
        werk = client.werk(w["id"]) or {}
        rollen = sorted({rolle for rolle, _ in urheber_von(werk)})
        print(f"  Werk {w.get('id')} | {w.get('title')} | ISWC {werk.get('iswcs') or '-'} "
              f"| Urheber-Rollen {rollen or '-'}")
    print(f"Anfragen an MusicBrainz: {client.anfragen} (Rest kam aus dem Cache)")


if __name__ == "__main__":
    main()
