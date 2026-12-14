"""Pseudonymisierung: Namen durch feste Kürzel (Tokens) ersetzen.

Warum keine normale Verschlüsselung? Sie erzeugt für denselben Namen jedes Mal
einen anderen Text. Dann kann niemand mehr gruppieren oder Tabellen verknüpfen.
Ein HMAC-Token ist dagegen immer gleich, solange der geheime Schlüssel gleich bleibt.
Ohne Schlüssel lässt sich der Name nicht durch Ausprobieren zurückrechnen.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import re
import unicodedata
from pathlib import Path

TOKEN_MUSTER = re.compile(r"\b(?:ART|TRK|WRK)_[0-9a-f]{12}\b")


def normalisiere(name: str) -> str:
    """Gleiche Schreibweise für gleiche Namen: Unicode-Normalform, Leerzeichen, Groß/klein."""
    text = unicodedata.normalize("NFC", name or "").strip()
    return re.sub(r"\s+", " ", text).casefold()


def token(name: str, schluessel: bytes, praefix: str = "ART") -> str:
    """Erzeugt z. B. 'ART_3f9a0c1d2b4e' aus einem Namen."""
    digest = hmac.new(schluessel, normalisiere(name).encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{praefix}_{digest[:12]}"


class Pseudonymisierer:
    """Ersetzt Namen durch Tokens und merkt sich die Zuordnung (bleibt lokal!)."""

    def __init__(self, schluessel: bytes):
        if len(schluessel) < 16:
            raise ValueError("Der Schlüssel ist zu kurz. Erzeuge einen mit secrets.token_hex(32).")
        self.schluessel = schluessel
        self.zuordnung: dict[str, str] = {}

    def ersetze(self, name: str, praefix: str = "ART") -> str:
        t = token(name, self.schluessel, praefix)
        self.zuordnung[t] = name
        return t

    def zurueck(self, text: str) -> tuple[str, list[str]]:
        """Setzt Namen wieder ein. Unbekannte Tokens werden gemeldet, nicht geraten."""
        unbekannt: list[str] = []

        def ersetzen(treffer: re.Match) -> str:
            t = treffer.group(0)
            if t in self.zuordnung:
                return self.zuordnung[t]
            unbekannt.append(t)
            return t

        return TOKEN_MUSTER.sub(ersetzen, text), unbekannt

    def speichere(self, pfad: Path) -> None:
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with pfad.open("w", newline="", encoding="utf-8") as datei:
            schreiber = csv.writer(datei)
            schreiber.writerow(["token", "name"])
            schreiber.writerows(sorted(self.zuordnung.items()))

    def lade(self, pfad: Path) -> None:
        with pfad.open(newline="", encoding="utf-8") as datei:
            for zeile in csv.DictReader(datei):
                self.zuordnung[zeile["token"]] = zeile["name"]
