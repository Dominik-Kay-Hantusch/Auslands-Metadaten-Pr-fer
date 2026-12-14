"""Tests für das Zuordnungsprotokoll (src/matching.py)."""
from src.matching import (aehnlichkeit, bewerte_interpret_suche, entscheide, interpret_passt,
                          pruefe_kandidat, status_aus_kette, titel_basis, versions_hinweise)


def test_titel_basis_entfernt_feat_klammern_und_zusaetze():
    assert titel_basis("Komet (feat. Beispiel)") == "komet"
    assert titel_basis("Ohne Dich [ft. X]") == "ohne dich"
    assert titel_basis("Song - Radio Edit") == "song"
    assert titel_basis("Song feat. Jemand") == "song"


def test_versions_hinweise_werden_erkannt():
    assert versions_hinweise("Song (Remix)") == {"remix"}
    assert versions_hinweise("Song - Sped Up") == {"sped up"}
    assert versions_hinweise("Song") == set()


def test_aehnlichkeit_ignoriert_satzzeichen():
    assert aehnlichkeit("Bauch Beine Po", "Bauch, Beine, Po") == 1.0
    assert aehnlichkeit("Song A", "Ganz anderer Titel") < 0.9


def test_interpret_passt():
    assert interpret_passt(["Beispiel Band"], ["beispiel band", "Gast"])
    assert not interpret_passt(["Beispiel Band"], ["Andere Gruppe"])


def test_einseitiger_remix_passt_nicht():
    p = pruefe_kandidat("Song", ["A"], 200_000, "Song (Remix)", ["A"], 201_000, per_isrc=False)
    assert p["version_ok"] is False and p["passt"] is False


def test_dauer_zu_weit_weg_passt_nicht():
    p = pruefe_kandidat("Song", ["A"], 200_000, "Song", ["A"], 204_500, per_isrc=False)
    assert p["dauer_ok"] is False and not p["passt"]


def test_unbekannte_dauer_blockiert_nicht():
    p = pruefe_kandidat("Song", ["A"], None, "Song", ["A"], 204_500, per_isrc=False)
    assert p["dauer_ok"] is None and p["passt"]


def test_entscheide_alle_faelle():
    assert entscheide([], None, False, True) == (None, "KEIN_TREFFER")
    assert entscheide(["r1"], None, True, True) == ("r1", "ISRC")
    assert entscheide(["r1"], None, False, False) == ("r1", "TEXT")
    gleiches_werk = {"r1": frozenset({"w1"}), "r2": frozenset({"w1"})}
    assert entscheide(["r1", "r2"], gleiches_werk, False, True) == ("r1", "TEXT_DAUER")
    nur_eins_mit_werk = {"r1": frozenset(), "r2": frozenset({"w1"})}
    assert entscheide(["r1", "r2"], nur_eins_mit_werk, False, True) == ("r2", "TEXT_DAUER")
    verschiedene_werke = {"r1": frozenset({"w1"}), "r2": frozenset({"w2"})}
    assert entscheide(["r1", "r2"], verschiedene_werke, False, True) == (None, "MEHRDEUTIG")


def test_status_aus_kette():
    assert status_aus_kette(False, []) == "NICHT_GEFUNDEN"
    assert status_aus_kette(True, []) == "OHNE_WERK"
    assert status_aus_kette(True, [{"iswcs": [], "urheber": 0}]) == "OHNE_URHEBER"
    assert status_aus_kette(True, [{"iswcs": [], "urheber": 2}]) == "OHNE_ISWC"
    assert status_aus_kette(True, [{"iswcs": ["T-123.456.789-0"], "urheber": 2}]) == "VOLLSTAENDIG"


def test_interpret_suche_nur_eindeutige_treffer_automatisch():
    zwei_laender = {"artists": [
        {"id": "a1", "name": "Beispiel Band", "score": 100, "country": "DE"},
        {"id": "a2", "name": "Beispiel Band", "score": 95, "country": "AT"}]}
    assert bewerte_interpret_suche("Beispiel Band", zwei_laender)["entscheidung"] == "UNKLAR"
    nur_area = {"artists": [{"id": "a1", "name": "Beispiel Band", "score": 100, "area": {"name": "Germany"}}]}
    ergebnis = bewerte_interpret_suche("Beispiel Band", nur_area)
    assert ergebnis["entscheidung"] == "AUTO" and ergebnis["land"] == "DE"
    assert bewerte_interpret_suche("X", None)["entscheidung"] == "UNKLAR"
    niedriger_score = {"artists": [{"id": "a1", "name": "X", "score": 70, "country": "DE"}]}
    assert bewerte_interpret_suche("X", niedriger_score)["entscheidung"] == "UNKLAR"
