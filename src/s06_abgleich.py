"""Schritt 6 - Abgleich mit MusicBrainz: Aufnahme -> Werk -> ISWC -> Urheber.

Für jeden Titel der Stichprobe:
1. Kandidaten suchen (über die ISRC, sonst über Titel und ersten Interpreten),
2. jeden Kandidaten nach dem Zuordnungsprotokoll prüfen (src/matching.py),
3. bei mehreren passenden Aufnahmen die verknüpften Werke vergleichen,
4. für die gewählte Aufnahme Werke, ISWC und Urheber-Rollen holen,
5. Lückenstatus und Trefferart festhalten.
Namen von Urhebern speichern wir nicht, nur Anzahl und Rollen (Datensparsamkeit).

Mehrdeutige Fälle stehen danach in data/manuell/abgleich_pruefen.csv.
Deine Entscheidung trägst du in data/manuell/abgleich_entscheidungen.csv ein
(Spalten: titel_id, aufnahme_mbid, begruendung) und startest den Schritt erneut.
Ergebnis: data/interim/abgleich.csv
Aufruf:  python -m src.s06_abgleich   (optional: --nur-pflicht für die Ränge 1-25)
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone

import pandas as pd

from . import config, daten
from .matching import entscheide, pruefe_kandidat, status_aus_kette, titel_basis
from .mb_client import MusicBrainzClient, namen_aus_credit, urheber_von, werke_von

ERGEBNIS_SPALTEN = ["titel_id", "status", "trefferart", "isrc", "aufnahme_mbid", "aufnahme_titel",
                    "werk_mbid", "iswc", "urheber_anzahl", "urheber_rollen", "kandidaten_anzahl",
                    "regel", "abgerufen_am", "notiz"]
ENTSCHEIDUNG_SPALTEN = ["titel_id", "aufnahme_mbid", "begruendung"]


def such_titel(titel: str) -> str:
    """Such-String für MusicBrainz: wie titel_basis(), aber ein '&' bleibt erhalten."""
    marke = "zzundzz"                                  # übersteht die Normalisierung
    basis = titel_basis(titel.replace("&", f" {marke} "))
    return basis.replace(marke, "&") or titel


def gleiche_ab(zeile: dict, client, entscheidung: dict | None = None) -> tuple[dict, list[dict]]:
    """Gleicht einen Titel ab. Gibt das Ergebnis und ggf. Kandidaten zur Handprüfung zurück."""
    interpreten = daten.interpreten_liste(zeile["interpreten"], config.quelle()["interpreten_trenner"])
    dauer = None if pd.isna(zeile.get("dauer_ms")) or zeile.get("dauer_ms") in ("", None) \
        else int(float(zeile["dauer_ms"]))
    isrc = (zeile.get("isrc") or "").strip()
    pruefen: list[dict] = []
    kandidaten_anzahl = None
    regel = ""

    if entscheidung:                                   # Handentscheidung hat Vorrang
        gewaehlt, art = entscheidung["aufnahme_mbid"].strip() or None, "MANUELL"
        regel = f"Handentscheidung: {entscheidung.get('begruendung', '')}"
    else:
        per_isrc = bool(isrc)
        if per_isrc:
            antwort = client.isrc(isrc) or {}
        else:
            antwort = client.suche_aufnahme(such_titel(zeile["titel"]),
                                            interpreten[0] if interpreten else "") or {}
        kandidaten = antwort.get("recordings", [])[:10]
        kandidaten_anzahl = len(kandidaten)
        geprueft = []
        for k in kandidaten:
            daten_k = client.aufnahme(k["id"]) if per_isrc else k   # ISRC-Liste hat keine Interpreten
            daten_k = daten_k or {}
            p = pruefe_kandidat(zeile["titel"], interpreten, dauer, daten_k.get("title", ""),
                                namen_aus_credit(daten_k), daten_k.get("length"), per_isrc)
            geprueft.append((k["id"], daten_k, p))
        passende = [kid for kid, _, p in geprueft if p["passt"]]
        werke = None
        if len(passende) > 1:
            passende = passende[:5]
            werke = {kid: frozenset(w["id"] for w in werke_von(client.aufnahme(kid))) for kid in passende}
        gewaehlt, art = entscheide(passende, werke, per_isrc, dauer is not None)
        dauer_geprueft = {kid: p["dauer_ok"] is not None for kid, _, p in geprueft}
        if art == "TEXT_DAUER" and not dauer_geprueft[gewaehlt]:
            art = "TEXT"                # MusicBrainz kennt keine Dauer: sie wurde nicht verglichen
        regel = "ISRC" if per_isrc else "Titel/Interpret"
        if art == "MEHRDEUTIG":
            for kid, daten_k, p in geprueft:
                if p["passt"]:
                    pruefen.append({"titel_id": zeile["titel_id"], "titel": zeile["titel"],
                                    "interpreten": zeile["interpreten"], "kandidat_mbid": kid,
                                    "kandidat_titel": daten_k.get("title", ""),
                                    "kandidat_interpreten": ", ".join(namen_aus_credit(daten_k)),
                                    "kandidat_laenge_ms": daten_k.get("length"),
                                    "link": f"https://musicbrainz.org/recording/{kid}"})

    werke_info, aufnahme_titel = [], ""
    if gewaehlt:
        details = client.aufnahme(gewaehlt) or {}
        aufnahme_titel = details.get("title", "")
        for w in werke_von(details):
            werk = client.werk(w["id"]) or {}
            urheber = urheber_von(werk)
            werke_info.append({"id": w["id"], "iswcs": werk.get("iswcs") or [],
                               "urheber": len({aid for _, aid in urheber}),
                               "rollen": sorted({rolle for rolle, _ in urheber})})
        status = status_aus_kette(bool(details), werke_info)
    else:
        status = "MEHRDEUTIG" if art == "MEHRDEUTIG" else "NICHT_GEFUNDEN"

    ergebnis = {
        "titel_id": zeile["titel_id"], "status": status, "trefferart": art, "isrc": isrc,
        "aufnahme_mbid": gewaehlt or "", "aufnahme_titel": aufnahme_titel,
        "werk_mbid": ";".join(w["id"] for w in werke_info),
        "iswc": ";".join(sorted({i for w in werke_info for i in w["iswcs"]})),
        "urheber_anzahl": sum(w["urheber"] for w in werke_info),
        "urheber_rollen": ";".join(sorted({r for w in werke_info for r in w["rollen"]})),
        "kandidaten_anzahl": kandidaten_anzahl, "regel": regel,
        "abgerufen_am": datetime.now(timezone.utc).isoformat(timespec="seconds"), "notiz": "",
    }
    return ergebnis, pruefen


def main(argv: list[str] | None = None, client=None) -> None:
    parser = argparse.ArgumentParser(description="Abgleich mit MusicBrainz")
    parser.add_argument("--nur-pflicht", action="store_true", help="nur die Ränge 1-25")
    args = parser.parse_args(argv)

    stichprobe = pd.read_csv(config.SAMPLE / "stichprobe_v1.csv", dtype=str, keep_default_na=False)
    if args.nur_pflicht:
        stichprobe = stichprobe[stichprobe["rang_stichprobe"].astype(int) <= config.STICHPROBE_PFLICHT]
    pfad_ent = config.MANUELL / "abgleich_entscheidungen.csv"
    if pfad_ent.exists():
        entscheidungen = {r["titel_id"]: r for r in
                          pd.read_csv(pfad_ent, dtype=str, keep_default_na=False).to_dict("records")}
    else:
        entscheidungen = {}
        config.MANUELL.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(columns=ENTSCHEIDUNG_SPALTEN).to_csv(pfad_ent, index=False)
    client = client or MusicBrainzClient.aus_config()

    ergebnisse, alle_pruefen = [], []
    for i, zeile in enumerate(stichprobe.to_dict("records"), 1):
        ergebnis, pruefen = gleiche_ab(zeile, client, entscheidungen.get(zeile["titel_id"]))
        ergebnisse.append(ergebnis)
        alle_pruefen.extend(pruefen)
        print(f"  {i:>2}/{len(stichprobe)}  {config.STATUS_LABEL[ergebnis['status']]:<15} "
              f"{config.TREFFER_LABEL[ergebnis['trefferart']]:<26} {zeile['titel'][:40]}")

    tabelle = pd.DataFrame(ergebnisse, columns=ERGEBNIS_SPALTEN)
    tabelle.to_csv(config.INTERIM / "abgleich.csv", index=False)
    pd.DataFrame(alle_pruefen).to_csv(config.MANUELL / "abgleich_pruefen.csv", index=False)
    print("\nStatus:")
    print(tabelle["status"].map(config.STATUS_LABEL).value_counts().to_string())
    print(f"\nMehrdeutige Titel zum Prüfen: {int((tabelle['status'] == 'MEHRDEUTIG').sum())} "
          f"-> {config.MANUELL / 'abgleich_pruefen.csv'}")
    print(f"Anfragen an MusicBrainz in diesem Lauf: {getattr(client, 'anfragen', '-')}")


if __name__ == "__main__":
    main()
