"""Regeln für den Abgleich mit MusicBrainz (reine Funktionen, gut testbar).

Zuordnungsprotokoll v1.0:
1. Kennungen gehen vor Text: Stimmt die ISRC, gilt die Aufnahme als Kandidat.
2. Ohne ISRC: Titelähnlichkeit mindestens 0,90 und derselbe Interpret.
3. Dauer: höchstens 3 Sekunden Abweichung, wenn beide Dauern bekannt sind.
4. Version: kein einseitiger Hinweis wie "Remix", "Live" oder "Acoustic".
5. Mehrere passende Aufnahmen mit verschiedenen Werken: "mehrdeutig", Entscheidung von Hand.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

TITEL_MIN = 0.90          # Mindest-Ähnlichkeit der Titel ohne ISRC
TITEL_MIN_ISRC = 0.60     # mit ISRC nur grobe Plausibilitätsprüfung
DAUER_MAX_MS = 3000       # höchstens 3 Sekunden Unterschied

VERSIONS_HINWEISE = (
    "remix", "live", "acoustic", "akustik", "sped up", "slowed", "instrumental",
    "radio edit", "extended", "remaster", "remastered", "karaoke", "cover",
    "rework", "bootleg", "nightcore", "unplugged", "acapella", "a cappella",
)

_FEAT_KLAMMER = re.compile(r"\s*[\(\[]\s*(?:feat\.?|ft\.?|featuring)\s[^\)\]]*[\)\]]", re.I)
_FEAT_ENDE = re.compile(r"\s+(?:-\s+)?(?:feat\.?|ft\.?|featuring)\s.*$", re.I)
_KLAMMER = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]")


def normalisiere(text: str) -> str:
    """Kleinbuchstaben, einheitliche Zeichen, keine Satzzeichen, einfache Leerzeichen."""
    text = unicodedata.normalize("NFKC", text or "").casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def titel_basis(titel: str) -> str:
    """Titel ohne 'feat.'-Angaben, Klammerzusätze und Zusätze nach ' - '."""
    ohne_feat = _FEAT_ENDE.sub("", _FEAT_KLAMMER.sub("", titel or ""))
    ohne_klammer = _KLAMMER.sub("", ohne_feat)
    return normalisiere(re.split(r"\s+-\s+", ohne_klammer)[0])


def versions_hinweise(titel: str) -> set[str]:
    """Findet Versionshinweise wie 'remix' oder 'live' im vollständigen Titel."""
    norm = f" {normalisiere(titel)} "
    return {h for h in VERSIONS_HINWEISE if f" {h} " in norm}


def aehnlichkeit(a: str, b: str) -> float:
    """Ähnlichkeit zweier Titel zwischen 0 und 1 (1 = gleich)."""
    return SequenceMatcher(None, titel_basis(a), titel_basis(b)).ratio()


def interpret_passt(quelle: list[str], kandidat: list[str]) -> bool:
    """True, wenn mindestens ein Interpret auf beiden Seiten (fast) gleich heißt."""
    q = [normalisiere(n) for n in quelle if n]
    k = [normalisiere(n) for n in kandidat if n]
    return any(a == b or SequenceMatcher(None, a, b).ratio() >= 0.9 for a in q for b in k)


def pruefe_kandidat(quelle_titel: str, quelle_interpreten: list[str], quelle_dauer_ms,
                    kand_titel: str, kand_interpreten: list[str], kand_dauer_ms,
                    per_isrc: bool) -> dict:
    """Prüft einen MusicBrainz-Kandidaten gegen den Charttitel."""
    sim = aehnlichkeit(quelle_titel, kand_titel)
    titel_ok = sim >= (TITEL_MIN_ISRC if per_isrc else TITEL_MIN)
    interpret_ok = interpret_passt(quelle_interpreten, kand_interpreten)
    if quelle_dauer_ms is None or kand_dauer_ms is None:
        dauer_ok = None                      # unbekannt: blockiert nicht
    else:
        dauer_ok = abs(int(quelle_dauer_ms) - int(kand_dauer_ms)) <= DAUER_MAX_MS
    version_ok = versions_hinweise(quelle_titel) == versions_hinweise(kand_titel)
    passt = titel_ok and interpret_ok and dauer_ok is not False and version_ok
    return {"aehnlichkeit": round(sim, 3), "titel_ok": titel_ok, "interpret_ok": interpret_ok,
            "dauer_ok": dauer_ok, "version_ok": version_ok, "passt": passt}


def entscheide(passende: list[str], werke: dict[str, frozenset] | None,
               per_isrc: bool, dauer_bekannt: bool) -> tuple[str | None, str]:
    """Wählt aus den passenden Aufnahmen eine aus und benennt die Trefferart.

    passende: MusicBrainz-IDs der Aufnahmen, die alle Prüfungen bestanden haben.
    werke:    je Aufnahme die verknüpften Werk-IDs (nur nötig, wenn mehrere passen).
    """
    if not passende:
        return None, "KEIN_TREFFER"
    art = "ISRC" if per_isrc else ("TEXT_DAUER" if dauer_bekannt else "TEXT")
    if len(passende) == 1:
        return passende[0], art
    if werke is None:
        return None, "MEHRDEUTIG"
    verschiedene = {werke.get(i, frozenset()) for i in passende} - {frozenset()}
    if len(verschiedene) <= 1:
        # Alle passenden Aufnahmen gehören zum selben Werk (oder keine hat eins).
        mit_werk = [i for i in passende if werke.get(i)]
        return (mit_werk or passende)[0], art
    return None, "MEHRDEUTIG"


def status_aus_kette(aufnahme_gefunden: bool, werke: list[dict]) -> str:
    """Leitet den Lückenstatus aus Aufnahme, Werken, ISWC und Urhebern ab."""
    if not aufnahme_gefunden:
        return "NICHT_GEFUNDEN"
    if not werke:
        return "OHNE_WERK"
    hat_urheber = sum(w.get("urheber", 0) for w in werke) > 0
    hat_iswc = any(w.get("iswcs") for w in werke)
    if hat_urheber and hat_iswc:
        return "VOLLSTAENDIG"
    if hat_urheber:
        return "OHNE_ISWC"
    return "OHNE_URHEBER"


_AREA_LAND = {"germany": "DE", "austria": "AT", "switzerland": "CH"}


def bewerte_interpret_suche(name: str, antwort: dict | None) -> dict:
    """Wertet die MusicBrainz-Suche nach einem Interpreten aus.

    Automatisch übernommen wird nur ein eindeutiger Treffer: gleicher Name
    (nach Normalisierung), Suchwert mindestens 90 und ein bekanntes Land.
    """
    leer = {"mb_artist_id": "", "mb_name": "", "land": "", "score": "", "entscheidung": "UNKLAR"}
    if not antwort:
        return leer
    treffer = []
    for a in antwort.get("artists", []):
        try:
            score = int(a.get("score", 0))
        except (TypeError, ValueError):
            score = 0
        if normalisiere(a.get("name", "")) == normalisiere(name) and score >= 90:
            land = a.get("country") or _AREA_LAND.get(normalisiere((a.get("area") or {}).get("name", "")), "")
            treffer.append({"mb_artist_id": a.get("id", ""), "mb_name": a.get("name", ""),
                            "land": land, "score": score})
    laender = {t["land"] for t in treffer}
    if len(treffer) >= 1 and len(laender) == 1 and "" not in laender:
        return {**treffer[0], "entscheidung": "AUTO"}
    if treffer:
        return {**treffer[0], "land": "", "entscheidung": "UNKLAR"}
    return leer
