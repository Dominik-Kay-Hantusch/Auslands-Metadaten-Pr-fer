"""Tests für die Pseudonymisierung (src/pseudonym.py und src/s10_pseudonymisieren.py)."""
import pandas as pd
import pytest

from src.pseudonym import Pseudonymisierer, token
from src.s10_pseudonymisieren import pseudonymisiere

SCHLUESSEL = b"testschluessel-0123456789abcdef"


def test_gleicher_name_gleicher_token():
    assert token("Beispiel Band", SCHLUESSEL) == token("  beispiel   band ", SCHLUESSEL)


def test_anderer_schluessel_anderer_token():
    assert token("Beispiel Band", SCHLUESSEL) != token("Beispiel Band", b"anderer-schluessel-0123456789")


def test_token_format():
    t = token("Beispiel", SCHLUESSEL, "TRK")
    assert t.startswith("TRK_") and len(t) == 16


def test_rueckuebersetzung_meldet_unbekannte_tokens():
    p = Pseudonymisierer(SCHLUESSEL)
    t = p.ersetze("Beispiel Band")
    text, unbekannt = p.zurueck(f"Prüfe {t} und ART_000000000000.")
    assert "Beispiel Band" in text
    assert unbekannt == ["ART_000000000000"]


def test_kurzer_schluessel_wird_abgelehnt():
    with pytest.raises(ValueError):
        Pseudonymisierer(b"kurz")


def test_speichern_und_laden(tmp_path):
    p = Pseudonymisierer(SCHLUESSEL)
    t = p.ersetze("Beispiel Band")
    p.speichere(tmp_path / "zuordnung.csv")
    q = Pseudonymisierer(SCHLUESSEL)
    q.lade(tmp_path / "zuordnung.csv")
    assert q.zurueck(t)[0] == "Beispiel Band"


def test_ausgabe_enthaelt_weder_klartext_noch_oeffentliche_kennungen():
    geheim = {"titel_id": "spotify-123", "isrc": "DE0000000001", "aufnahme_mbid": "aufnahme-456",
              "aufnahme_titel": "Beispiel Lied", "iswc": "T-000.000.001-0",
              "regel": "Handentscheidung: Beispiel Band", "notiz": "Beispiel Band",
              "neue_spalte": "Beispiel Band"}
    df = pd.DataFrame([{**geheim, "titel": "Beispiel Lied", "interpreten": "Beispiel Band, Gast",
                        "werk_mbid": "werk-789", "status": "OHNE_ISWC"}])

    aus = pseudonymisiere(df, Pseudonymisierer(SCHLUESSEL), ", ")

    assert list(aus.columns) == ["titel", "interpreten", "werk_mbid", "status"]
    text = aus.to_csv(index=False)
    for klartext in [*geheim.values(), "Gast", "werk-789"]:
        assert klartext not in text
    assert aus.loc[0, "werk_mbid"].startswith("WRK_")
