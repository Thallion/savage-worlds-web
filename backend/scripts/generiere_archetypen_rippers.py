"""Erzeugt die Archetypen für Rippers aus Bauplänen (Aufbau: archetypen_bau.py).

Alle haben vier Aufstiege, damit Talente für Fortgeschrittene wie Wolfsjäger
oder Chirurg dabei sind. Zusätzlich zum gemeinsamen Aufbau nennt jeder Bauplan
die "fraktion"; Fraktionstalente anderer Fraktionen sind ein Fehler.

Nach Änderungen am Setting neu ausführen. tests/test_archetypen_rippers.py
schlägt an, wenn die Dateien nicht mehr zu den Regeln passen.

Aufruf aus backend/:
    python scripts/generiere_archetypen_rippers.py            # Probelauf
    python scripts/generiere_archetypen_rippers.py --apply    # schreibt
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from scripts import archetypen_bau  # noqa: E402

SETTING = "Rippers"

GES, VER, STAE, KON, WIL = "Geschicklichkeit", "Verstand", "Stärke", "Konstitution", "Willenskraft"

BAUPLAENE: dict[str, dict] = {
    "Akshara-Kathat_A": {
        "fraktion": "Venatoren",
        "profil": ("Akshara Kathat", "Venatorin: Akrobatin mit Ripperklauen, die zuschlägt, bevor das Monster es tut", "27", "weiblich", "Hindi, Englisch"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Rachsüchtig_leicht", "Loyal"],
        "attribute": {GES: 8, STAE: 8, KON: 6},
        "fertigkeiten": {"Kämpfen": 8, "Athletik": 8, "Heimlichkeit": 8, "Wahrnehmung": 6, "Einschüchtern": 4, "Okkultismus": 4, "Überleben": 4},
        "talente": ["Gerechter Zorn", "Akrobat", "Erstschlag"],
        "aufstiege": [("attribut", GES), ("fertigkeit", "Kämpfen", "Athletik"), ("talent", "Flink"), ("talent", "Kampfakrobat")],
        "ausruestung": {"Ripperklauen": 1, "Lederrüstung": 1, "Dolch/Messer": 1, "Holzpflock": 2, "Hammer": 1, "Weihwasser (Phiole)": 1},
        "angelegt": ["Ripperklauen", "Lederrüstung"],
    },
    "Der-Yankee_A": {
        "fraktion": "Maskierte Kreuzritter",
        "profil": ("Der Yankee", "Maskierter Kreuzritter: Tüftler mit Geheimidentität, Mini-Armbrust und Trickbolzen", "42", "männlich", "Englisch, Deutsch, Französisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Rachsüchtig_schwer", "Geheimnis", "Chauvinist_leicht"],
        "attribute": {VER: 8, GES: 8, WIL: 6},
        "fertigkeiten": {"Verrückte Wissenschaft": 8, "Reparieren": 8, "Schießen": 8, "Darbietung": 6, "Kämpfen": 4},
        "talente": ["AH (Verrückte Wissenschaft)", "Herausragendes Individuum", "Ausweichen", "Tarnidentität"],
        "heldenhaft": "Ausweichen",
        "maechte": {"Geschoss": []},
        "aufstiege": [("talent", "Neue Mächte", {"Schutz": [], "Verstricken": []}), ("attribut", KON), ("fertigkeit", "Wahrnehmung", "Athletik"), ("talent", "Bastler")],
        "ausruestung": {"Mini-Armbrust": 1, "Miniaturbolzen, Holz (10)": 1, "Miniaturbolzen, Silber (10)": 1, "Trickbolzen (Fesseln)": 1, "Trickbolzen (Explosiv)": 1, "Lederkostüm": 1},
        "angelegt": ["Mini-Armbrust", "Lederkostüm"],
    },
    "Die-Suffragette_A": {
        "fraktion": "Maskierte Kreuzritter",
        "profil": ("Die Suffragette", "Maskierte Kreuzritterin: Kampfkünstlerin, die für mehr als das Wahlrecht kämpft", "24", "weiblich", "Englisch, Kantonesisch"),
        "volk": "Mensch",
        "handicaps": ["Selbstjustiz", "Impulsiv"],
        "attribute": {GES: 8, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 8, "Athletik": 8, "Heimlichkeit": 6, "Darbietung": 6, "Überreden": 6, "Wahrnehmung": 6, "Provozieren": 4},
        "talente": ["Herausragendes Individuum", "Block", "Kampfkünstler", "Tarnidentität"],
        "heldenhaft": "Block",
        "aufstiege": [("attribut", GES), ("fertigkeit", "Kämpfen", "Athletik"), ("talent", "Akrobat"), ("talent", "Kampfakrobat")],
        "ausruestung": {"Kampfstab": 1, "Dolch/Messer (Silber)": 1, "Holzpflock": 2, "Lederkostüm": 1, "Weihwasser (Phiole)": 2, "Seil, Seide (3 m)": 3},
        "angelegt": ["Kampfstab", "Lederkostüm"],
    },
    "Henrietta-Fane_A": {
        "fraktion": "Wissenschaftler",
        "profil": ("Dr. Henrietta Fane", "Wissenschaftlerin: Chirurgin, die Rippertech einsetzt und selbst ein Implantat trägt", "36", "weiblich", "Englisch, Deutsch, Französisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Geheimnis", "Vorsichtig"],
        "einloesen": ["startgeld", "fertigkeit"],
        "attribute": {VER: 8, KON: 6, WIL: 8},
        "fertigkeiten": {"Heilen": 8, "Wissen (Rippertech)": 8, "Naturwissenschaften": 8, "Recherche": 4, "Wahrnehmung": 6, "Überreden": 6, "Schießen": 4},
        "talente": ["Rippertech", "Arkaner Drogist"],
        "aufstiege": [("attribut", VER), ("fertigkeit", "Heilen", "Wissen (Rippertech)"), ("talent", "Heiler"), ("talent", "Chirurg")],
        "ausruestung": {"Retinatransplantat": 1, "Handwerkszeug": 1, "Sonnenbrille": 1, "Derringer": 1, "Kugeln, mittel (50)": 1, "Schwerer Mantel": 1, "Morphium (Dosis)": 3, "Ledermappe": 1, "Schreibzeug": 1, "Taschenuhr": 1},
        "angelegt": ["Derringer", "Schwerer Mantel"],
    },
    "Esmeralda-Dalca_A": {
        "fraktion": "Altweltler",
        "profil": ("Dr. Esmeralda Dalca", "Altweltlerin: Nervenärztin aus Siebenbürgen, die mit Hypnose heilt und verwirrt", "39", "weiblich", "Rumänisch, Deutsch, Englisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Geheimnis_schwer", "Außenseiter", "Loyal"],
        "attribute": {VER: 8, KON: 6, WIL: 8},
        "fertigkeiten": {"Psionik": 8, "Heilen": 6, "Überreden": 6, "Wahrnehmung": 8, "Okkultismus": 6, "Allgemeinwissen": 6, "Kämpfen": 4},
        "talente": ["AH (Psionik)", "Irrenarzt", "Dunkler Fatalismus"],
        "maechte": {"Gedankenlesen": [], "Verwirrung": [], "Betäuben": []},
        "aufstiege": [("fertigkeit", "Heilen", "Überreden"), ("talent", "Neue Mächte", {"Eigenschaft erhöhen/senken": [], "Furcht": []}), ("attribut", VER), ("talent", "Mentalist")],
        "ausruestung": {"Stockdegen": 1, "Taschenuhr": 1, "Ledermappe": 1, "Schreibzeug": 1, "Holzpflock": 1, "Knoblauch (Bund)": 1, "Weihwasser (Phiole)": 1},
        "angelegt": ["Stockdegen"],
    },
    "Irina-Capello_A": {
        "fraktion": "Frazers Streiter",
        "profil": ("Irina Capello", "Frazers Streiterin: Archäologin, die alte Inschriften liest und in jede Gruft klettert", "26", "weiblich", "Italienisch, Englisch, Altägyptisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Impulsiv"],
        "attribute": {VER: 8, GES: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Geisteswissenschaften": 8, "Recherche": 6, "Wahrnehmung": 6, "Überleben": 6, "Okkultismus": 6, "Athletik": 6, "Schießen": 4},
        "talente": ["Wer wagt, gewinnt", "Linguist", "Zweite Heimat"],
        "aufstiege": [("fertigkeit", "Schießen", "Heimlichkeit"), ("attribut", GES), ("fertigkeit", "Recherche", "Wahrnehmung"), ("talent", "Weltreisender")],
        "ausruestung": {"Pistole": 1, "Kugeln, mittel (50)": 1, "Lederrüstung": 1, "Enterhaken und Seil (15 m)": 1, "Laterne": 1, "Lampenöl": 3, "Schaufel": 1, "Kompass": 1, "Buch (leer, 50 Seiten)": 1, "Schreibzeug": 1},
        "angelegt": ["Pistole", "Lederrüstung"],
    },
    "Jacob-Whitlock_A": {
        "fraktion": "Altweltler",
        "profil": ("Jacob Whitlock", "Altweltler: Wolfsjäger der Karpaten mit Gewehr, Silberkugeln und eiserner Geduld", "44", "männlich", "Englisch, Rumänisch, Ungarisch"),
        "volk": "Mensch",
        "handicaps": ["Arrogant", "Rachsüchtig_leicht", "Verpflichtung_leicht"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6},
        "fertigkeiten": {"Schießen": 8, "Heimlichkeit": 8, "Überleben": 6, "Wahrnehmung": 6, "Kämpfen": 6, "Athletik": 6, "Reiten": 4},
        "talente": ["Dunkler Fatalismus", "Volltreffer", "Kräftig"],
        "aufstiege": [("attribut", WIL), ("fertigkeit", "Kämpfen", "Athletik"), ("talent", "Bodenständig"), ("talent", "Wolfsjäger")],
        "ausruestung": {"Gewehr": 1, "Kugeln, groß (50)": 1, "Kugeln, groß, Silber (10)": 1, "Dolch/Messer (Silber)": 1, "Lederrüstung": 1, "Winterdecke": 1, "Wassertasche": 1},
        "angelegt": ["Gewehr", "Lederrüstung"],
    },
    "James-Denton_A": {
        "fraktion": "Venatoren",
        "profil": ("James Denton", "Venator: Revolverheld aus Texas, der Monster beidhändig mit Silberkugeln eindeckt", "30", "männlich", "Englisch, Spanisch"),
        "volk": "Mensch",
        "handicaps": ["Übermütig", "Große Klappe", "Rachsüchtig_leicht"],
        "attribute": {GES: 8, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Schießen": 8, "Reiten": 8, "Kämpfen": 6, "Athletik": 6, "Überleben": 4, "Glücksspiel": 4, "Einschüchtern": 4},
        "talente": ["Beidhändiger Fernkampf", "Beidhändig", "Schnell"],
        "aufstiege": [("attribut", GES), ("fertigkeit", "Schießen", "Reiten"), ("talent", "Ruhige Hände"), ("talent", "Schnellfeuer")],
        "ausruestung": {"Pistole": 2, "Kugeln, mittel (50)": 1, "Kugeln, mittel, Silber (10)": 2, "Dolch/Messer": 1, "Schwerer Mantel": 1},
        "angelegt": ["Pistole", "Schwerer Mantel"],
    },
    "Jonathan-Williams_A": {
        "fraktion": "Hexenjäger",
        "profil": ("Jonathan Williams", "Hexenjäger: Unbeirrbarer Eiferer mit Säbel und Schutzzeichen, an dem Magie abprallt", "48", "männlich", "Englisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Eiferer", "Stur"],
        "attribute": {GES: 6, STAE: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Kämpfen": 6, "Schießen": 6, "Einschüchtern": 8, "Überreden": 6, "Wahrnehmung": 6, "Okkultismus": 4, "Recherche": 4},
        "talente": ["Amulette und Schutzzeichen", "Arkane Resistenz", "Auserwählter"],
        "aufstiege": [("attribut", GES), ("fertigkeit", "Kämpfen", "Schießen"), ("talent", "Starke Arkane Resistenz"), ("talent", "Monsterjäger")],
        "wahlen": {"Monsterjäger": [["Spruchzauberer"]]},
        "ausruestung": {"Säbel": 1, "Steinschlosspistole": 1, "Pulver und Kugel (50)": 1, "Schwerer Mantel": 1, "Weihwasser (Phiole)": 2, "Taschenbuch": 1, "Salz (5kg Sack)": 1},
        "angelegt": ["Säbel", "Schwerer Mantel"],
    },
    "Mustapha-El-Amin_A": {
        "fraktion": "Rosenkreuzer",
        "profil": ("Mustapha El-Amin", "Rosenkreuzer: Gelehrter Magier aus Kairo, der seine geächtete Kunst verbergen muss", "53", "männlich", "Arabisch, Englisch, Altägyptisch, Latein, Griechisch"),
        "volk": "Mensch",
        "handicaps": ["Geheimnis_schwer", "Außenseiter", "Loyal"],
        "attribute": {VER: 10, KON: 6, WIL: 6},
        "fertigkeiten": {"Zaubern": 10, "Okkultismus": 8, "Geisteswissenschaften": 6, "Recherche": 4, "Wahrnehmung": 6, "Kämpfen": 4},
        "talente": ["AH (Magie)", "Mystischer Pakt", "Linguist"],
        "maechte": {"Abwehren": [], "Arkanes entdecken/verbergen": [], "Elementarmanipulation": []},
        "aufstiege": [("talent", "Neue Mächte", {"Geschoss": [], "Aufheben": []}), ("fertigkeit", "Geisteswissenschaften", "Wahrnehmung"), ("talent", "Machtpunkte"), ("talent", "Zauberer")],
        "ausruestung": {"Stockdegen": 1, "Lederrüstung": 1, "Buch (leer, 50 Seiten)": 1, "Schreibzeug": 1, "Behälter für Schriftrollen": 2, "Kerzen (Dutzend)": 1, "Spiegel": 1},
        "angelegt": ["Stockdegen", "Lederrüstung"],
    },
    "Tara-LaGrange_A": {
        "fraktion": "Venatoren",
        "profil": ("Tara LaGrange", "Venatorin: Vampirjägerin aus New Orleans, die ihren Trupp mit der Armbrust anführt", "20", "weiblich", "Englisch, Französisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Heldenhaft", "Rachsüchtig_leicht", "Verpflichtung_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Schießen": 8, "Kämpfen": 8, "Heimlichkeit": 8, "Wahrnehmung": 6, "Okkultismus": 6, "Provozieren": 4},
        "talente": ["Gerechter Zorn", "Bodenständig"],
        "aufstiege": [("attribut", WIL), ("talent", "Auserwählter"), ("talent", "Anführer"), ("talent", "Monsterjäger")],
        "wahlen": {"Monsterjäger": [["Vampire"]]},
        "ausruestung": {"Armbrust": 1, "Bolzen, Holz (5)": 2, "Bolzen, Silber (5)": 1, "Lederrüstung": 1, "Holzpflock": 4, "Hammer": 1, "Weihwasser (Phiole)": 1},
        "angelegt": ["Armbrust", "Lederrüstung"],
    },
    "Vater-Hartell_A": {
        "fraktion": "Orden des Heiligen Georg",
        "profil": ("Vater Frederick Hartell", "Orden des Heiligen Georg: Heiler und Seelsorger, der mit Weihwasser gegen Vampire zieht", "57", "männlich", "Englisch, Latein, Deutsch"),
        "volk": "Mensch",
        "handicaps": ["Schwur_schwer", "Verpflichtung_leicht", "Loyal"],
        "attribute": {VER: 6, STAE: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Glaube": 8, "Heilen": 6, "Überreden": 8, "Kämpfen": 6, "Wahrnehmung": 6, "Okkultismus": 4},
        "talente": ["AH (Wunder)", "Auserwählter", "Heiler"],
        "maechte": {"Heilung": [], "Schutz": []},
        "aufstiege": [("talent", "Neue Mächte", {"Linderung": [], "Licht/Dunkelheit": []}), ("attribut", WIL), ("fertigkeit", "Glaube", "Überreden"), ("talent", "Heiliger/Unheiliger Krieger")],
        "ausruestung": {"Schlagstock": 1, "Heiliges Symbol": 1, "Schwerer Mantel": 1, "Weihwasser (Phiole)": 5, "Holzpflock": 2, "Hammer": 1, "Knoblauch (Bund)": 1, "Laterne": 1, "Lampenöl": 1},
        "angelegt": ["Schlagstock", "Schwerer Mantel"],
    },
    "Vater-McBain_A": {
        "fraktion": "Orden des Heiligen Georg",
        "profil": ("Vater McBain", "Orden des Heiligen Georg: Ergrauter Priester aus Dublin, dessen Lied allen Mut macht", "61", "männlich", "Englisch, Irisch, Latein"),
        "volk": "Mensch",
        "handicaps": ["Schwur_schwer", "Loyal", "Stur"],
        "attribute": {GES: 6, VER: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Glaube": 8, "Kämpfen": 6, "Okkultismus": 6, "Provozieren": 6, "Überreden": 6, "Geisteswissenschaften": 4, "Schießen": 4},
        "talente": ["AH (Wunder)", "Auserwählter", "Lied des Heiligen Georg"],
        "maechte": {"Abwehren": [], "Schutz": []},
        "aufstiege": [("talent", "Neue Mächte", {"Strahl": [], "Aufheben": []}), ("attribut", WIL), ("talent", "Machtpunkte"), ("talent", "Heiliger/Unheiliger Krieger")],
        "ausruestung": {"Schlagstock": 1, "Heiliges Symbol": 1, "Schwerer Mantel": 1, "Steinschlosspistole": 1, "Pulver und Kugel (50)": 1, "Weihwasser (Phiole)": 3, "Taschenbuch": 1, "Gin, Flasche": 1},
        "angelegt": ["Schlagstock", "Schwerer Mantel"],
    },
}


def baue_archetyp(kennung: str) -> tuple[dict, dict]:
    return archetypen_bau.baue_archetyp(SETTING, kennung, BAUPLAENE[kennung])


def pfad_fuer(kennung: str) -> Path:
    return archetypen_bau.pfad_fuer(SETTING, kennung)


if __name__ == "__main__":
    archetypen_bau.main(SETTING, BAUPLAENE)
