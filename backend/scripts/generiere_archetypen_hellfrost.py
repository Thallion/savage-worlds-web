"""Erzeugt die Archetypen für Hellfrost aus Bauplänen (Aufbau: archetypen_bau.py).

Alle haben vier Aufstiege, damit Talente für Fortgeschrittene dabei sind. Die
Ausrüstung der Eisengilde und der Stab der Heahmagier kosten nichts ("preise").

Nach Änderungen am Setting neu ausführen. tests/test_archetypen_hellfrost.py
schlägt an, wenn die Dateien nicht mehr zu den Regeln passen.

Aufruf aus backend/:
    python scripts/generiere_archetypen_hellfrost.py            # Probelauf
    python scripts/generiere_archetypen_hellfrost.py --apply    # schreibt
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from scripts import archetypen_bau  # noqa: E402

SETTING = "Hellfrost"

GES, VER, STAE, KON, WIL = "Geschicklichkeit", "Verstand", "Stärke", "Konstitution", "Willenskraft"

BAUPLAENE: dict[str, dict] = {
    "Herdritterin_A": {
        "profil": ("Gytha Leofricsdohtor", "Herdritterin: Schildritterin, die Reisende gegen die Bestien des Helfrosts verteidigt", "28", "weiblich", "Saxa, Handelssprache, Frostzunge"),
        "volk": "Mensch_Saxa",
        "volk_wahl": "talent",
        "handicaps": ["Ehrenkodex", "Schwur_schwer"],
        "einloesen": ["attribut", "startgeld", "fertigkeit"],
        "attribute": {KON: 8, WIL: 8, STAE: 6, VER: 6},
        "fertigkeiten": {"Überleben": 8, "Kämpfen": 6, "Reiten": 6, "Wahrnehmung": 6, "Einschüchtern": 4, "Heilen": 4},
        "talente": ["Herdritter"],
        "aufstiege": [("attribut", STAE), ("fertigkeit", "Kämpfen"), ("talent", "Warmblüter"), ("talent", "Block")],
        "ausruestung": {"Langschwert": 1, "Kettenhemd, kurz": 1, "Mittlerer Schild": 1, "Reitpferd": 1, "Sattel": 1, "Winterkleidung": 1, "Decke": 1, "Wochenration": 1},
        "angelegt": ["Langschwert", "Kettenhemd, kurz", "Mittlerer Schild"],
    },
    "Skalde_A": {
        "profil": ("Wiglaf Skulisunu", "Skalde: Sänger und Geschichtenerzähler, dessen Lieder Wunden schließen und Krieger beflügeln", "31", "männlich", "Saxa, Handelssprache, Altsaxa, Anari, Zwergisch, Finnari, Tuomi, Herdelfisch"),
        "volk": "Mensch_Saxa",
        "volk_wahl": "talent",
        "handicaps": ["Heldenhaft", "Große Klappe", "Loyal"],
        "attribute": {VER: 8, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Gesangsmagie": 8, "Wissen (Folklore)": 8, "Darbietung": 6, "Überreden": 6, "Allgemeinwissen": 6, "Wahrnehmung": 6, "Kämpfen": 4},
        "talente": ["AH (Gesangsmagie)", "Anführer", "Linguist (Hellfrost)"],
        "maechte": {"Kriegersegen": [], "Heilung": [], "Furcht": []},
        "aufstiege": [("talent", "Neue Mächte", {"Charismatische Aura": [], "Eigenschaft erhöhen/senken": []}), ("attribut", WIL), ("fertigkeit", "Überreden", "Darbietung"), ("talent", "Meisterhafter Erzähler")],
        "ausruestung": {"Speer, Kurz-": 1, "Lederrüstung": 1, "Kleiner Schild": 1, "Leier": 1, "Winterkleidung": 1, "Schreibutensilien": 1, "Schlafsack": 1, "Rucksack": 1, "Wochenration": 1},
        "angelegt": ["Speer, Kurz-", "Lederrüstung", "Kleiner Schild"],
    },
    "Weghueter_A": {
        "profil": ("Brude Dreifinger Tolarggan", "Weghüter: Berittener Beschützer der Landstraßen, der jeden Hinterhalt riecht", "36", "männlich", "Tuomi, Handelssprache, Orkisch"),
        "volk": "Mensch_Tuomi",
        "volk_wahl": "talent",
        "handicaps": ["Heldenhaft", "Rachsüchtig_leicht", "Vorsichtig"],
        "einloesen": ["startgeld", "fertigkeit"],
        "attribute": {GES: 8, KON: 6, STAE: 6, VER: 6},
        "fertigkeiten": {"Kämpfen": 8, "Reiten": 6, "Überleben": 6, "Schießen": 6, "Wahrnehmung": 6, "Heimlichkeit": 6, "Athletik": 6, "Einschüchtern": 4},
        "talente": ["Weghüter", "Aufmerksamkeit"],
        "aufstiege": [("attribut", STAE), ("fertigkeit", "Schießen", "Reiten"), ("talent", "Kräftig"), ("talent", "Kampfreflexe")],
        "ausruestung": {"Streitaxt": 1, "Kettenhemd, kurz": 1, "Mittlerer Schild": 1, "Bogen": 1, "Köcher (fasst 20 Pfeile)": 1, "Pfeil": 20, "Reitpferd": 1, "Sattel": 1, "Winterkleidung": 1},
        "angelegt": ["Streitaxt", "Kettenhemd, kurz", "Mittlerer Schild"],
    },
    "Priesterin-Ullrs_A": {
        "profil": ("Pirkka Aho", "Priesterin Ullrs: Jägerin aus dem hohen Norden, deren Pfeile der Gott der Jagd selbst lenkt", "33", "weiblich", "Finnari, Handelssprache, Taigaelfisch"),
        "volk": "Mensch_Finnar",
        "volk_wahl": "talent",
        "handicaps": ["Schwur_schwer", "Stur", "Misstrauisch_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, WIL: 8, VER: 6, STAE: 6},
        "fertigkeiten": {"Glaube": 8, "Schießen": 8, "Heimlichkeit": 8, "Überleben": 6, "Wahrnehmung": 6, "Kämpfen": 4},
        "talente": ["AH (Wunder)", "Volltreffer"],
        "wahlen": {"AH (Wunder)": [["Ullr"]]},
        "maechte": {"Zielen": [], "Tierfreund": [], "Verstricken": []},
        "aufstiege": [("attribut", KON), ("talent", "Neue Mächte", {"Festmahl": [], "Sicherer Schritt": []}), ("fertigkeit", "Überleben"), ("talent", "Meisterschütze")],
        "ausruestung": {"Bogen": 1, "Köcher (fasst 20 Pfeile)": 1, "Pfeil": 20, "Pfeil, Fleischreißer-": 5, "Lederrüstung": 1, "Dolch": 1, "Winterkleidung": 1, "Felle": 1, "Schneeschuhe": 1, "Schlafsack": 1, "Rucksack": 1, "Wochenration": 1, "Schlagstein und Feuerstahl": 1},
        "angelegt": ["Bogen", "Lederrüstung"],
    },
    "Heahmagier_A": {
        "profil": ("Magier-Ritter Emeric ap-Rochad", "Heahmagier: Adeliger der Magokratie, dessen Macht mit jeder Runde Vorbereitung wächst", "34", "männlich", "Anari, Handelssprache, Klassisches Anari, Zwergisch, Herdelfisch"),
        "volk": "Mensch_Anari",
        "volk_wahl": "talent",
        "handicaps": ["Arrogant", "Chauvinistisch_leicht", "Verpflichtung_leicht"],
        "attribute": {VER: 10, KON: 6, WIL: 6},
        "fertigkeiten": {"Heahmagie": 10, "Wissen (Übernatürliches)": 8, "Überreden": 6, "Allgemeinwissen": 6, "Wahrnehmung": 6, "Kämpfen": 4, "Recherche": 4},
        "talente": ["Adelig (Hellfrost)", "AH (Heahmagie)", "Alte Familie"],
        "wahlen": {"Stab verstärken": [["Schaden"]]},
        "maechte": {"Geschoss": [], "Abwehren": [], "Betäuben": []},
        "aufstiege": [("talent", "Neue Mächte", {"Schutz": [], "Aufheben": []}), ("attribut", VER), ("fertigkeit", "Heahmagie", "Wissen (Übernatürliches)"), ("talent", "Stab verstärken")],
        "ausruestung": {"Stab": 1, "Maßgeschneiderte Kleidung": 1, "Reitpferd": 1, "Sattel": 1, "Winterkleidung": 1, "Schreibutensilien": 1, "Foliant des Wissens (+1)": 1, "Alchemistischer Gegenstand (Anfänger)": 2},
        "preise": {"Stab": 0},
        "angelegt": ["Stab"],
    },
    "Soeldner-der-Eisengilde_A": {
        "profil": ("Garth ap-Bovert", "Söldner der Eisengilde: Karawanenwache, die im Schildwall am gefährlichsten ist", "30", "männlich", "Anari, Handelssprache"),
        "volk": "Mensch_Anari",
        "volk_wahl": "talent",
        "handicaps": ["Ehrenkodex", "Loyal", "Gierig_leicht"],
        "einloesen": ["attribut"],
        "attribute": {STAE: 8, KON: 8, WIL: 6, GES: 6},
        "fertigkeiten": {"Kämpfen": 8, "Wahrnehmung": 6, "Einschüchtern": 6, "Athletik": 6, "Reiten": 4, "Heilen": 4, "Schießen": 4},
        "talente": ["Söldner der Eisengilde", "Kräftig"],
        "aufstiege": [("attribut", GES), ("talent", "Erstschlag"), ("fertigkeit", "Schießen", "Athletik"), ("talent", "Block")],
        "ausruestung": {"Langschwert": 1, "Kettenhemd, kurz": 1, "Mittlerer Schild": 1, "Kettenhaube": 1, "Kettenbeinzeug": 1, "Armbrust": 1, "Armbrustbolzen": 10, "Schlafsack": 1, "Rucksack": 1, "Wochenration": 1},
        "preise": {"Langschwert": 0, "Kettenhemd, kurz": 0, "Mittlerer Schild": 0},
        "angelegt": ["Langschwert", "Kettenhemd, kurz", "Mittlerer Schild", "Kettenhaube", "Kettenbeinzeug"],
    },
    "Gnadensschwester_A": {
        "profil": ("Schwester Elianor", "Gnadensschwester: Heilerin und Kräuterkundige, die Freund und Feind verbindet", "38", "weiblich", "Anari, Handelssprache, Saxa, Engrosi"),
        "volk": "Mensch_Anari",
        "volk_wahl": "talent",
        "handicaps": ["Pazifist_schwer", "Heldenhaft"],
        "attribute": {VER: 8, WIL: 8, KON: 6},
        "fertigkeiten": {"Heilen": 8, "Wissen (Alchemie)": 8, "Überleben": 6, "Überreden": 6, "Wahrnehmung": 6, "Allgemeinwissen": 6, "Reiten": 4},
        "talente": ["Gnadensschwester", "Kräutermagie", "Charismatisch"],
        "aufstiege": [("attribut", VER), ("fertigkeit", "Heilen", "Wissen (Alchemie)"), ("talent", "Selbstlos"), ("talent", "Tapfer")],
        "ausruestung": {"Heilertasche": 1, "Kräutertasche": 1, "Kräuterheilmittel (beliebig)": 2, "Kräuter, getrocknet": 4, "Winterkleidung": 1, "Normale Kleidung": 1, "Schlafsack": 1, "Beutel": 2},
    },
    "Paladin-der-Scaetha_A": {
        "profil": ("Aife ap-Argius", "Paladin der Scaetha: Göttliche Schlächterin, die ruhelose Tote zurück ins Grab schickt", "29", "weiblich", "Anari, Handelssprache"),
        "volk": "Mensch_Anari",
        "volk_wahl": "talent",
        "handicaps": ["Schwur_schwer", "Rachsüchtig_leicht", "Grimmig"],
        "einloesen": ["startgeld", "fertigkeit"],
        "attribute": {WIL: 8, STAE: 8, KON: 6},
        "fertigkeiten": {"Kämpfen": 8, "Glaube": 8, "Einschüchtern": 6, "Reiten": 4, "Wissen (Übernatürliches)": 4, "Überreden": 6},
        "talente": ["AH (Wunder)", "Auserwählter"],
        "wahlen": {"AH (Wunder)": [["Scaetha"]]},
        "maechte": {"Untote schwächen": [], "Waffe verbessern": [], "Heilung": []},
        "aufstiege": [("attribut", GES), ("fertigkeit", "Athletik", "Reiten"), ("talent", "Tapfer"), ("talent", "Jünger Scaethas")],
        "ausruestung": {"Langschwert": 1, "Kettenhemd, lang": 1, "Mittlerer Schild": 1, "Kettenhaube": 1, "Winterkleidung": 1, "Wurfaxt": 2, "Dolch": 1, "Laterne": 1, "Öl (halber Liter)": 2, "Schlafsack": 1, "Rucksack": 1, "Wochenration": 1},
        "angelegt": ["Langschwert", "Kettenhemd, lang", "Mittlerer Schild", "Kettenhaube"],
    },
    "Reliquius_A": {
        "profil": ("Foxglove", "Reliquius: Grabräuberin im Auftrag des Reliquiars, die jede Falle findet, bevor sie zuschnappt", "32", "weiblich", "Engrosi, Handelssprache, Anari, Klassisches Anari"),
        "volk": "Engro",
        "volk_wahl": "heimlich:Diebeskunst",
        "handicaps": ["Neugierig", "Gierig_leicht", "Stur"],
        "attribute": {GES: 8, VER: 8, KON: 6},
        "fertigkeiten": {"Diebeskunst": 8, "Heimlichkeit": 8, "Athletik": 8, "Wahrnehmung": 8, "Wissen (Übernatürliches)": 6, "Schießen": 6, "Überleben": 4},
        "talente": ["Reliquiar (Reliquius)", "Dieb"],
        "aufstiege": [("attribut", GES), ("fertigkeit", "Diebeskunst", "Heimlichkeit"), ("talent", "Flink"), ("talent", "Ausweichen")],
        "ausruestung": {"Dolch": 1, "Schleuder": 1, "Schleuderstein": 20, "Dietriche": 1, "Kletterausrüstung": 1, "Enterhaken": 1, "Laterne": 1, "Öl (halber Liter)": 1, "Rucksack": 1, "Umhängetasche, wasserdicht": 1},
        "angelegt": ["Schleuder"],
    },
    "Pruegler_A": {
        "profil": ("Rodgar", "Prügler: Ordnungshüter der Engros, dessen Schleuder auch Riesen Respekt beibringt", "35", "männlich", "Engrosi, Handelssprache"),
        "volk": "Engro",
        "volk_wahl": "heimlich:Heimlichkeit",
        "handicaps": ["Ehrenkodex", "Loyal", "Stur"],
        "attribute": {GES: 8, STAE: 6, WIL: 8, KON: 6},
        "fertigkeiten": {"Schießen": 8, "Kämpfen": 6, "Einschüchtern": 6, "Wahrnehmung": 6, "Athletik": 6, "Überreden": 6, "Umhören": 4},
        "talente": ["Prügler", "Volltreffer"],
        "aufstiege": [("attribut", GES), ("fertigkeit", "Schießen", "Kämpfen"), ("talent", "Tapfer"), ("talent", "Meisterschütze")],
        "ausruestung": {"Schleuder": 1, "Schleuderstein": 30, "Streitkolben": 1, "Lederrüstung": 1, "Kleiner Schild": 1, "Winterkleidung": 1, "Pfeife, Signal-": 1, "Laterne, Blend-": 1, "Öl (halber Liter)": 1, "Pfeife, Raucher-": 1, "Pfeifenkraut, 5 Dosen pro Beutel": 1},
        "angelegt": ["Streitkolben", "Lederrüstung", "Kleiner Schild"],
    },
    "Klingentaenzer_A": {
        "profil": ("Melasion Morgentau", "Klingentänzer: Elfischer Elitekrieger, der mit zwei Klingen durch die Reihen der Feinde wirbelt", "140", "männlich", "Herdelfisch, Handelssprache, Schlachtenzunge"),
        "volk": "Herdelf",
        "handicaps": ["Übermütig", "Loyal", "Verpflichtung_leicht"],
        "attribute": {GES: 10, STAE: 6, KON: 6, VER: 6},
        "fertigkeiten": {"Kämpfen": 10, "Athletik": 8, "Überleben": 6, "Heimlichkeit": 6, "Wahrnehmung": 6, "Darbietung": 4, "Provozieren": 4},
        "talente": ["Beidhändiger Kampf", "Klingentänzer"],
        "aufstiege": [("talent", "Beidhändig"), ("attribut", GES), ("fertigkeit", "Kämpfen", "Athletik"), ("talent", "Ausweichen")],
        "ausruestung": {"Kurzschwert": 2, "Lederrüstung": 1, "Felle": 1},
        "angelegt": ["Kurzschwert", "Lederrüstung"],
    },
    "Waldhueterin_A": {
        "profil": ("Lilime Blattrascheln", "Waldhüterin: Druidin mit Bogen, der die Tiere des Waldes zuflüstern, wer ihn betritt", "155", "weiblich", "Herdelfisch, Handelssprache, Arborisch, Fae"),
        "volk": "Herdelf",
        "handicaps": ["Schwur_schwer", "Misstrauisch_leicht", "Vorsichtig"],
        "attribute": {VER: 8, GES: 8, STAE: 6, KON: 6},
        "fertigkeiten": {"Druidenmagie": 8, "Schießen": 8, "Wahrnehmung": 8, "Überleben": 6, "Heimlichkeit": 6, "Athletik": 6},
        "talente": ["AH (Druidentum)", "Waldhüter"],
        "maechte": {"Verstricken": [], "Heilung": [], "Sicherer Schritt": []},
        "aufstiege": [("attribut", VER), ("fertigkeit", "Druidenmagie", "Überleben"), ("talent", "Tierempathie"), ("talent", "Neue Mächte", {"Barriere": [], "Unterschlupf": []})],
        "ausruestung": {"Bogen": 1, "Köcher (fasst 20 Pfeile)": 1, "Pfeil": 15, "Pfeil, Signal-": 5, "Lederrüstung": 1, "Dolch": 1, "Winterkleidung": 1, "Schlafsack": 1, "Rucksack": 1, "Heilertasche": 1, "Wochenration": 1},
        "angelegt": ["Bogen", "Lederrüstung"],
    },
    "Spaeher_A": {
        "profil": ("Schattenweber", "Späher: Führer durch die gefrorene Einöde, der auf Skiern lautlos aus dem Schneetreiben auftaucht", "180", "männlich", "Taigaelfisch, Handelssprache, Frostzunge, Finnari"),
        "volk": "Taigaelf",
        "handicaps": ["Neugierig", "Vorsichtig", "Loyal"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 8, WIL: 6, KON: 6, STAE: 6},
        "fertigkeiten": {"Überleben": 8, "Schießen": 8, "Heimlichkeit": 8, "Wahrnehmung": 8, "Athletik": 6, "Kämpfen": 4},
        "talente": ["Naturbursche"],
        "aufstiege": [("talent", "Schneegänger"), ("attribut", GES), ("fertigkeit", "Schießen", "Heimlichkeit"), ("talent", "Schneeläufer")],
        "ausruestung": {"Bogen": 1, "Köcher (fasst 20 Pfeile)": 1, "Pfeil": 20, "Pfeil, panzerbrechender": 5, "Lederrüstung": 1, "Handaxt": 1, "Felle": 1, "Skier": 1, "Schutzbrille": 1, "Schlafsack": 1, "Rucksack": 1, "Wochenration": 1, "Seil (Hanf, 10 m)": 1},
        "angelegt": ["Bogen", "Lederrüstung"],
    },
    "Runenmagier_A": {
        "profil": ("Ljot Stahlhand", "Runenmagier: Zwergischer Schmied, der seiner Axt mit der Rune der Schneide Biss verleiht", "95", "männlich", "Zwergisch, Handelssprache, Saxa, Altsaxa"),
        "volk": "Frostzwerg",
        "handicaps": ["Ehrenkodex", "Gierig_leicht", "Stur"],
        "attribute": {VER: 8, STAE: 8, KON: 8},
        "fertigkeiten": {"Runenmagie": 8, "Wissen (Übernatürliches)": 8, "Kämpfen": 6, "Reparieren": 6, "Überleben": 4},
        "talente": ["AH (Runenmagie)", "Runenkenntnis"],
        "wahlen": {"AH (Runenmagie)": [["Rune der Schneide"]], "Runenkenntnis": [["Rune der Schneide"]]},
        "maechte": {"Eigenschaft erhöhen/senken": [], "Kriegslied": [], "Waffe verbessern": []},
        "aufstiege": [("attribut", VER), ("fertigkeit", "Runenmagie", "Wissen (Übernatürliches)"), ("talent", "Kräftig"), ("talent", "Schmerzresistenz")],
        "ausruestung": {"Streitaxt": 1, "Schuppenpanzer": 1, "Kettenhaube": 1, "Dolch": 1, "Schleifstein": 1, "Rucksack": 1, "Wochenration": 1},
        "angelegt": ["Streitaxt", "Schuppenpanzer", "Kettenhaube"],
    },
    "Hrimmagierin_A": {
        "profil": ("Yrsa Reifhand", "Hrimmagierin: Als Frostblut verstoßen, macht sie die Kälte zu ihrer Waffe", "24", "weiblich", "Saxa, Handelssprache, Frostzunge, Finnari, Altsaxa"),
        "volk": "Frostblut",
        "handicaps": ["Rachsüchtig_schwer", "Geheimnis", "Misstrauisch_leicht"],
        "einloesen": ["attribut"],
        "attribute": {VER: 10, KON: 8, WIL: 6},
        "fertigkeiten": {"Hrimmagie": 10, "Überleben": 6, "Wahrnehmung": 6, "Einschüchtern": 6, "Wissen (Übernatürliches)": 6, "Kämpfen": 4},
        "talente": ["AH (Hrimmagie)"],
        "maechte": {"Geschoss": [], "Verstricken": []},
        "aufstiege": [("talent", "Neue Mächte", {"Abwehren": [], "Betäuben": []}), ("attribut", WIL), ("fertigkeit", "Wissen (Übernatürliches)", "Überleben"), ("talent", "Neue Mächte", {"Flächenschlag": [], "Barriere": []})],
        "ausruestung": {"Stab": 1, "Dolch": 1, "Normale Kleidung": 1, "Talisman der Nornen": 1, "Schneeschuhe": 1, "Schlafsack": 1, "Rucksack": 1, "Schreibutensilien": 1},
        "angelegt": ["Stab"],
    },
    "Elementaristin_A": {
        "profil": ("Cailis Funkenhaar Argentocoxus", "Elementaristin: Feuermagierin und freie Agentin, die dem Winter mit Flammen antwortet", "26", "weiblich", "Tuomi, Handelssprache, Anari, Saxa"),
        "volk": "Mensch_Tuomi",
        "volk_wahl": "talent",
        "handicaps": ["Impulsiv", "Übermütig"],
        "einloesen": ["attribut"],
        "attribute": {VER: 8, GES: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Elementarmagie": 8, "Wissen (Übernatürliches)": 6, "Provozieren": 6, "Überreden": 6, "Athletik": 6, "Heimlichkeit": 6, "Wahrnehmung": 6, "Kämpfen": 4},
        "talente": ["AH (Elementarmagie)", "Neue Mächte"],
        "wahlen": {"AH (Elementarmagie)": [["Feuer"]]},
        "maechte": {"Geschoss": [], "Strahl": [], "Licht/Dunkelheit": [], "Abwehren": [], "Waffe verbessern": []},
        "aufstiege": [("attribut", VER), ("fertigkeit", "Elementarmagie", "Wissen (Übernatürliches)"), ("talent", "Neue Mächte", {"Entdecken/Verbergen": [], "Elementarmanipulation": []}), ("talent", "Kampfreflexe")],
        "ausruestung": {"Stab": 1, "Dolch": 1, "Winterkleidung": 1, "Schlafsack": 1, "Rucksack": 1, "Schriftrollenbehälter, wasserdicht": 1, "Alchemistischer Gegenstand (Anfänger)": 2, "Wochenration": 1},
        "angelegt": ["Stab"],
    },
}


def baue_archetyp(kennung: str) -> tuple[dict, dict]:
    return archetypen_bau.baue_archetyp(SETTING, kennung, BAUPLAENE[kennung])


def pfad_fuer(kennung: str) -> Path:
    return archetypen_bau.pfad_fuer(SETTING, kennung)


if __name__ == "__main__":
    archetypen_bau.main(SETTING, BAUPLAENE)
