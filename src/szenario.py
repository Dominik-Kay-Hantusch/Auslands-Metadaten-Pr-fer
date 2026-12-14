"""Szenario-Rechner für Auslandserträge (reine Funktionen, gut testbar).

Formel:  Betrag = Streams x Erlös pro Stream x (1 - Abzug Partnergesellschaft)
                  x (1 - Kommission GEMA) x GEMA-Anteil am Werk

Belegt ist nur die Obergrenze der GEMA-Kommission auf Auslandseinnahmen
(bis zu 5 %, Transparenzbericht 2025 S. 53). Alles andere gibt der Fachbereich ein.
Das Ergebnis ist eine Spanne für die Priorisierung, keine Ausschüttung.
"""
from __future__ import annotations


def parse_dezimal(text: str) -> float:
    """Liest Zahlen wie '0,0008', '0.0008' oder '1.234,5'. Negativ ist nicht erlaubt."""
    roh = (text or "").replace("€", "").replace("%", "").replace(" ", "").strip()
    if not roh:
        raise ValueError("Bitte einen Wert eingeben.")
    if "," in roh and "." in roh:          # 1.234,5 -> Punkt = Tausender, Komma = Dezimal
        roh = roh.replace(".", "").replace(",", ".")
    elif "," in roh:                        # 0,0008
        roh = roh.replace(",", ".")
    try:
        wert = float(roh)
    except ValueError as fehler:
        raise ValueError(f"'{text}' ist keine Zahl.") from fehler
    if wert < 0:
        raise ValueError("Negative Werte sind nicht erlaubt.")
    return wert


def parse_prozent(text: str) -> float:
    """Liest '5' oder '5 %' und gibt 0.05 zurück. Erlaubt sind 0 bis 100."""
    wert = parse_dezimal(text)
    if wert > 100:
        raise ValueError("Prozentwerte müssen zwischen 0 und 100 liegen.")
    return wert / 100


def szenario_betrag(streams: float, erloes_pro_stream: float, abzug_partner: float,
                    kommission_gema: float, anteil_gema: float) -> float:
    """Betrag in Euro für eine Annahme. Alle Anteile als Bruch (0.05 = 5 %)."""
    for name, wert in (("Abzug Partnergesellschaft", abzug_partner),
                       ("Kommission GEMA", kommission_gema), ("GEMA-Anteil", anteil_gema)):
        if not 0 <= wert <= 1:
            raise ValueError(f"{name} muss zwischen 0 und 100 % liegen.")
    if streams < 0 or erloes_pro_stream < 0:
        raise ValueError("Streams und Erlös dürfen nicht negativ sein.")
    return streams * erloes_pro_stream * (1 - abzug_partner) * (1 - kommission_gema) * anteil_gema


def szenario_spanne(streams: float, erloese: tuple[float, float, float], abzug_partner: float,
                    kommission_gema: float, anteil_gema: float) -> list[dict]:
    """Rechnet niedrig, mittel und hoch. Die Erlöse müssen aufsteigend sein."""
    niedrig, mittel, hoch = erloese
    if not niedrig <= mittel <= hoch:
        raise ValueError("Bitte Erlöse aufsteigend eingeben: niedrig <= mittel <= hoch.")
    return [{"fall": fall, "erloes_pro_stream": e,
             "betrag": szenario_betrag(streams, e, abzug_partner, kommission_gema, anteil_gema)}
            for fall, e in (("niedrig", niedrig), ("mittel", mittel), ("hoch", hoch))]


def euro(betrag: float) -> str:
    """Formatiert 1234.5 als '1.234,50 €'."""
    text = f"{betrag:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} €"


def zahl(wert: float) -> str:
    """Formatiert 12345 als '12.345'."""
    return f"{wert:,.0f}".replace(",", ".")
