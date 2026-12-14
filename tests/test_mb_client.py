"""Tests für den MusicBrainz-Client (src/mb_client.py), ohne Internet und ohne Wartezeit."""
from src import mb_client


class Antwort:
    def __init__(self, status_code, daten=None):
        self.status_code = status_code
        self.daten = daten

    def raise_for_status(self):
        assert self.status_code < 400, f"unerwarteter Status {self.status_code}"

    def json(self):
        return self.daten


def test_bei_503_wird_gewartet_und_erneut_angefragt(tmp_path, monkeypatch):
    antworten = [Antwort(503), Antwort(503), Antwort(200, {"id": "r1"})]
    pausen = []
    monkeypatch.setattr(mb_client.time, "sleep", pausen.append)
    client = mb_client.MusicBrainzClient("test@example.com", tmp_path, pause=0)
    monkeypatch.setattr(client.session, "get", lambda *args, **kwargs: antworten.pop(0))

    assert client.hole("recording/r1") == {"id": "r1"}
    assert client.anfragen == 3
    assert pausen == [1, 2]                            # Wartezeit verdoppelt sich
    assert client.hole("recording/r1") == {"id": "r1"}  # jetzt aus dem Cache
    assert client.anfragen == 3
