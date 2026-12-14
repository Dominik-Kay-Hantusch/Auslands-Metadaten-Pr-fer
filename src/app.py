"""Prüfwerkzeug für den Fachbereich (Tkinter).

Start:  python -m src.app
Die Oberfläche liest aus MySQL mit dem Benutzer pruefer_leser (nur Leserechte).
Ist die Datenbank nicht erreichbar, nutzt sie den CSV-Schnappschuss aus Schritt 8
und zeigt das oben deutlich an (Offline-Modus).

Erklärhilfen für den Fachbereich: Farbleiste unter der Tabelle, Kurztexte beim
Überfahren der Spaltenüberschriften, Begründung je Titel im Detail und das
Begleitfenster "Hilfe & Begriffe" (Knopf oder F1).

Die Schriftgröße gilt für beide Fenster (A−/A+, Strg mit Plus, Minus, 0 oder Mausrad)
und bleibt in einstellungen.json gespeichert.
"""
from __future__ import annotations

import json
import threading
import webbrowser
from datetime import date
from pathlib import Path

import pandas as pd

try:
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import filedialog, messagebox, ttk
except ImportError as fehler:
    raise SystemExit("Tkinter fehlt. macOS mit Homebrew: brew install python-tk. "
                     "Windows: Python von python.org neu installieren (Option 'tcl/tk').") from fehler

from . import bewertung, config
from .abfrage import baue_abfrage, filtere_dataframe
from .matching import DAUER_MAX_MS, TITEL_MIN
from .szenario import euro, parse_dezimal, parse_prozent, szenario_spanne, zahl

PRIO_WERTE = ["Alle", "A", "B", "C", "offen", "keine"]
CAT_WERTE = ["Alle", "1", "2", "3", "4", "5"]
STATUS_WERTE = ["Alle"] + list(config.STATUS_LABEL.values())
TREFFER_WERTE = ["Alle"] + list(config.TREFFER_LABEL.values())
STATUS_CODE = {text: code for code, text in config.STATUS_LABEL.items()}
TREFFER_CODE = {text: code for code, text in config.TREFFER_LABEL.items()}

SPALTEN = [  # (Spalte in den Daten, Überschrift, längster zu erwartender Inhalt)
    ("rang_stichprobe", "Rang", "000"),
    ("titel", "Titel", "n" * 20),                 # Titel und Interpret: Mindestbreite, sie bekommen den Rest
    ("interpreten", "Interpret", "n" * 16),
    ("nutzung_ausland", "Nutzung Ausland", "000.000.000"),
    ("laender_anzahl", "Länder", "00"),
    ("top_land", "Top-Land", "MM"),
    ("charteintraege_ausland", "Einträge", "00.000"),
    ("cat_id", "Cat_ID", "0"),
    ("status_text", "Status", max([*config.STATUS_LABEL.values(), "kein Abgleich"], key=len)),
    ("treffer_text", "Trefferart", max(config.TREFFER_LABEL.values(), key=len)),
    ("prioritaet", "Priorität", "keine"),
]
# Weichen bei wenig Platz in dieser Reihenfolge; die Werte stehen auch im Detail.
NEBENSPALTEN = ("top_land", "laender_anzahl", "charteintraege_ausland", "treffer_text")
ZAHLEN_SPALTEN = {"rang_stichprobe", "nutzung_ausland", "laender_anzahl", "cat_id",
                  "charteintraege_ausland"}

# ---------------------------------------------------------------- Schriftgröße
SCHRIFT_BASIS = 11        # Punkt; der Windows-Standard 9 ist zum Prüfen von Kennungen zu klein
ZOOM_MIN, ZOOM_MAX = -2, 3
EINSTELLUNGEN = config.ROOT / "einstellungen.json"

# ---------------------------------------------------------------- Farben (GEMA-nahes Blau)
FARBE_KOPF = "#003366"        # Kopfzeile
FARBE_BLAU = "#004B87"        # Tabellenüberschriften, Auswahl, Links
FARBE_FLAECHE = "#F8FAFC"
FARBE_GRUND = "#EDF3F9"
FARBE_RAND = "#C9D6E4"
FARBE_TEXT = "#1F2933"
PRIO_FARBEN = {"A": "#FDE8E8", "B": "#FEF5D8", "keine": "#E6F4EA"}     # C und offen bleiben weiß
TEXTFELD = {"relief": "flat", "background": "white", "foreground": FARBE_TEXT, "padx": 8, "pady": 3,
            "highlightthickness": 1, "highlightbackground": FARBE_RAND, "highlightcolor": FARBE_BLAU}

# ---------------------------------------------------------------- Erklärtexte
# Müssen zu src/bewertung.py und src/matching.py passen.
SPALTEN_HILFE = {
    "rang_stichprobe": "Rang: Platz in der Stichprobe nach Nutzung im Ausland (1 = meiste Nutzung).",
    "charteintraege_ausland": "Einträge: wie oft der Titel in ausländischen Charts stand "
                              "(ein Eintrag je Tag und Land).",
    "cat_id": "Cat_ID: Nutzungsgruppe von 1 (meiste Nutzung im Ausland) bis 5 (geringste), "
              "je ein Fünftel der Stichprobe.",
    "status_text": "Status: zeigt, wo die Kette Aufnahme → Werk → ISWC/Urheber in MusicBrainz reißt.",
    "treffer_text": "Trefferart: wie die MusicBrainz-Aufnahme zugeordnet wurde, also wie sicher der Treffer ist.",
    "prioritaet": "Priorität: Prüfreihenfolge aus Nutzung und Lücke (A vor B vor C, "
                  "keine = vollständig, offen = unbewertet).",
}
STATUS_ERKLAERUNG = {
    "VOLLSTAENDIG": "Aufnahme mit Werk verknüpft, Urheber und ISWC sind vorhanden.",
    "OHNE_ISWC": "Werk und Urheber sind vorhanden, die ISWC (internationale Werknummer) fehlt.",
    "OHNE_URHEBER": "Werk verknüpft, aber keine Urheber (Komposition, Text) eingetragen.",
    "OHNE_WERK": "Aufnahme gefunden, aber mit keinem Werk verknüpft.",
    "NICHT_GEFUNDEN": "Keine passende Aufnahme in MusicBrainz gefunden.",
    "MEHRDEUTIG": "Mehrere passende Aufnahmen mit verschiedenen Werken; erst nach Handentscheidung bewertbar.",
}
TREFFER_ERKLAERUNG = {
    "ISRC": "Über die ISRC, die Kennung der Aufnahme. Der sicherste Weg.",
    "TEXT_DAUER": f"Titel (mindestens {round(TITEL_MIN * 100)} % ähnlich) und Interpret passen, und die "
                  f"Dauer weicht höchstens {DAUER_MAX_MS // 1000} s ab.",
    "TEXT": "Titel und Interpret passen. Die Dauer ließ sich nicht vergleichen, weil sie in den "
            "Chartdaten oder in MusicBrainz fehlt.",
    "MANUELL": "Von Hand zugeordnet. Die Begründung steht im Detail hinter „Regel“.",
    "MEHRDEUTIG": "Mehrere passende Aufnahmen mit verschiedenen Werken, noch nicht entschieden.",
    "KEIN_TREFFER": "Kein Kandidat hat alle Prüfungen bestanden.",
}
PRIO_LEGENDE = [  # (Code, Anzeige, Kurztext für die Farbleiste, Regel)
    ("A", "A", "Sofort prüfen", "Große Lücke (Schwere 2 oder 3) bei hoher Nutzung (Cat_ID 1 oder 2)."),
    ("B", "B", "Nachrangig", "Große Lücke bei mittlerer Nutzung (Cat_ID 3), oder nur die ISWC fehlt "
                             "bei hoher Nutzung (Cat_ID 1 oder 2)."),
    ("C", "C", "Niedrige Nutzung / nur ISWC", "Große Lücke bei Cat_ID 4 oder 5, oder nur die ISWC fehlt "
                                              "bei Cat_ID 3 bis 5."),
    ("keine", "Keine", "Vollständig", "Kette vollständig (Schwere 0), nichts zu prüfen."),
    ("offen", "Offen", "Noch nicht bewertbar", "Treffer mehrdeutig oder noch kein Abgleich."),
]
LUECKE_TEXT = {
    "VOLLSTAENDIG": "keine Lücke, Werk, Urheber und ISWC sind verknüpft",
    "OHNE_ISWC": "kleine Lücke, nur die ISWC fehlt",
    "OHNE_URHEBER": "große Lücke, am Werk sind keine Urheber eingetragen",
    "OHNE_WERK": "große Lücke, die Aufnahme ist mit keinem Werk verknüpft",
    "NICHT_GEFUNDEN": "größte Lücke, keine passende Aufnahme in MusicBrainz gefunden",
}
NUTZUNG_TEXT = {1: "sehr hoher", 2: "hoher", 3: "mittlerer", 4: "geringer", 5: "sehr geringer"}
BEGRUENDUNG_LABEL = "Begründung der Einstufung:"
HILFE_TITEL = "Hilfe & Begriffe"
DETAIL_TITEL = ("Detail: Kette Aufnahme → Werk → Urheber   |   "
                "„Öffentlich nicht nachweisbar“ heißt nicht „bei der GEMA nicht erfasst“.")


