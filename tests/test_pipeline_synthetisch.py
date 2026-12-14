"""Spielt die Schritte 2 bis 6 mit erfundenen Mini-Daten durch (ohne Internet, ohne MySQL).

MusicBrainz wird durch einen Ersatz-Client vertreten, der feste Antworten liefert.
So lässt sich prüfen, dass die Skripte zusammenpassen, bevor echte Daten fließen.
"""
import json

import pandas as pd
import pytest

from src import config, s02_normalisieren, s03_kandidaten, s04_herkunft, s05_stichprobe, s06_abgleich
from src.bewertung import bewerte

CHARTS = [  # Datum, Land (leer = global), Rang, ID, Titel, Interpreten, Dauer
    ("2024-12-30", "DE", 1, "id_alt", "Altes Lied", "DE Band", 180000),
    ("2025-01-02", "DE", 1, "id_eins", "Lied Eins", "DE Band", 200000),
    ("2025-01-02", "AT", 1, "id_eins", "Lied Eins", "DE Band", 200000),
    ("2025-01-02", "CH", 2, "id_eins", "Lied Eins", "DE Band", 200000),
    ("2025-01-03", "AT", 1, "id_eins", "Lied Eins", "DE Band", 200000),
    ("2025-01-02", "DE", 2, "id_zwei", "Lied Zwei (feat. US Star)", "DE Sängerin, US Star", 190000),
    ("2025-01-02", "US", 5, "id_zwei", "Lied Zwei (feat. US Star)", "DE Sängerin, US Star", 190000),
    ("2025-01-02", "DE", 3, "id_drei", "Song Three", "US Star", 210000),
    ("2025-01-02", "US", 1, "id_drei", "Song Three", "US Star", 210000),
    ("2025-01-02", "AT", 9, "id_vier", "Lied Vier", "DE Band", 220000),
    ("2025-01-03", "", 1, "id_eins", "Lied Eins", "DE Band", 200000),
]


class ErsatzClient:
    """Liefert feste Antworten im Format der MusicBrainz-API."""
    anfragen = 0

    def suche_interpret(self, name):
        land = {"DE Band": "DE", "DE Sängerin": "DE", "US Star": "US"}[name]
        return {"artists": [{"id": f"a-{name}", "name": name, "score": 100, "country": land}]}

    def suche_aufnahme(self, titel, interpret):
        aufnahmen = {
            "lied eins": [{"id": "r1", "title": "Lied Eins", "length": 200500,
                           "artist-credit": [{"name": "DE Band"}]}],
            "lied zwei": [{"id": "r2a", "title": "Lied Zwei", "length": 190000,
                           "artist-credit": [{"name": "DE Sängerin"}]},
                          {"id": "r2b", "title": "Lied Zwei", "length": 190900,
                           "artist-credit": [{"name": "DE Sängerin"}]}],
            "lied vier": [],
        }
        return {"recordings": aufnahmen.get(titel.lower(), [])}

    def isrc(self, isrc):
        return {"recordings": []}

    def aufnahme(self, mbid):
        werke = {"r1": [{"id": "w1", "title": "Lied Eins"}], "r2a": [{"id": "w2", "title": "Lied Zwei"}],
                 "r2b": [{"id": "w3", "title": "Lied Zwei (andere Fassung)"}]}
        return {"id": mbid, "title": "x", "relations": [
            {"target-type": "work", "type": "performance", "work": w} for w in werke.get(mbid, [])]}

    def werk(self, mbid):
        return {"id": mbid, "iswcs": ["T-000.000.001-0"] if mbid == "w1" else [], "relations": [
            {"target-type": "artist", "type": "composer", "artist": {"id": "p1"}},
            {"target-type": "artist", "type": "lyricist", "artist": {"id": "p2"}}]}


@pytest.fixture
def projekt(tmp_path, monkeypatch):
    for name in ("RAW", "INTERIM", "SAMPLE", "MANUELL", "CACHE", "EXPORT"):
        ordner = tmp_path / name.lower()
        ordner.mkdir()
        monkeypatch.setattr(config, name, ordner)
    datei = tmp_path / "raw" / "charts.csv"
    pd.DataFrame(CHARTS, columns=["snapshot_date", "country", "daily_rank", "spotify_id", "name",
                                  "artists", "duration_ms"]).to_csv(datei, index=False)
    monkeypatch.setitem(config.QUELLEN["B"], "datei", datei)
    monkeypatch.setattr(config, "CHARTQUELLE", "B")
    return tmp_path


def test_schritte_2_bis_6(projekt):
    s02_normalisieren.main([])
    basis = json.loads((config.INTERIM / "datenbasis.json").read_text(encoding="utf-8"))
    assert basis["messgroesse"] == "chartpunkte" and basis["datensatz_von"] == "2024-12-30"
    assert "GLOBAL" in basis["laender_jahr"]

    s03_kandidaten.main([])
    kand = pd.read_csv(config.INTERIM / "interpreten_kandidaten.csv")
    assert set(kand["interpret"]) == {"DE Band", "DE Sängerin", "US Star"}

    client = ErsatzClient()
    s04_herkunft.main([], client=client)
    s05_stichprobe.main([])
    stichprobe = pd.read_csv(config.SAMPLE / "stichprobe_v1.csv")
    assert list(stichprobe["titel_id"]) == ["id_eins", "id_zwei", "id_vier"]   # id_drei: kein DE-Interpret
    eins = stichprobe.set_index("titel_id").loc["id_eins"]
    assert eins["nutzung_ausland"] == 50 + 49 + 50       # AT, CH, AT - global zählt nicht
    assert eins["top_land"] == "AT" and eins["laender_anzahl"] == 2
    assert eins["ist_newcomer"] == 1
    with pytest.raises(SystemExit):
        s05_stichprobe.main([])                          # eingefroren

    s06_abgleich.main([], client=client)
    abgleich = pd.read_csv(config.INTERIM / "abgleich.csv").set_index("titel_id")
    assert abgleich.loc["id_eins", "status"] == "VOLLSTAENDIG"
    assert abgleich.loc["id_eins", "trefferart"] == "TEXT_DAUER"
    assert abgleich.loc["id_eins", "urheber_anzahl"] == 2
    assert abgleich.loc["id_zwei", "status"] == "MEHRDEUTIG"       # zwei Aufnahmen, zwei Werke
    assert abgleich.loc["id_vier", "status"] == "NICHT_GEFUNDEN"
    pruefen = pd.read_csv(config.MANUELL / "abgleich_pruefen.csv")
    assert set(pruefen["kandidat_mbid"]) == {"r2a", "r2b"}

    # Handentscheidung eintragen und erneut abgleichen
    pd.DataFrame([{"titel_id": "id_zwei", "aufnahme_mbid": "r2a",
                   "begruendung": "Single-Fassung laut Veröffentlichung"}]).to_csv(
        config.MANUELL / "abgleich_entscheidungen.csv", index=False)
    s06_abgleich.main([], client=client)
    abgleich = pd.read_csv(config.INTERIM / "abgleich.csv").set_index("titel_id")
    assert abgleich.loc["id_zwei", "trefferart"] == "MANUELL"
    assert abgleich.loc["id_zwei", "status"] == "OHNE_ISWC"

    prio = bewerte(stichprobe, abgleich.reset_index()).set_index("titel_id")["prioritaet"]
    assert prio["id_vier"] in ("A", "B", "C")
