"""Erzeugt die Archetypen für 50 Fathoms aus Bauplänen (Aufbau: archetypen_bau.py).

Nach Änderungen am Setting neu ausführen. tests/test_archetypen_50_fathoms.py
schlägt an, wenn die Dateien nicht mehr zu den Regeln passen.

Aufruf aus backend/:
    python scripts/generiere_archetypen_50_fathoms.py            # Probelauf
    python scripts/generiere_archetypen_50_fathoms.py --apply    # schreibt
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from scripts import archetypen_bau  # noqa: E402

SETTING = "50 Fathoms"

GES, VER, STAE, KON, WIL = "Geschicklichkeit", "Verstand", "Stärke", "Konstitution", "Willenskraft"

BAUPLAENE: dict[str, dict] = {
    "Atani-Kundschafter_A": {
        "profil": ("Atani-Kundschafter", "Ausguck und Späher, der von der Mastspitze gleitet und Gefahren als Erster sieht", "20", "männlich", "Atanisch, Masaquani"),
        "volk": "Atani",
        "handicaps": ["Neugierig", "Loyal", "Phobie_leicht"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Athletik": 8, "Schießen": 8, "Wahrnehmung": 8, "Heimlichkeit": 6, "Überleben": 6, "Seefahrt": 4, "Kämpfen": 4},
        "talente": ["Kundschafter", "Volltreffer"],
        "heldenhaft": "Kundschafter",
        "ausruestung": {"Bogen": 1, "Köcher": 1, "Pfeil": 20, "Dolch": 1, "Fernrohr": 1, "Normale Kleidung": 1, "Reiseproviant (5 Mahlzeiten)": 1, "Wasserschlauch": 1},
        "angelegt": ["Bogen"],
    },
    "Buechsenmacher_A": {
        "profil": ("Büchsenmacher", "Kurzsichtiger Tüftler, der jede Waffe an Bord wieder zum Schießen bringt", "41", "männlich", "Englisch, Masaquani"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Schlechte Augen", "Tick"],
        "einloesen": ["startgeld", "startgeld"],
        "attribute": {VER: 8, GES: 6, STAE: 6, KON: 6},
        "fertigkeiten": {"Reparieren": 8, "Schießen": 6, "Naturwissenschaften": 6, "Allgemeinwissen": 8, "Wahrnehmung": 6, "Seefahrt": 4, "Kämpfen": 4},
        "talente": ["Büchsenmacher", "Reparierengenie"],
        "ausruestung": {"Büchsenmacherwerkzeug": 1, "Doppelläufige Pistole": 1, "Espingole": 1, "Schuss (mit Pulver)": 40, "Schrapnellbombe": 2, "Hammer": 1, "Dolch": 1, "Normale Kleidung": 1},
        "angelegt": ["Doppelläufige Pistole"],
    },
    "Doreen-Infiltrator_A": {
        "profil": ("Doreen-Infiltrator", "Lautloser Jäger aus der Tiefe, der mit dem Messer Rache an den Kehana nimmt", "24", "männlich", "Doreenisch, Masaquani"),
        "volk": "Doreen",
        "handicaps": ["Rachsüchtig_schwer", "Geheimnis", "Loyal"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6},
        "fertigkeiten": {"Heimlichkeit": 8, "Kämpfen": 8, "Athletik": 8, "Diebeskunst": 6, "Wahrnehmung": 6, "Überleben": 6},
        "talente": ["Assassine", "Dieb"],
        "ausruestung": {"Dolch": 2, "Dolch/Messer": 4, "Dietrich": 1, "Wurfhaken und Seil": 1, "Normale Kleidung": 1},
        "angelegt": ["Dolch"],
    },
    "Elementarmagier_A": {
        "profil": ("Elementarmagier", "Gebietet über Wasser und Feuer, heilt die Mannschaft und versteckt sich vor der Inquisition", "33", "weiblich", "Masaquani"),
        "volk": "Masaquani",
        "volk_wahl": VER,
        "handicaps": ["Feind_schwer", "Geheimnis", "Stur"],
        "attribute": {VER: 10, GES: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Zaubern": 10, "Heilen": 6, "Okkultismus": 6, "Wahrnehmung": 6, "Allgemeinwissen": 6, "Überreden": 6, "Kämpfen": 4},
        "talente": ["AH (Elementarmagie)", "Elementarmeisterschaft"],
        "heldenhaft": "Elementarmeisterschaft",
        "wahlen": {"AH (Elementarmagie)": [["Wasser"]], "Elementarmeisterschaft": [["Feuer"]]},
        "maechte": {"Heilung": [], "Geschoss": [], "Waffe verbessern": []},
        "ausruestung": {"Stab": 1, "Dolch": 1, "Buch": 1, "Heilertasche": 1, "Wasserschlauch": 2, "Laterne": 1, "Laternenöl": 3, "Normale Kleidung": 1},
        "angelegt": ["Stab"],
    },
    "Krakenkrieger_A": {
        "profil": ("Krakenkrieger", "Überlebender der Krakenmarine mit Knochenschwert und einer Rechnung mit den Seehexen", "45", "männlich", "Krakenisch, Masaquani"),
        "volk": "Kraken",
        "volk_wahl": "natuerliche_begabung:Zwei freie Talente (ohne Arkanen Hintergrund)",
        "handicaps": ["Ehrenkodex", "Loyal", "Rachsüchtig_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, STAE: 8, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 8, "Athletik": 8, "Seefahrt": 6, "Wahrnehmung": 6, "Heimlichkeit": 6, "Okkultismus": 4, "Einschüchtern": 4},
        "talente": ["Krakenknochenschwert und -rüstung", "Block", "Rundumschlag"],
        "heldenhaft": "Block",
        "ausruestung": {"Krakenknochenschwert": 1, "Krakenknochenrüstung": 1, "Harpune_Fernkampf": 1, "Dolch": 1, "Normale Kleidung": 1},
        "angelegt": ["Krakenknochenschwert", "Krakenknochenrüstung"],
    },
    "Matrose_A": {
        "profil": ("Matrose", "In der Takelage zu Hause, beim Entern als Erster drüben und an Land als Erster blank", "22", "männlich", "Masaquani"),
        "volk": "Masaquani",
        "volk_wahl": GES,
        "handicaps": ["Impulsiv", "Loyal", "Verschwenderisch"],
        "attribute": {GES: 10, VER: 6, STAE: 6, KON: 6},
        "fertigkeiten": {"Athletik": 10, "Seefahrt": 8, "Kämpfen": 6, "Wahrnehmung": 6, "Heimlichkeit": 6, "Reparieren": 4, "Schießen": 4},
        "talente": ["Enterer", "Kletteräffchen"],
        "heldenhaft": "Kletteräffchen",
        "ausruestung": {"Kurzschwert": 1, "Marlspieker": 1, "Dolch/Messer": 2, "Wurfhaken und Seil": 1, "Seil": 1, "Steinschlosspistole": 1, "Schuss (mit Pulver)": 10, "Flasche Grog": 3, "Normale Kleidung": 1},
        "angelegt": ["Kurzschwert"],
    },
    "Pirat_A": {
        "profil": ("Pirat", "Gebrandmarkter Halunke, der dem Strick entkam und dreckig kämpft", "35", "männlich", "Englisch, Masaquani"),
        "volk": "Mensch",
        "handicaps": ["Gezeichnet", "Gierig_leicht", "Verschwenderisch"],
        "attribute": {GES: 8, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 8, "Schießen": 6, "Seefahrt": 6, "Athletik": 6, "Einschüchtern": 6, "Wahrnehmung": 6},
        "talente": ["Beute!", "Schmutziger Kämpfer", "Kielratte"],
        "ausruestung": {"Kurzschwert": 1, "Steinschlosspistole": 1, "Schuss (mit Pulver)": 20, "Dolch": 1, "Haken": 1, "Flasche Grog": 5, "Normale Kleidung": 1},
        "angelegt": ["Kurzschwert"],
    },
    "Schatzjaeger_A": {
        "profil": ("Schatzjäger", "Glückspilz mit einer Karte, einem Dietrich und zu viel Neugier für versunkene Ruinen", "29", "weiblich", "Spanisch, Masaquani"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Gierig_leicht", "Phobie_leicht"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6},
        "fertigkeiten": {"Athletik": 6, "Heimlichkeit": 6, "Diebeskunst": 6, "Kämpfen": 6, "Wahrnehmung": 6, "Allgemeinwissen": 6, "Überleben": 4, "Seefahrt": 4, "Schießen": 4, "Okkultismus": 4},
        "talente": ["Glück", "Schatzjäger", "Dieb"],
        "ausruestung": {"Kurzschwert": 1, "Dietrich": 1, "Karte von Caribdus": 1, "Laterne": 1, "Laternenöl": 3, "Wurfhaken und Seil": 1, "Schaufel": 1, "Normale Kleidung": 1},
        "angelegt": ["Kurzschwert"],
    },
    "Schwarzpulver-Musketier_A": {
        "profil": ("Schwarzpulver-Musketier", "Seesoldat, der die Muskete schneller lädt, als andere zielen", "31", "männlich", "Französisch, Masaquani"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Loyal", "Stur"],
        "attribute": {GES: 8, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Schießen": 8, "Kämpfen": 8, "Athletik": 6, "Wahrnehmung": 6, "Einschüchtern": 6, "Seefahrt": 4},
        "talente": ["Musketier", "Volltreffer", "Soldat"],
        "ausruestung": {"Muskete": 1, "Schuss (mit Pulver)": 30, "Kurzschwert": 1, "Dolch": 1, "Normale Kleidung": 1},
        "angelegt": ["Muskete"],
    },
    "Scurillian-Schmuggler_A": {
        "profil": ("Scurillian-Schmuggler", "Mürrischer Zahlenmensch mit Scheren, der jede Fracht an jeder Hafenwache vorbeibringt", "17", "männlich", "Scurillianisch, Masaquani"),
        "volk": "Scurillian",
        "handicaps": ["Gesucht_schwer", "Gierig_leicht", "Geheimnis"],
        "attribute": {VER: 6, GES: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Überreden": 8, "Heimlichkeit": 6, "Diebeskunst": 6, "Wahrnehmung": 6, "Kämpfen": 6, "Seefahrt": 6, "Allgemeinwissen": 6, "Glücksspiel": 4},
        "talente": ["Händler", "Beziehungen"],
        "ausruestung": {"Karte von Caribdus": 1, "Dietrich": 1, "Laterne mit Visier": 1, "Laternenöl": 3, "Lederbeutel": 2},
        "angelegt": [],
    },
    "Seeoffizier_A": {
        "profil": ("Seeoffizier", "Pflichtbewusster Kapitän, dem die Mannschaft durch jeden Sturm folgt", "38", "männlich", "Englisch, Masaquani"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Loyal", "Verpflichtung_leicht"],
        "einloesen": ["attribut"],
        "attribute": {VER: 8, GES: 8, KON: 6, WIL: 6},
        "fertigkeiten": {"Seefahrt": 8, "Einschüchtern": 8, "Kämpfen": 6, "Überreden": 6, "Wahrnehmung": 6, "Kriegskunst": 4},
        "talente": ["Anführer", "Erfahrener Kapitän"],
        "heldenhaft": "Erfahrener Kapitän",
        "ausruestung": {"Rapier": 1, "Steinschlosspistole": 1, "Schuss (mit Pulver)": 20, "Fernrohr": 1, "Normale Kleidung": 1},
        "angelegt": ["Rapier"],
    },
    "Walfaenger_A": {
        "profil": ("Walfänger", "Gewaltiger Grael, dessen Harpune auch die größten Meeresriesen fällt", "30", "männlich", "Graelisch, Masaquani"),
        "volk": "Grael",
        "handicaps": ["Impulsiv", "Loyal", "Große Klappe"],
        "attribute": {GES: 8, STAE: 10, KON: 8, WIL: 6},
        "fertigkeiten": {"Athletik": 8, "Seefahrt": 8, "Kämpfen": 8, "Überleben": 6, "Einschüchtern": 4},
        "talente": ["Walfänger", "Kräftig"],
        # Für Grael kostet alles das Doppelte, außer was für sie gemacht ist
        "ausruestung": {"Harpune_Fernkampf": 1, "Graelkampfball": 1, "Seil": 1, "Normale Kleidung": 1, "Reiseproviant (5 Mahlzeiten)": 1},
        "preise": {"Harpune_Fernkampf": 200, "Seil": 10, "Normale Kleidung": 40, "Reiseproviant (5 Mahlzeiten)": 20},
        "angelegt": ["Graelkampfball"],
    },
    "Windmagier_A": {
        "profil": ("Windmagier", "Krake und Bordmagier, der Segel füllt, Verfolger bremst und das Wetter riecht", "52", "männlich", "Krakenisch, Masaquani"),
        "volk": "Kraken",
        "volk_wahl": "natuerliche_begabung:+10 Machtpunkte (mit Arkanem Hintergrund)",
        "handicaps": ["Neugierig", "Loyal", "Vorsichtig"],
        "attribute": {VER: 8, GES: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Zaubern": 8, "Seefahrt": 8, "Okkultismus": 6, "Wahrnehmung": 6, "Athletik": 6, "Kämpfen": 4},
        "talente": ["AH (Elementarmagie)", "Windsinn"],
        "wahlen": {"AH (Elementarmagie)": [["Luft"]]},
        "maechte": {"Zephir": [], "Besänftigen": [], "Abwehren": []},
        "ausruestung": {"Stab": 1, "Dolch": 1, "Fernrohr": 1, "Karte von Caribdus": 1, "Normale Kleidung": 1},
        "angelegt": ["Stab"],
    },
}


def baue_archetyp(kennung: str) -> tuple[dict, dict]:
    return archetypen_bau.baue_archetyp(SETTING, kennung, BAUPLAENE[kennung])


def pfad_fuer(kennung: str) -> Path:
    return archetypen_bau.pfad_fuer(SETTING, kennung)


if __name__ == "__main__":
    archetypen_bau.main(SETTING, BAUPLAENE)
