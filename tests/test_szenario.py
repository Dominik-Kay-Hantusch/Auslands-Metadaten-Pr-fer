"""Tests für den Szenario-Rechner (src/szenario.py)."""
import pytest

from src.szenario import euro, parse_dezimal, parse_prozent, szenario_betrag, szenario_spanne, zahl


def test_deutsche_und_englische_schreibweise():
    assert parse_dezimal("0,0008") == pytest.approx(0.0008)
    assert parse_dezimal("0.0008") == pytest.approx(0.0008)
    assert parse_dezimal("1.234,5") == pytest.approx(1234.5)
    assert parse_dezimal(" 5 % ") == pytest.approx(5)


@pytest.mark.parametrize("eingabe", ["", "abc", "-1"])
def test_ungueltige_eingaben(eingabe):
    with pytest.raises(ValueError):
        parse_dezimal(eingabe)


def test_prozent():
    assert parse_prozent("5") == pytest.approx(0.05)
    with pytest.raises(ValueError):
        parse_prozent("150")


def test_betrag_von_hand_nachgerechnet():
    # 1.000.000 x 0,001 x 0,90 x 0,95 x 0,50 = 427,50
    assert szenario_betrag(1_000_000, 0.001, 0.10, 0.05, 0.50) == pytest.approx(427.5)


def test_spanne_braucht_aufsteigende_erloese():
    with pytest.raises(ValueError):
        szenario_spanne(1000, (0.003, 0.002, 0.001), 0.1, 0.05, 0.5)
    faelle = szenario_spanne(1000, (0.001, 0.002, 0.003), 0.0, 0.0, 1.0)
    assert [f["betrag"] for f in faelle] == pytest.approx([1.0, 2.0, 3.0])


def test_anteile_ausserhalb_0_bis_1_abgelehnt():
    with pytest.raises(ValueError):
        szenario_betrag(1000, 0.001, 1.5, 0.05, 0.5)


def test_formatierung():
    assert euro(1234.5) == "1.234,50 €"
    assert zahl(12345) == "12.345"