def begruendung(cat_id, status, prio) -> str:
    """Erklärt in einem Satz, warum ein Titel seine Priorität hat.

    Passt die gelieferte Priorität nicht zur Regel, wird das gemeldet, statt eine
    Begründung zu erfinden.
    """
    cat, schwere = int(cat_id), bewertung.schwere(status)
    erwartet = bewertung.prioritaet(cat, schwere)
    if str(prio) != erwartet:
        return (f"Achtung: Die Daten nennen Priorität {prio}, nach Cat_ID {cat} und Status wäre es "
                f"{erwartet}. Bitte mit 'python -m src.s09_vergleich' prüfen.")
    if schwere is None:
        grund = ("mehrere passende Aufnahmen mit verschiedenen Werken" if status == "MEHRDEUTIG"
                 else "für diesen Titel liegt kein Abgleich vor")
        return f"Noch offen: {grund}. Ohne bewertete Lücke keine Priorität (Cat_ID {cat} von 5)."
    if schwere == 0:
        return (f"Keine Priorität: {LUECKE_TEXT[status]} (Schwere 0). Die Nutzung (Cat_ID {cat} von 5) "
                "spielt dann keine Rolle.")
    return (f"Priorität {prio}: {LUECKE_TEXT[status]} (Schwere {schwere}), bei {NUTZUNG_TEXT[cat]} "
            f"Nutzung im Ausland (Cat_ID {cat} von 5).")


def text_oder_strich(wert) -> str:
    """Leere Werte als Strich anzeigen."""
    if wert is None or (isinstance(wert, float) and pd.isna(wert)) or wert is pd.NA or str(wert) == "":
        return "–"
    return str(wert)


def begrenze_zoom(zoom: int) -> int:
    return max(ZOOM_MIN, min(ZOOM_MAX, zoom))


def lade_zoom(pfad: Path) -> int:
    """Gespeicherte Schriftgröße; fehlt die Datei oder ist sie kaputt, gilt der Standard."""
    try:
        return begrenze_zoom(int(json.loads(pfad.read_text(encoding="utf-8"))["schrift_zoom"]))
    except (OSError, ValueError, TypeError, KeyError):
        return 0


def speichere_zoom(pfad: Path, zoom: int) -> None:
    try:
        pfad.write_text(json.dumps({"schrift_zoom": zoom}), encoding="utf-8")
    except OSError:          # Komfortfunktion: ein schreibgeschützter Ordner darf nichts blockieren
        pass


def lade_parameter() -> dict:
    pfad = config.REFERENCE / "parameter.csv"
    if not pfad.exists():
        return {}
    tabelle = pd.read_csv(pfad, dtype=str, keep_default_na=False)
    return dict(zip(tabelle["parameter_id"], tabelle["wert"]))


