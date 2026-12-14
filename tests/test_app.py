"""Gespeicherte Schriftgröße der Oberfläche."""
from src.app import ZOOM_MAX, ZOOM_MIN, lade_zoom, speichere_zoom


def test_schriftgroesse_bleibt_gespeichert(tmp_path):
    pfad = tmp_path / "einstellungen.json"
    speichere_zoom(pfad, 2)
    assert lade_zoom(pfad) == 2


def test_fehlende_kaputte_oder_uebertriebene_einstellung(tmp_path):
    pfad = tmp_path / "einstellungen.json"
    assert lade_zoom(pfad) == 0
    for inhalt in ("kein json", "[]", '{"schrift_zoom": "gross"}', "{}"):
        pfad.write_text(inhalt, encoding="utf-8")
        assert lade_zoom(pfad) == 0, inhalt
    speichere_zoom(pfad, 99)
    assert lade_zoom(pfad) == ZOOM_MAX
    speichere_zoom(pfad, -99)
    assert lade_zoom(pfad) == ZOOM_MIN
