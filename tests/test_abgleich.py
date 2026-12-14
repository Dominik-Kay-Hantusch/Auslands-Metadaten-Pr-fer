"""Tests für den Abgleich (src/s06_abgleich.py)."""
from src import s06_abgleich


class MerkeSuche:
    """Ersatz-Client: merkt sich den Suchtext und findet nichts."""

    def __init__(self):
        self.suchen = []

    def suche_aufnahme(self, titel, interpret):
        self.suchen.append((titel, interpret))
        return {"recordings": []}


def test_und_zeichen_bleibt_bei_der_titelsuche_erhalten():
    client = MerkeSuche()
    zeile = {"titel_id": "id1", "titel": "Salz & Pfeffer (feat. Gast)",
             "interpreten": "Beispiel Band, Gast", "dauer_ms": "200000", "isrc": ""}

    s06_abgleich.gleiche_ab(zeile, client)

    assert client.suchen == [("salz & pfeffer", "Beispiel Band")]


class EinTreffer:
    """Ersatz-Client mit genau einer passenden Aufnahme ohne Werk."""

    def __init__(self, laenge_ms):
        self.treffer = {"id": "r1", "title": "Lied", "length": laenge_ms,
                        "artist-credit": [{"name": "Beispiel Band"}]}

    def suche_aufnahme(self, titel, interpret):
        return {"recordings": [self.treffer]}

    def aufnahme(self, mbid):
        return {**self.treffer, "relations": []}


def test_trefferart_nennt_dauer_nur_wenn_sie_verglichen_wurde():
    zeile = {"titel_id": "id1", "titel": "Lied", "interpreten": "Beispiel Band",
             "dauer_ms": "200000", "isrc": ""}

    mit_dauer, _ = s06_abgleich.gleiche_ab(zeile, EinTreffer(200500))
    ohne_dauer, _ = s06_abgleich.gleiche_ab(zeile, EinTreffer(None))

    assert mit_dauer["trefferart"] == "TEXT_DAUER"
    assert ohne_dauer["trefferart"] == "TEXT"
    assert ohne_dauer["aufnahme_mbid"] == "r1"             # die Zuordnung selbst bleibt