class Datenquelle:
    """Liefert die Prüfliste aus MySQL oder - wenn das nicht geht - aus der CSV-Datei."""

    def __init__(self):
        self.modus, self.hinweis, self.engine = "CSV", "", None

    def verbinden(self) -> None:
        try:
            from .db import lese_engine
            engine = lese_engine()
            with engine.connect() as verbindung:
                verbindung.exec_driver_sql("SELECT 1")
            self.engine, self.modus, self.hinweis = engine, "MySQL", ""
        except Exception as fehler:  # noqa: BLE001 - jede Ursache führt in den Offline-Modus
            self.engine, self.modus = None, "CSV"
            self.hinweis = str(fehler).splitlines()[0][:160]

    def lade(self, filter_werte: dict) -> pd.DataFrame:
        if self.modus == "MySQL":
            from sqlalchemy import text
            sql, params = baue_abfrage(filter_werte)
            with self.engine.connect() as verbindung:
                return pd.read_sql(text(sql), verbindung, params=params)
        pfad = config.EXPORT / "pruefliste.csv"
        if not pfad.exists():
            raise FileNotFoundError(f"{pfad} fehlt. Bitte Schritt 8 (Export) ausführen.")
        return filtere_dataframe(pd.read_csv(pfad, dtype={"titel_id": str}), filter_werte)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Auslands-Metadaten-Prüfer")
        schirm_b, schirm_h = self.winfo_screenwidth(), self.winfo_screenheight()
        breite, hoehe = min(1500, schirm_b - 40), min(920, schirm_h - 90)
        self.geometry(f"{breite}x{hoehe}+{max((schirm_b - breite) // 2, 0)}+{max((schirm_h - hoehe) // 2 - 30, 0)}")
        self.quelle = Datenquelle()
        self.daten = pd.DataFrame()
        self.sortierung = ("rang_stichprobe", False)
        self._ergebnis = None
        self.fett = tkfont.nametofont("TkDefaultFont").copy()
        self.fett.configure(weight="bold")
        self.mono = tkfont.nametofont("TkFixedFont")
        if "Consolas" in tkfont.families(self):          # besser lesbar als Courier New
            self.mono.configure(family="Consolas")
        self.mono_fett = self.mono.copy()
        self.mono_fett.configure(weight="bold")
        self.titel_schrift = self.fett.copy()
        self.kopf_fett = self.fett.copy()
        self.link_schrift = tkfont.nametofont("TkDefaultFont").copy()
        self.link_schrift.configure(underline=True)
        self.kopf_schrift = tkfont.nametofont("TkDefaultFont").copy()
        familie = tkfont.nametofont("TkDefaultFont").actual("family")
        self.hilfe_schriften = {          # eigene Schriften: nur das Hilfefenster wird skaliert
            "text": tkfont.Font(family=familie, size=12),
            "fett": tkfont.Font(family=familie, size=12, weight="bold"),
            "abschnitt": tkfont.Font(family=familie, size=15, weight="bold"),
        }
        self.zoom = lade_zoom(EINSTELLUNGEN)          # Verschiebung durch A−/A+
        self._setze_schriftgroessen()
        self._setze_mindestgroesse()
        self.parameter = lade_parameter()
        self._status_text = ""          # normaler Text der Statuszeile
        self._hilfe_spalte = None       # Spalte, deren Erklärung gerade angezeigt wird
        self._ausgeblendet = ""         # Hinweis in der Statuszeile, wenn Spalten fehlen
        self._legende = None            # Begleitfenster, höchstens eines
        self._hilfe_text = None         # Textfeld im Begleitfenster
        self._begriffsspalten = {}      # Tag -> Begriffe, für die Spaltenbreite
        self._baue_stil()
        self._baue_oberflaeche()
        self.bind_all("<F1>", lambda _e: self.zeige_legende())
        self._binde_zoom()
        self.neu_laden()

    # ------------------------------------------------------------------ Schriftgröße
    def _setze_schriftgroessen(self) -> None:
        groesse = SCHRIFT_BASIS + self.zoom
        for name in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkFixedFont"):
            tkfont.nametofont(name).configure(size=groesse)
        for schrift in (self.fett, self.mono_fett, self.link_schrift):
            schrift.configure(size=groesse)
        for schrift in (self.kopf_schrift, self.kopf_fett):     # Kopfzeile wächst nur begrenzt mit
            schrift.configure(size=min(groesse, 12))
        self.titel_schrift.configure(size=min(groesse + 4, 16))

    def _setze_mindestgroesse(self) -> None:
        """Größere Schrift braucht mehr Höhe, sonst bleiben für die Tabelle kaum Zeilen."""
        self.minsize(min(1100, self.winfo_screenwidth() - 40),
                     min(660 + 40 * max(0, self.zoom), self.winfo_screenheight() - 90))

    def _setze_zeilenmasse(self) -> None:
        stil = ttk.Style(self)
        zeile = tkfont.nametofont("TkDefaultFont").metrics("linespace")
        stil.configure("Treeview", rowheight=zeile + 5)
        stil.configure("Treeview.Heading", font=self.fett)

    def _binde_zoom(self) -> None:
        for taste, schritt in (("plus", 1), ("KP_Add", 1), ("minus", -1), ("KP_Subtract", -1), ("0", None)):
            self.bind_all(f"<Control-{taste}>", lambda _e, s=schritt: self._zoome(s))

        def rad(ereignis) -> str:
            return self._zoome(1 if ereignis.delta > 0 else -1)

        # auch an den Widget-Klassen, sonst würde Strg+Mausrad dort zusätzlich scrollen
        for klasse in ("Treeview", "Text", "TCombobox"):
            self.bind_class(klasse, "<Control-MouseWheel>", rad)
        self.bind_all("<Control-MouseWheel>", rad)

    def _zoome(self, schritt: int | None) -> str:
        """A−/A+ und Strg-Tasten; None stellt die Standardgröße wieder her."""
        neu = 0 if schritt is None else begrenze_zoom(self.zoom + schritt)
        if neu != self.zoom:
            self.zoom = neu
            self._setze_schriftgroessen()
            self._setze_zeilenmasse()
            self._setze_mindestgroesse()
            self.update_idletasks()
            self._ordne_filter()
            self._ordne_prio_leiste()
            self._passe_spalten_an()
            self._passe_detailhoehe_an()
            self._ordne_szenario()
            if self._legende is not None and self._legende.winfo_exists():
                self._skaliere_hilfe()
            speichere_zoom(EINSTELLUNGEN, neu)
        return "break"

    def _passe_spalten_an(self) -> None:
        """Feste Spalten so breit wie ihr Inhalt, Titel und Interpret teilen sich den Rest.

        Wird es eng, weichen zuerst die Nebenspalten; ihre Werte stehen auch im Detail.
        """
        text = tkfont.nametofont("TkDefaultFont")
        rand = text.measure("0") * 3 // 2
        breiten = {s: max(self.fett.measure(kopf), text.measure(muster)) + rand for s, kopf, muster in SPALTEN}
        verfuegbar = self.tabelle.winfo_width() - 4
        sichtbar = [s for s, _, _ in SPALTEN]
        if verfuegbar > 0:               # 0 und weniger: die Tabelle ist noch nicht gezeichnet
            for spalte in NEBENSPALTEN:
                if sum(breiten[s] for s in sichtbar) <= verfuegbar:
                    break
                sichtbar.remove(spalte)
        frei = verfuegbar - sum(breiten[s] for s in sichtbar if s not in ("titel", "interpreten"))
        titel = max(breiten["titel"], min(round(frei * 0.58), frei - breiten["interpreten"]))
        breiten["interpreten"] = max(breiten["interpreten"], frei - titel)
        breiten["titel"] = titel
        for spalte, breite in breiten.items():
            self.tabelle.column(spalte, width=breite, minwidth=breite)
        self.tabelle.configure(displaycolumns=sichtbar)
        fehlend = ", ".join(kopf for s, kopf, _ in SPALTEN if s not in sichtbar)
        self._ausgeblendet = f"   |   Fenster schmal, im Detail statt in der Tabelle: {fehlend}" if fehlend else ""
        self._setze_spaltenhilfe(self._hilfe_spalte)

    # ------------------------------------------------------------------ Aufbau
    def _baue_stil(self) -> None:
        self.configure(background=FARBE_GRUND)
        stil = ttk.Style(self)
        stil.theme_use("clam")          # "clam" übernimmt eigene Farben auch unter Windows
        stil.configure(".", background=FARBE_FLAECHE, foreground=FARBE_TEXT, bordercolor=FARBE_RAND,
                       lightcolor=FARBE_FLAECHE, darkcolor=FARBE_RAND, troughcolor=FARBE_GRUND)
        stil.configure("Kopf.TFrame", background=FARBE_KOPF)
        stil.configure("Kopf.TLabel", background=FARBE_KOPF, foreground="white", font=self.kopf_schrift)
        stil.configure("TButton", background=FARBE_GRUND, padding=(7, 2), width=0)
        stil.map("TButton", background=[("disabled", FARBE_FLAECHE), ("pressed", FARBE_RAND),
                                        ("active", "#DCE8F4")])
        stil.configure("Kopf.TButton", background="white", foreground=FARBE_KOPF, padding=(12, 2),
                       font=self.kopf_schrift)
        for name in ("TCheckbutton", "TRadiobutton"):
            stil.map(name, background=[("active", FARBE_GRUND)])
        stil.configure("TEntry", fieldbackground="white")
        stil.map("TEntry", fieldbackground=[("disabled", FARBE_GRUND)])
        stil.configure("TCombobox", fieldbackground="white")
        stil.map("TCombobox", fieldbackground=[("readonly", "white")],
                 selectbackground=[("readonly", "white")], selectforeground=[("readonly", FARBE_TEXT)])
        stil.configure("TNotebook", background=FARBE_GRUND)
        stil.configure("TNotebook.Tab", background=FARBE_GRUND, padding=(14, 2))
        stil.map("TNotebook.Tab", background=[("selected", FARBE_FLAECHE)],
                 foreground=[("selected", FARBE_KOPF)])
        stil.configure("TLabelframe.Label", foreground=FARBE_KOPF)
        stil.configure("Treeview", background="white", fieldbackground="white")
        stil.map("Treeview", background=[("selected", FARBE_BLAU)], foreground=[("selected", "white")])
        stil.configure("Treeview.Heading", background=FARBE_BLAU, foreground="white", padding=(4, 3))
        self._setze_zeilenmasse()
        stil.map("Treeview.Heading", background=[("active", FARBE_KOPF)], foreground=[("active", "white")])
        stil.configure("Status.TLabel", background=FARBE_GRUND)
        stil.configure("Link.TLabel", foreground=FARBE_BLAU, font=self.link_schrift)

    def _baue_oberflaeche(self) -> None:
        kopf = ttk.Frame(self, style="Kopf.TFrame", padding=(12, 6))
        kopf.pack(fill="x")
        for text, befehl, abstand in ((f"{HILFE_TITEL} (F1)", self.zeige_legende, 0),
                                      ("Neu laden", self.neu_laden, 8),
                                      ("A+", lambda: self._zoome(1), 16),
                                      ("A−", lambda: self._zoome(-1), 4)):
            ttk.Button(kopf, text=text, style="Kopf.TButton", command=befehl).pack(side="right", padx=(0, abstand))
        ttk.Label(kopf, text="Auslands-Metadaten-Prüfer", style="Kopf.TLabel",
                  font=self.titel_schrift).pack(side="left")
        self.quelle_label = ttk.Label(kopf, text="Quelle: wird geladen ...", style="Kopf.TLabel",
                                      font=self.kopf_fett)
        self.quelle_label.pack(side="left", padx=(24, 0))

        # Statuszeile zuerst unten verankern, damit sie auch im kleinen Fenster sichtbar bleibt
        self.statuszeile = ttk.Label(self, text="", anchor="w", padding=(10, 3), style="Status.TLabel")
        self.statuszeile.pack(side="bottom", fill="x")
        self.reiter = ttk.Notebook(self)
        self.reiter.pack(fill="both", expand=True, padx=10, pady=(4, 0))
        tab_liste, tab_szenario = ttk.Frame(self.reiter, padding=(8, 4)), ttk.Frame(self.reiter, padding=8)
        self.reiter.add(tab_liste, text="Prüfliste")
        self.reiter.add(tab_szenario, text="Szenario")
        self._baue_liste(tab_liste)
        self._baue_szenario(tab_szenario)

    def _baue_liste(self, rahmen: ttk.Frame) -> None:
        filter_rahmen = ttk.LabelFrame(rahmen, text="Filter", padding=(8, 2, 8, 6))
        filter_rahmen.pack(fill="x")
        self.var_prio, self.var_cat = tk.StringVar(value="Alle"), tk.StringVar(value="Alle")
        self.var_status, self.var_treffer = tk.StringVar(value="Alle"), tk.StringVar(value="Alle")
        self.var_newcomer, self.var_suche = tk.BooleanVar(value=False), tk.StringVar()
        auswahl = [("Priorität", self.var_prio, PRIO_WERTE, 8), ("Cat_ID", self.var_cat, CAT_WERTE, 6),
                   ("Status", self.var_status, STATUS_WERTE, 14),
                   ("Trefferart", self.var_treffer, TREFFER_WERTE, 22)]
        self._filter_felder = []          # (Beschriftung, Feld) je Spalte, für den Umbruch
        for spalte, (text, var, werte, breite) in enumerate(auswahl):
            label = ttk.Label(filter_rahmen, text=text)
            label.grid(row=0, column=spalte, sticky="w")
            feld = ttk.Combobox(filter_rahmen, textvariable=var, values=werte, state="readonly", width=breite)
            feld.grid(row=1, column=spalte, sticky="w", padx=(0, 8))
            self._filter_felder.append((label, feld))
        such_label = ttk.Label(filter_rahmen, text="Suche (Titel/Interpret)")
        such_label.grid(row=0, column=4, sticky="w")
        suche = ttk.Entry(filter_rahmen, textvariable=self.var_suche, width=12)
        suche.grid(row=1, column=4, sticky="ew", padx=(0, 8))
        filter_rahmen.columnconfigure(4, weight=1)
        suche.bind("<Return>", lambda _e: self.filter_anwenden())
        haken = ttk.Checkbutton(filter_rahmen, text="nur neu in den Charts 2025", variable=self.var_newcomer)
        knoepfe = ttk.Frame(filter_rahmen)
        self._filter_felder.append((such_label, suche))
        self._filter_rahmen, self._filter_haken, self._filter_knoepfe = filter_rahmen, haken, knoepfe
        self._ordne_filter()
        filter_rahmen.bind("<Configure>", lambda _e: self._ordne_filter())
        ttk.Button(knoepfe, text="Filter anwenden", command=self.filter_anwenden).pack(side="left", padx=(0, 6))
        ttk.Button(knoepfe, text="Zurücksetzen", command=self.filter_zuruecksetzen).pack(side="left", padx=(0, 6))
        ttk.Button(knoepfe, text="Export CSV", command=self.exportieren).pack(side="left")

        tabellen_rahmen = ttk.Frame(rahmen)
        self.tabelle = ttk.Treeview(tabellen_rahmen, columns=[s for s, _, _ in SPALTEN], show="headings",
                                    height=14, selectmode="browse")
        for schluessel, ueberschrift, _ in SPALTEN:
            self.tabelle.heading(schluessel, text=ueberschrift, command=lambda s=schluessel: self.sortiere(s))
            self.tabelle.column(schluessel, anchor="e" if schluessel in ZAHLEN_SPALTEN else "w", stretch=False)
        leiste = ttk.Scrollbar(tabellen_rahmen, orient="vertical", command=self.tabelle.yview)
        quer = ttk.Scrollbar(tabellen_rahmen, orient="horizontal", command=self.tabelle.xview)

        def zeige_quer(anfang: str, ende: str) -> None:
            """Die waagerechte Leiste erscheint nur, wenn wirklich Spalten fehlen."""
            if float(anfang) <= 0 and float(ende) >= 1:
                quer.grid_remove()
            else:
                quer.grid()
            quer.set(anfang, ende)

        self.tabelle.configure(yscrollcommand=leiste.set, xscrollcommand=zeige_quer)
        self.tabelle.grid(row=0, column=0, sticky="nsew")
        leiste.grid(row=0, column=1, sticky="ns")
        quer.grid(row=1, column=0, sticky="ew")
        quer.grid_remove()
        tabellen_rahmen.rowconfigure(0, weight=1)
        tabellen_rahmen.columnconfigure(0, weight=1)
        self.tabelle.bind("<Configure>", lambda _e: self._passe_spalten_an())
        self.tabelle.bind("<<TreeviewSelect>>", lambda _e: self.zeige_detail())
        self.tabelle.bind("<Motion>", self._zeige_spaltenhilfe)
        self.tabelle.bind("<Leave>", lambda _e: self._setze_spaltenhilfe(None))
        for prio, farbe in PRIO_FARBEN.items():
            self.tabelle.tag_configure(prio, background=farbe)

        prio_leiste = self._baue_prio_leiste(rahmen)

        detail_rahmen = ttk.LabelFrame(rahmen, text=DETAIL_TITEL, padding=(8, 4, 8, 6))
        self.detail = tk.Text(detail_rahmen, height=12, wrap="word", font=self.mono, **TEXTFELD)
        self.detail.tag_configure("begruendung", font=self.mono_fett, foreground=FARBE_KOPF)
        self.detail.tag_configure("absatz", spacing1=4)
        self.detail.configure(state="disabled")
        detail_leiste = ttk.Scrollbar(detail_rahmen, orient="vertical", command=self.detail.yview)
        self.detail.configure(yscrollcommand=detail_leiste.set)
        self.mb_knopf = ttk.Button(detail_rahmen, text="In MusicBrainz öffnen",
                                   command=self.oeffne_musicbrainz, state="disabled")
        self.mb_knopf.pack(side="right", anchor="n", padx=(8, 0))
        detail_leiste.pack(side="right", fill="y")
        self.detail.pack(side="left", fill="both", expand=True)
        self.bind("<Configure>", self._passe_detailhoehe_an)

        # Von unten nach oben packen: Wird das Fenster klein, schrumpft nur die Tabelle.
        detail_rahmen.pack(side="bottom", fill="x")
        prio_leiste.pack(side="bottom", fill="x", pady=(0, 6))
        tabellen_rahmen.pack(fill="both", expand=True, pady=(8, 4))

    def _baue_prio_leiste(self, rahmen: ttk.Frame) -> ttk.Frame:
        """Einzeilige Farblegende unter der Tabelle."""
        leiste = ttk.Frame(rahmen)
        teile = [ttk.Label(leiste, text="Priorität:", font=self.fett)]
        for code, anzeige, kurz, _ in PRIO_LEGENDE:
            if code == "offen":         # nur im Legendenfenster erklärt
                continue
            teile.append(tk.Label(leiste, text=f"{anzeige} = {kurz}", background=PRIO_FARBEN.get(code, "white"),
                                  foreground=FARBE_TEXT, padx=8, pady=1, highlightthickness=1,
                                  highlightbackground=FARBE_RAND))
        for spalte, teil in enumerate(teile):
            teil.grid(row=0, column=spalte, padx=(0, 6))
        link = ttk.Label(leiste, text="Alle Begriffe erklären →", style="Link.TLabel", cursor="hand2",
                         takefocus=True)
        for ereignis in ("<Button-1>", "<Return>", "<space>"):
            link.bind(ereignis, lambda _e: self.zeige_legende())
        self._prio_leiste, self._prio_teile, self._prio_link = leiste, teile, link
        self._ordne_prio_leiste()
        leiste.bind("<Configure>", lambda _e: self._ordne_prio_leiste())
        return leiste

    def _ordne_prio_leiste(self) -> None:
        benoetigt = sum(t.winfo_reqwidth() + 6 for t in self._prio_teile) + self._prio_link.winfo_reqwidth() + 8
        breite = self._prio_leiste.winfo_width()
        if breite > 1 and benoetigt > breite:
            self._prio_link.grid(row=1, column=0, columnspan=len(self._prio_teile), sticky="w")
        else:
            self._prio_link.grid(row=0, column=len(self._prio_teile), columnspan=1, padx=(8, 0), sticky="w")

    def _ordne_filter(self) -> None:
        """Passt nicht alles nebeneinander, rutschen Häkchen und Knöpfe in eine zweite Zeile."""
        benoetigt = sum(max(a.winfo_reqwidth(), b.winfo_reqwidth()) + 8 for a, b in self._filter_felder)
        benoetigt += self._filter_haken.winfo_reqwidth() + self._filter_knoepfe.winfo_reqwidth() + 8 + 20
        breite = self._filter_rahmen.winfo_width()
        if breite > 1 and benoetigt > breite:
            self._filter_haken.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
            self._filter_knoepfe.grid(row=2, column=4, columnspan=3, sticky="e", pady=(6, 0))
        else:
            self._filter_haken.grid(row=1, column=5, columnspan=1, sticky="w", padx=(0, 8), pady=0)
            self._filter_knoepfe.grid(row=1, column=6, columnspan=1, sticky="e", pady=0)

    def _baue_szenario(self, rahmen: ttk.Frame) -> None:
        self._szenario_rahmen, self._szenario_herkunft = rahmen, []
        self.szenario_info = ttk.Label(rahmen, text="", wraplength=1000, justify="left")
        self.szenario_info.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        self.var_grundlage = tk.StringVar(value="titel")
        ttk.Label(rahmen, text="Grundlage").grid(row=1, column=0, sticky="w")
        ttk.Radiobutton(rahmen, text="markierter Titel", value="titel",
                        variable=self.var_grundlage).grid(row=1, column=1, sticky="w", padx=(0, 16))
        ttk.Radiobutton(rahmen, text="alle Titel im aktuellen Filter", value="filter",
                        variable=self.var_grundlage).grid(row=1, column=2, sticky="w")
        kommission = self.parameter.get("kommission_ausland", "5").replace(".", ",")
        felder = [
            ("erloes_niedrig", "Erlös pro Stream, niedrig (€)", "", "angenommen - vom Fachbereich"),
            ("erloes_mittel", "Erlös pro Stream, mittel (€)", "", "angenommen - vom Fachbereich"),
            ("erloes_hoch", "Erlös pro Stream, hoch (€)", "", "angenommen - vom Fachbereich"),
            ("abzug_partner", "Abzug der Partnergesellschaft (%)", "", "angenommen - offene Frage K3"),
            ("kommission", "Kommission der GEMA (%)", kommission,
             "belegt für 2025: bis zu 5 % (Bericht S. 53); seit 2026 je Land 0, 2 oder 6 % (K2)"),
            ("anteil", "GEMA-Anteil am Werk (%)", "", "angenommen - vom Fachbereich"),
        ]
        self.eingaben: dict[str, tuple[tk.StringVar, ttk.Entry]] = {}
        for zeile, (schluessel, text, standard, herkunft) in enumerate(felder, start=2):
            ttk.Label(rahmen, text=text).grid(row=zeile, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=standard)
            feld = ttk.Entry(rahmen, textvariable=var, width=14)
            feld.grid(row=zeile, column=1, sticky="w", pady=3)
            quelle = ttk.Label(rahmen, text=herkunft, foreground="#555555", justify="left")
            quelle.grid(row=zeile, column=2, sticky="w", padx=8)
            self._szenario_herkunft.append(quelle)
            self.eingaben[schluessel] = (var, feld)
        self.rechnen_knopf = ttk.Button(rahmen, text="Berechnen", command=self.berechne)
        self.rechnen_knopf.grid(row=8, column=0, sticky="w", pady=(10, 6))
        self.ergebnis = tk.Text(rahmen, height=8, width=1, wrap="word", font=self.mono, **TEXTFELD)
        rahmen.columnconfigure(2, weight=1)
        self.ergebnis.grid(row=9, column=0, columnspan=3, sticky="nsew")
        self.ergebnis.configure(state="disabled")
        self._szenario_fuss = ttk.Label(
            rahmen, foreground="#555555", wraplength=1000, justify="left",
            text="Das Ergebnis ist ein Szenario für die Priorisierung, keine Ausschüttung. "
                 "Beispielwerte ohne Quelle in jeder Präsentation als solche kennzeichnen.")
        self._szenario_fuss.grid(row=10, column=0, columnspan=3, sticky="w", pady=(8, 0))
        rahmen.bind("<Configure>", lambda _e: self._ordne_szenario())

    def _ordne_szenario(self) -> None:
        breite = self._szenario_rahmen.winfo_width()
        if breite <= 1:                  # Reiter noch nie angezeigt
            return
        links = sum(max((w.winfo_reqwidth() for w in self._szenario_rahmen.grid_slaves(column=s)
                         if int(w.grid_info()["columnspan"]) == 1), default=0) for s in (0, 1))
        for quelle in self._szenario_herkunft:
            quelle.configure(wraplength=max(220, breite - links - 40))
        for label in (self.szenario_info, self._szenario_fuss):
            label.configure(wraplength=breite - 24)

    # ------------------------------------------------------------------ Laden
    def _filter(self) -> dict:
        return {"prioritaet": self.var_prio.get(), "cat_id": self.var_cat.get(),
                "status": STATUS_CODE.get(self.var_status.get(), "Alle"),
                "trefferart": TREFFER_CODE.get(self.var_treffer.get(), "Alle"),
                "nur_newcomer": self.var_newcomer.get(), "suche": self.var_suche.get()}

    def _lade_im_hintergrund(self, verbinden: bool) -> None:
        """Lädt in einem eigenen Thread, damit die Oberfläche nicht einfriert."""
        filter_werte = self._filter()          # Tk-Variablen nur im Haupt-Thread lesen
        self._ergebnis = None
        self._melde("Lade Daten ...")

        def arbeit() -> None:
            try:
                if verbinden:
                    self.quelle.verbinden()
                self._ergebnis = ("ok", self.quelle.lade(filter_werte))
            except Exception as fehler:  # noqa: BLE001
                self._ergebnis = ("fehler", fehler)

        threading.Thread(target=arbeit, daemon=True).start()
        self.after(100, self._warte_auf_daten)

    def _warte_auf_daten(self) -> None:
        if self._ergebnis is None:
            self.after(100, self._warte_auf_daten)
            return
        art, inhalt = self._ergebnis
        if art == "fehler":
            messagebox.showerror("Daten konnten nicht geladen werden", str(inhalt))
            self._melde("Fehler beim Laden")
            return
        if self.quelle.modus == "MySQL":                # helle Farben: gut lesbar auf Dunkelblau
            self.quelle_label.configure(text="Quelle: MySQL (nur Leserechte)", foreground="#A7F3C4")
        else:
            self.quelle_label.configure(text="Quelle: CSV-Schnappschuss (Offline-Modus)", foreground="#FFD27A")
        self._setze_daten(inhalt)
        if self.quelle.modus == "CSV" and self.quelle.hinweis:
            self._melde(f"{len(self.daten)} Titel | MySQL nicht erreichbar: {self.quelle.hinweis}")

    def neu_laden(self) -> None:
        self._lade_im_hintergrund(verbinden=True)

    def filter_anwenden(self) -> None:
        self._lade_im_hintergrund(verbinden=False)

    def filter_zuruecksetzen(self) -> None:
        for var in (self.var_prio, self.var_cat, self.var_status, self.var_treffer):
            var.set("Alle")
        self.var_newcomer.set(False)
        self.var_suche.set("")
        self.filter_anwenden()

    def _setze_daten(self, df: pd.DataFrame) -> None:
        df = df.copy()
        df["status_text"] = df["status"].map(config.STATUS_LABEL).fillna("kein Abgleich")
        df["treffer_text"] = df["trefferart"].map(config.TREFFER_LABEL).fillna("–")
        self.daten = df.set_index("titel_id", drop=False)
        self._fuelle_tabelle()
        self._melde(f"{len(df)} Titel angezeigt")
        self._aktualisiere_szenario()

    # ------------------------------------------------------------------ Tabelle
    def _fuelle_tabelle(self) -> None:
        self.tabelle.delete(*self.tabelle.get_children())
        spalte, absteigend = self.sortierung
        if self.daten.empty:
            return
        sortiert = self.daten.sort_values(spalte, ascending=not absteigend, kind="stable", na_position="last")
        for titel_id, zeile in sortiert.iterrows():
            werte = []
            for schluessel, _, _ in SPALTEN:
                wert = zeile[schluessel]
                werte.append(zahl(wert) if schluessel == "nutzung_ausland" and pd.notna(wert)
                             else text_oder_strich(wert))
            prio = str(zeile["prioritaet"])
            self.tabelle.insert("", "end", iid=titel_id, values=werte,
                                tags=(prio,) if prio in PRIO_FARBEN else ())

    def sortiere(self, spalte: str) -> None:
        alt, absteigend = self.sortierung
        self.sortierung = (spalte, not absteigend if alt == spalte else False)
        self._fuelle_tabelle()

    def _zeige_spaltenhilfe(self, ereignis) -> None:
        spalte = None
        if self.tabelle.identify_region(ereignis.x, ereignis.y) == "heading":
            nummer = self.tabelle.identify_column(ereignis.x)      # "#1" = erste sichtbare Spalte
            spalte = str(self.tabelle.column(nummer, "id"))
        self._setze_spaltenhilfe(spalte)

    def _setze_spaltenhilfe(self, spalte: str | None) -> None:
        """Zeigt die Erklärung zur Spalte; ohne Spalte wieder den normalen Status."""
        self._hilfe_spalte = spalte if spalte in SPALTEN_HILFE else None
        self.statuszeile.configure(text=SPALTEN_HILFE.get(spalte, self._status_text + self._ausgeblendet))

    def _passe_detailhoehe_an(self, ereignis=None) -> None:
        """Im hohen Fenster ganz sichtbar, im niedrigen kürzer (mit Bildlauf) zugunsten der Tabelle."""
        if ereignis is not None and ereignis.widget is not self:
            return
        hoehe = ereignis.height if ereignis is not None else self.winfo_height()
        zeilen = max(6, min(12, (hoehe - 620) // self.mono.metrics("linespace")))
        if int(self.detail.cget("height")) != zeilen:
            self.detail.configure(height=zeilen)

    def _markierte_zeile(self):
        auswahl = self.tabelle.selection()
        return self.daten.loc[auswahl[0]] if auswahl else None

    def zeige_detail(self) -> None:
        z = self._markierte_zeile()
        if z is None:
            return
        einheit = "Streams" if z["messgroesse"] == "streams" else "Chartpunkte"
        neu = z.get("ist_newcomer")
        neu_text = "unbekannt" if pd.isna(neu) else ("ja" if int(neu) == 1 else "nein")
        schwere = z.get("schwere")
        laender = int(z["laender_anzahl"])
        eintraege = int(z["charteintraege_ausland"])
        zeilen = [
            f"{z['titel']}  -  {z['interpreten']}",
            f"Nutzung im Ausland: {zahl(z['nutzung_ausland'])} {einheit} in {laender} {'Land' if laender == 1 else 'Ländern'} "
            f"(am meisten: {z['top_land']}), {zahl(eintraege)} {'Eintrag' if eintraege == 1 else 'Einträge'} "
            f"| neu in den Charts 2025: {neu_text}",
            f"{BEGRUENDUNG_LABEL} {begruendung(z['cat_id'], z.get('status'), z['prioritaet'])}",
            f"ISRC       {text_oder_strich(z.get('isrc'))}",
            f"Aufnahme   {text_oder_strich(z.get('aufnahme_mbid'))}",
            f"Werk       {text_oder_strich(z.get('werk_mbid'))}",
            f"ISWC       {text_oder_strich(z.get('iswc'))}",
            f"Urheber    {text_oder_strich(z.get('urheber_anzahl'))} Einträge "
            f"({text_oder_strich(z.get('urheber_rollen'))})",
            f"Status: {z['status_text']} | Trefferart: {z['treffer_text']} | Regel: {text_oder_strich(z.get('regel'))}",
            f"Priorität: {z['prioritaet']} (Cat_ID {z['cat_id']}, Schwere "
            f"{'–' if pd.isna(schwere) else int(schwere)})",
        ]
        self._schreibe(self.detail, "\n".join(zeilen))
        for beginn in ("ISRC ", "Status: "):
            zeile = self.detail.search(beginn, "4.0")
            self.detail.tag_add("absatz", zeile, f"{zeile} lineend")
        anfang = self.detail.search(BEGRUENDUNG_LABEL, "1.0")
        self.detail.tag_add("begruendung", anfang, f"{anfang}+{len(BEGRUENDUNG_LABEL)}c")
        self.mb_knopf.configure(state="normal" if text_oder_strich(z.get("aufnahme_mbid")) != "–" else "disabled")

    def oeffne_musicbrainz(self) -> None:
        z = self._markierte_zeile()
        if z is not None and text_oder_strich(z.get("aufnahme_mbid")) != "–":
            webbrowser.open(f"https://musicbrainz.org/recording/{z['aufnahme_mbid']}")

    def exportieren(self) -> None:
        if self.daten.empty:
            messagebox.showinfo("Export", "Es gibt nichts zu exportieren.")
            return
        pfad = filedialog.asksaveasfilename(
            initialdir=str(config.EXPORT), initialfile=f"pruefliste_gefiltert_{date.today():%Y%m%d}.csv",
            defaultextension=".csv", filetypes=[("CSV-Datei", "*.csv")])
        if pfad:
            spalten = [s for s in self.daten.columns if s not in ("status_text", "treffer_text")]
            self.daten[spalten].to_csv(pfad, index=False, encoding="utf-8-sig")   # utf-8-sig: Umlaute in Excel
            self._melde(f"{len(self.daten)} Zeilen exportiert: {pfad}")

    # ------------------------------------------------------------------ Szenario
    def _aktualisiere_szenario(self) -> None:
        hat_streams = not self.daten.empty and (self.daten["messgroesse"] == "streams").all()
        zustand = "normal" if hat_streams else "disabled"
        for _, feld in self.eingaben.values():
            feld.configure(state=zustand)
        self.rechnen_knopf.configure(state=zustand)
        if self.daten.empty:
            self.szenario_info.configure(text="Keine Titel im aktuellen Filter.")
        elif hat_streams:
            self.szenario_info.configure(text="Messgröße: Streams im Ausland (belegt aus den Chartdaten). "
                                              "Alle anderen Werte gibst du als Annahmen ein.")
        else:
            self.szenario_info.configure(text="Der Rechner ist aus: Die Daten enthalten Chartpunkte, keine Streams. "
                                              "Chartpunkte sind ein Rangmaß und lassen sich nicht in Euro umrechnen.")

    def _grundlage(self) -> pd.DataFrame:
        if self.var_grundlage.get() == "titel":
            z = self._markierte_zeile()
            if z is None:
                raise ValueError("Bitte zuerst in der Prüfliste einen Titel markieren.")
            return z.to_frame().T
        return self.daten

    def berechne(self) -> None:
        try:
            werte = {k: var.get() for k, (var, _) in self.eingaben.items()}
            erloese = tuple(parse_dezimal(werte[k]) for k in ("erloes_niedrig", "erloes_mittel", "erloes_hoch"))
            abzug, kommission = parse_prozent(werte["abzug_partner"]), parse_prozent(werte["kommission"])
            anteil = parse_prozent(werte["anteil"])
            grundlage = self._grundlage()
            streams = float(pd.to_numeric(grundlage["streams_ausland"], errors="coerce").fillna(0).sum())
            faelle = szenario_spanne(streams, erloese, abzug, kommission, anteil)
        except ValueError as fehler:
            messagebox.showwarning("Eingabe prüfen", str(fehler))
            return
        zeilen = [f"Grundlage: {len(grundlage)} Titel, {zahl(streams)} Streams im Ausland (belegt)", "",
                  f"{'Fall':<10}{'Erlös pro Stream':>20}{'Szenario-Betrag':>22}   (berechnet)"]
        for f in faelle:
            erloes = f"{f['erloes_pro_stream']:.6f} €".replace(".", ",")
            zeilen.append(f"{f['fall']:<10}{erloes:>20}{euro(f['betrag']):>22}")
        zeilen += ["", f"Annahmen: Abzug Partnergesellschaft {werte['abzug_partner']} %, "
                       f"Kommission GEMA {werte['kommission']} %, GEMA-Anteil am Werk {werte['anteil']} %."]
        self._schreibe(self.ergebnis, "\n".join(zeilen))

    # ------------------------------------------------------------------ Hilfefenster
    def zeige_legende(self) -> None:
        """Öffnet das Begleitfenster oder holt das vorhandene nach vorn (nicht modal)."""
        if self._legende is None or not self._legende.winfo_exists():
            self._legende = self._baue_legende()
        self._legende.deiconify()
        self._legende.lift()
        self._legende.focus_set()

    def _baue_legende(self) -> tk.Toplevel:
        fenster = tk.Toplevel(self, background="white")
        fenster.title(HILFE_TITEL)
        self.update_idletasks()
        breite, hoehe = 780, max(520, min(880, self.winfo_screenheight() - 120))
        x = min(self.winfo_rootx() + self.winfo_width() - breite - 20, self.winfo_screenwidth() - breite)
        y = min(self.winfo_rooty() + 20, self.winfo_screenheight() - hoehe - 80)
        fenster.geometry(f"{breite}x{hoehe}+{max(x, 0)}+{max(y, 0)}")
        fenster.minsize(600, 420)
        fenster.transient(self)
        fenster.protocol("WM_DELETE_WINDOW", fenster.withdraw)     # nur ausblenden, später wiederverwenden
        fenster.bind("<Escape>", lambda _e: fenster.withdraw())

        kopf = ttk.Frame(fenster, style="Kopf.TFrame", padding=(16, 8))
        kopf.pack(fill="x")
        ttk.Label(kopf, text=HILFE_TITEL, style="Kopf.TLabel", font=self.titel_schrift).pack(side="left")
        ttk.Button(kopf, text="A+", style="Kopf.TButton",
                   command=lambda: self._zoome(1)).pack(side="right")
        ttk.Button(kopf, text="A−", style="Kopf.TButton",
                   command=lambda: self._zoome(-1)).pack(side="right", padx=(0, 6))
        ttk.Label(kopf, text="Schriftgröße", style="Kopf.TLabel",
                  font=self.kopf_schrift).pack(side="right", padx=(0, 10))

        text = tk.Text(fenster, wrap="word", relief="flat", borderwidth=0, highlightthickness=0,
                       background="white", foreground=FARBE_TEXT, font=self.hilfe_schriften["text"],
                       width=1, height=1, padx=24, pady=10, spacing2=2, spacing3=6, cursor="arrow")
        leiste = ttk.Scrollbar(fenster, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=leiste.set)
        leiste.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        self._hilfe_text = text
        self._fuelle_legende(text)
        text.configure(state="disabled")

        text.bind("<Configure>", lambda _e: self._skaliere_hilfe())
        return fenster

    def _skaliere_hilfe(self) -> None:
        """Die Schrift wächst mit der Fensterbreite, die eingestellte Größe kommt dazu."""
        text, schriften = self._hilfe_text, self.hilfe_schriften
        breite = text.winfo_width()
        if breite <= 1:                  # noch nicht sichtbar
            return
        groesse = max(9, max(11, min(17, round(breite / 62))) + self.zoom)
        for name, zuschlag in (("text", 0), ("fett", 0), ("abschnitt", 3)):
            schriften[name].configure(size=groesse + zuschlag)
        text.configure(padx=max(24, (breite - schriften["text"].measure("n") * 100) // 2))   # Zeilenlänge
        for tag, begriffe in self._begriffsspalten.items():
            spalte = max(schriften["fett"].measure(f" {b} ") for b in begriffe) + schriften["fett"].measure("MM")
            text.tag_configure(tag, tabs=(spalte,), lmargin2=spalte)

    def _fuelle_legende(self, text: tk.Text) -> None:
        text.tag_configure("abschnitt", font=self.hilfe_schriften["abschnitt"], foreground=FARBE_BLAU,
                           spacing1=18, spacing3=8)
        text.tag_configure("fett", font=self.hilfe_schriften["fett"])
        text.tag_configure("hinweis", background=FARBE_GRUND, lmargin1=10, lmargin2=10, rmargin=10,
                           spacing1=8, spacing3=8)
        for code, *_ in PRIO_LEGENDE:
            text.tag_configure(f"prio_{code}", background=PRIO_FARBEN.get(code, FARBE_GRUND))
        self._begriffsspalten = {
            "spalte_status": list(config.STATUS_LABEL.values()),
            "spalte_treffer": list(config.TREFFER_LABEL.values()),
            "spalte_prio": [anzeige for _, anzeige, _, _ in PRIO_LEGENDE],
        }

        def abschnitt(ueberschrift: str) -> None:
            text.insert("end", f"{ueberschrift}\n", "abschnitt")

        def absatz(inhalt: str, *tags: str) -> None:
            text.insert("end", f"{inhalt}\n", tags)

        def eintrag(spalte: str, name: str, inhalt: str, *extra: str) -> None:
            text.insert("end", f" {name} ", ("fett", spalte, *extra))
            text.insert("end", f"\t{inhalt}\n", spalte)

        absatz("Wichtig: „Öffentlich nicht nachweisbar“ heißt nicht „bei der GEMA nicht erfasst“.", "hinweis")

        abschnitt("Rang")
        absatz("Platz in der Stichprobe nach Nutzung im Ausland, 1 = meiste Nutzung. Bei Gleichstand "
               "zählen mehr Einträge. Nutzung sind Streams; liefert die Quelle keine, sind es "
               "Chartpunkte (je höher der Chartplatz, desto mehr Punkte). Chartpunkte sind keine Euro.")

        abschnitt("Einträge")
        absatz("Wie oft der Titel in ausländischen Charts stand: ein Eintrag je Tag und Land. "
               "Deutschland und die globale Liste zählen nicht.")

        abschnitt("Cat_ID (1–5)")
        absatz("Die Stichprobe wird nach Nutzung in fünf gleich große Gruppen geteilt: 1 = meiste "
               "Nutzung im Ausland, 5 = geringste. Die Grenzen sind hart, zwei fast gleich genutzte "
               "Titel können in verschiedenen Gruppen liegen.")

        abschnitt("Status: Wo reißt die Kette Aufnahme → Werk → ISWC/Urheber?")
        for code, name in config.STATUS_LABEL.items():
            schwere = bewertung.SCHWERE[code]
            stufe = "ohne Bewertung" if schwere is None else f"Schwere {schwere}"
            eintrag("spalte_status", name, f"{stufe} · {STATUS_ERKLAERUNG[code]}")

        abschnitt("Trefferart: Wie sicher ist die Zuordnung?")
        for code, name in config.TREFFER_LABEL.items():
            eintrag("spalte_treffer", name, TREFFER_ERKLAERUNG[code])

        abschnitt("Priorität (A / B / C / keine)")
        for code, anzeige, kurz, regel in PRIO_LEGENDE:
            eintrag("spalte_prio", anzeige, f"{kurz}. {regel}", f"prio_{code}")

        abschnitt("Die Regel als Matrix")
        text.window_create("end", window=self._baue_matrix(text))
        text.insert("end", "\n")
        absatz("Tipp: Strg + Mausrad ändert die Schriftgröße in beiden Fenstern, Strg + 0 setzt sie "
               "zurück, Esc schließt.")

    def _baue_matrix(self, text: tk.Text) -> tk.Frame:
        """Prioritätsmatrix als farbige Tabelle, die Werte kommen direkt aus der Bewertungslogik."""
        rahmen = tk.Frame(text, background=FARBE_RAND)
        zeilen = [(["Lücke  \\  Cat_ID", *range(1, 6)], [FARBE_BLAU] * 6)]
        for schwere in (3, 2, 1, 0):
            namen = " /\n    ".join(config.STATUS_LABEL[c] for c, s in bewertung.SCHWERE.items() if s == schwere)
            prios = [bewertung.prioritaet(cat, schwere) for cat in range(1, 6)]
            zeilen.append(([f"{schwere}  {namen}", *prios],
                           ["white", *(PRIO_FARBEN.get(p, "white") for p in prios)]))
        for z, (inhalte, farben) in enumerate(zeilen):
            for s, (inhalt, farbe) in enumerate(zip(inhalte, farben)):
                feld = tk.Label(rahmen, text=inhalt, background=farbe, justify="left",
                                foreground="white" if z == 0 else FARBE_TEXT, padx=10, pady=3,
                                font=self.hilfe_schriften["fett" if z == 0 else "text"],
                                anchor="w" if s == 0 else "center")
                feld.grid(row=z, column=s, sticky="nsew", padx=(1, 1 if s == 5 else 0),
                          pady=(1, 1 if z == len(zeilen) - 1 else 0))
                feld.bind("<MouseWheel>", lambda e: text.yview_scroll(int(-e.delta / 3), "pixels"))
        return rahmen

    # ------------------------------------------------------------------ Hilfen
    @staticmethod
    def _schreibe(feld: tk.Text, text: str) -> None:
        feld.configure(state="normal")
        feld.delete("1.0", "end")
        feld.insert("1.0", text)
        feld.configure(state="disabled")

    def _melde(self, text: str) -> None:
        self._status_text = text
        if self._hilfe_spalte is None:          # eine angezeigte Spaltenhilfe nicht überschreiben
            self.statuszeile.configure(text=text + self._ausgeblendet)


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
