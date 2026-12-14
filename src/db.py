"""Verbindungen zur MySQL-Datenbank.

Zwei Benutzer mit unterschiedlichen Rechten:
- pruefer_etl darf Daten laden (Schritt 7),
- pruefer_leser darf nur lesen (Export und Oberfläche).
Test der Verbindungen:  python -m src.db
"""
from __future__ import annotations

from . import config


def _engine(benutzer: str, passwort: str):
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    url = URL.create(
        "mysql+pymysql",
        username=benutzer,
        password=passwort,
        host=config.DB["host"],
        port=config.DB["port"],
        database=config.DB["name"],
        query={"charset": "utf8mb4"},
    )
    return create_engine(url, pool_pre_ping=True)


def etl_engine():
    return _engine(config.DB["etl_user"], config.DB["etl_passwort"])


def lese_engine():
    return _engine(config.DB["lese_user"], config.DB["lese_passwort"])


def main() -> None:
    for name, fabrik in (("Laden (pruefer_etl)", etl_engine), ("Lesen (pruefer_leser)", lese_engine)):
        try:
            with fabrik().connect() as verbindung:
                verbindung.exec_driver_sql("SELECT 1")
            print(f"{name}: Verbindung OK")
        except Exception as fehler:  # noqa: BLE001 - hier wollen wir jede Ursache sehen
            print(f"{name}: FEHLER - {fehler}")


if __name__ == "__main__":
    main()
