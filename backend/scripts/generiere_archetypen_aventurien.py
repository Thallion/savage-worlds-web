"""Erzeugt die Archetypen für Savage Aventurien aus Bauplänen.

Jeder Bauplan läuft Schritt für Schritt durch die Endpunkte der Spiellogik,
genau wie ein Klick im Editor. Rang, Voraussetzungen, Punkte und Geld werden
dabei geprüft; "Trotzdem auswählen" gibt es nicht. Danach folgen Prüfungen,
die die App nur anzeigt (offene Punkte, Mindeststärke, Rüstungsbeschränkung).

Nach Änderungen am Setting neu ausführen. tests/test_archetypen_aventurien.py
schlägt an, wenn die Dateien nicht mehr zu den Regeln passen.

Aufruf aus backend/:
    python scripts/generiere_archetypen_aventurien.py            # Probelauf
    python scripts/generiere_archetypen_aventurien.py --apply    # schreibt
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.api import spiellogik  # noqa: E402
from app.schemas.spiellogik import SpiellogikRequest  # noqa: E402
from app.services.archetypen import ARCHETYPEN_DIR  # noqa: E402
from app.services.aufstiege import charakter_rang  # noqa: E402
from app.services.charakter_init import initialisiere_charakter_daten, load_setting  # noqa: E402
from app.services.macht_auspraegungen import gewaehlte_auspraegungen  # noqa: E402

SETTING = "Savage Aventurien"
# Fester Zeitstempel, damit derselbe Bauplan immer dieselbe Datei ergibt
ZEITSTEMPEL = "2026-12-23 12:00:00"

GES, VER, STAE, KON, WIL = "Geschicklichkeit", "Verstand", "Stärke", "Konstitution", "Willenskraft"

# Aufbau eines Bauplans:
#   attribute/fertigkeiten  Zielwerte bei der Erschaffung (Volksboni inklusive)
#   einloesen               Handicap-Punkte für "attribut", "fertigkeit", "startgeld"
#                           (Talente bezahlen ihre 2 Punkte beim Wählen selbst)
#   talente                 Talente der Erschaffung, ohne die automatischen
#   maechte                 {Macht: [Ausprägungen]}
#   aufstiege               ("attribut", X) | ("fertigkeit", X[, Y]) | ("talent", X[, {Macht: [...]}])
#   wahlen                  {Talent: [[Auswahl je Kopie]]}, am Ende gesetzt
#   ausruestung             {Gegenstand: Anzahl}; "angelegt": was davon getragen wird
BAUPLAENE: dict[str, dict] = {
    "Alissa_A": {
        "profil": ("Alissa", "Rahjageweihte – sinnenfrohe Tänzerin, Trösterin und Friedensstifterin", "23", "weiblich", "Garethi, Tulamidya"),
        "volk": "Mensch",
        "handicaps": ["Impulsiv", "Pazifist_leicht", "Amorös_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 6, KON: 6, WIL: 10},
        "fertigkeiten": {"Glaube": 10, "Überreden": 10, "Darbietung": 8, "Heilen": 4, "Kämpfen": 4},
        "talente": ["AH (Wunder: Rahja)", "Gassenwissen"],
        "maechte": {
            "Empathie": ["Rahjas Begehren", "Freundschaftliches Auftreten"],
            "Linderung": ["Rahjas Rauschsegen", "Klarer Geist"],
            "Eigenschaft erhöhen/senken": ["Schleier der Verführung (Roter Schleier)"],
        },
        "aufstiege": [
            ("talent", "Attraktiv"),
            ("fertigkeit", "Wahrnehmung", "Götter & Kulte"),
            ("talent", "Neue Mächte", {
                "Heilung": ["Schleier der Träume (Roter Schleier)"],
                "Betäuben": ["Friedvoller Rausch"],
            }),
        ],
        "ausruestung": {"Roter Schleier": 1, "Dolch": 1, "Feine Kleidung": 1, "Reisekleidung": 1, "Geweihtenpaket": 1,
                        "Musikinstrument": 1, "Wein, Flasche": 2},
        "angelegt": ["Dolch"],
    },
    "Angrond_A": {
        "profil": ("Angrond", "Streuner – großmäuliger Einbrecher mit flinken Fingern und zwei Klingen", "22", "männlich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Phobie_schwer", "Tick", "Große Klappe"],
        "attribute": {GES: 8, VER: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Athletik": 8, "Heimlichkeit": 8, "Diebeskunst": 8, "Kämpfen": 6, "Wahrnehmung": 6, "Provozieren": 6},
        "talente": ["Schurke", "Glück", "Beidhändig"],
        "ausruestung": {"Degen": 1, "Dolch": 1, "Wurf-Dolch/Messer": 3, "Gambeson (Wattierter Waffenrock)": 1, "Diebespaket": 1,
                        "Reisekleidung": 1, "Würfel": 1},
        "angelegt": ["Degen", "Dolch", "Gambeson (Wattierter Waffenrock)"],
    },
    "Egnus": {
        "profil": ("Egnus", "Druidischer Alchemist – kauziger Alter, der Kräuter, Erdkraft und Elixiere verbindet", "65", "männlich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Alt", "Feind_schwer"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 8, KON: 6, WIL: 8},
        "fertigkeiten": {"Zaubern (WIL)": 8, "Alchemie": 8, "Überleben": 6, "Magie & Sphärenkunde": 6, "Recherche": 4, "Sprache": 4,
                         "Kämpfen": 4, "Wahrnehmung": 6, "Allgemeinwissen": 6, "Einschüchtern": 6},
        "talente": ["AH (Druide)", "AH (Alchemist)"],
        "maechte": {
            "Eigenschaft erhöhen/senken": ["Kraft aus der Erde (Druidendolch)"],
            "Schutz vor Naturgewalten": ["Wasseratem"],
            "Elementarmanipulation": ["Haselbusch", "Schnitt durch Stein (Druidensichel)"],
            "Verstricken": ["Sumpfstrudel"],
            "Furcht": ["Angst auslösen"],
            "Geschoss": ["Flug des Dolches (Druidendolch)"],
            "Heilung": ["Balsam Salabunde", "Klarum Purum"],
            "Betäuben": ["Atemnot"],
        },
        "aufstiege": [
            ("talent", "Chemiker"),
            ("talent", "Machtpunkte"),
            ("attribut", VER),
            ("talent", "Neue Mächte", {
                "Barriere": ["Dornenwand"],
                "Aufspüren": ["Kräuterernte (Druidensichel)", "Gespür des Dolches (Druidendolch)"],
            }),
            ("fertigkeit", "Alchemie", "Einschüchtern"),
            ("attribut", WIL),
            ("fertigkeit", "Zaubern (WIL)", "Magie & Sphärenkunde"),
            ("talent", "Meisterlicher Alchemist"),
        ],
        "ausruestung": {"Druidendolch": 1, "Druidensichel": 1, "Kampfstab": 1, "Robe mit Kapuze": 1, "Alchemistentasche": 1,
                        "Alchemistenpaket": 1, "Alchemistenfeuer": 3, "Zauberkomponentenbeutel": 1, "Herbarium Kuslikum": 1},
        "angelegt": ["Kampfstab", "Robe mit Kapuze"],
    },
    "Furun_A": {
        "profil": ("Furun", "Tulamidischer Klingentänzer – hitzköpfiger Meister zweier Krummsäbel", "34", "männlich", "Tulamidya, Garethi"),
        "volk": "Mensch",
        "handicaps": ["Impulsiv", "Große Klappe", "Sanftmütig"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 8, "Athletik": 6, "Reiten": 6, "Wahrnehmung": 6, "Heimlichkeit": 6, "Überreden": 6,
                         "Provozieren": 6, "Götter & Kulte": 4},
        "talente": ["Beidhändig", "Beidhändiger Kampf"],
        "aufstiege": [
            ("talent", "Aufmerksamkeit"),
            ("talent", "Schnell"),
            ("attribut", STAE),
            ("talent", "Block"),
            ("talent", "Schneller Angriff"),
            ("talent", "Riposte"),
            ("attribut", GES),
            ("fertigkeit", "Kämpfen", "Athletik"),
            ("talent", "Harter Block"),
            ("talent", "Blitzschneller Angriff"),
            ("attribut", KON),
            ("talent", "Duellant"),
            ("fertigkeit", "Reiten", "Götter & Kulte"),
        ],
        "ausruestung": {"Krummsäbel": 2, "Dolch": 1, "Kettenhemd": 1, "Baburiner Hut": 1, "Beinschienen, Leder": 1,
                        "Abenteurerpaket": 1, "Reisekleidung": 1},
        "angelegt": ["Krummsäbel", "Kettenhemd", "Baburiner Hut", "Beinschienen, Leder"],
    },
    "Hesindian_A": {
        "profil": ("Hesindian", "Gildenmagier – kurzsichtiger Adept, der jedem Rätsel nachgeht", "21", "männlich", "Garethi, Bosparano"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Schlechte Augen_leicht", "Tick"],
        "einloesen": ["attribut"],
        "attribute": {VER: 10, KON: 6, WIL: 8},
        "fertigkeiten": {"Zaubern (VER)": 10, "Magie & Sphärenkunde": 8, "Recherche": 6, "Allgemeinwissen": 6, "Sprache": 4, "Kämpfen": 4},
        "talente": ["AH (Magier)", "Machtpunkte"],
        "maechte": {
            "Geschoss": ["Fulminictus"],
            "Heilung": ["Balsam Salabunde"],
            "Blenden": ["Blitz dich find"],
            "Schutz": ["Armatrutz"],
            "Arkaner Schutz": ["Gardianum"],
            "Arkanes entdecken/verbergen": ["Odem Arcanum", "Analys Arkanstruktur"],
            "Licht/Dunkelheit": ["Flim Flam", "Ewige Flamme (Magierstab)"],
        },
        "ausruestung": {"Magierstab": 1, "Kampfstab": 1, "Dolch": 1, "Magierpaket": 1, "Zauberkomponentenbeutel": 1,
                        "Hilffreycher Leytfaden des wandernden Adepten": 1, "Vergrößerungsglas": 1, "Reisekleidung": 1},
        "angelegt": ["Kampfstab"],
    },
    "Leomara_A": {
        "profil": ("Leomara", "Kriegerin – junge Offizierin, die von vorn führt und zu ihrem Wort steht", "25", "weiblich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Loyal", "Phobie_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 6, STAE: 8, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 6, "Kriegskunst": 6, "Einschüchtern": 6, "Überreden": 6, "Wahrnehmung": 6, "Athletik": 6,
                         "Reiten": 6, "Heilen": 4},
        "talente": ["Kämpfer", "Anführer"],
        "ausruestung": {"Langschwert": 1, "Dolch": 1, "Mittlerer Schild": 1, "Kettenhemd": 1, "Kettenbeinlinge": 1, "Kettenhaube": 1,
                        "Söldnerpaket": 1, "Reisekleidung": 1},
        "angelegt": ["Langschwert", "Mittlerer Schild", "Kettenhemd", "Kettenbeinlinge", "Kettenhaube"],
    },
    "Leuhold_F": {
        "profil": ("Leuhold von Eschenfurt", "Rondrageweihter Schwertbruder – ehrenvoll, tapfer, naiv und treu", "24", "männlich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Ehrenkodex", "Loyal", "Idealistisch"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, STAE: 10, KON: 6, WIL: 6},
        "fertigkeiten": {"Kämpfen": 10, "Athletik": 6, "Glaube": 6, "Einschüchtern": 6, "Reiten": 4},
        "talente": ["AH (Wunder: Rondra)", "Rundumschlag"],
        "maechte": {
            "Waffe verbessern": ["Göttliche Klinge"],
            "Schutz": ["Rondras wundersame Rüstung"],
            "Eigenschaft erhöhen/senken": ["Opfergang"],
        },
        "aufstiege": [
            ("attribut", WIL),
            ("talent", "Neue Mächte", {"Einfluss": ["Ehrenhafter Zweikampf"], "Linderung": ["Bann der Furcht"]}),
            ("fertigkeit", "Glaube", "Einschüchtern"),
            ("fertigkeit", "Heilen", "Götter & Kulte"),
        ],
        "ausruestung": {"Zweihandschwert": 1, "Dolch": 1, "Kettenhemd": 1, "Kettenhaube": 1, "Kettenbeinlinge": 1,
                        "Geweihtenpaket": 1, "Reisekleidung": 1},
        "angelegt": ["Zweihandschwert", "Kettenhemd", "Kettenhaube", "Kettenbeinlinge"],
    },
    "Radrosch_A": {
        "profil": ("Radrosch", "Zwergischer Geode – wortkarger Hüter von Fels, Feuer und Getier", "88", "männlich", "Rogolan, Garethi"),
        "volk": "Zwerg",
        "handicaps": ["Einzelgänger", "Misstrauisch_leicht", "Grimmig"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 6, STAE: 6, KON: 8, WIL: 8},
        "fertigkeiten": {"Zaubern (WIL)": 8, "Überleben": 6, "Kämpfen": 6, "Athletik": 6, "Wahrnehmung": 6, "Einschüchtern": 6,
                         "Magie & Sphärenkunde": 4},
        "talente": ["AH (Geode)"],
        "maechte": {
            "Elementarmanipulation": ["Beherrscher der Flammen (Lebensring)", "Macht über Regen (Lebensring)", "Hartes schmelze"],
            "Schutz vor Naturgewalten": ["Wasserbann (Lebensring)"],
            "Heilung": ["Heilkräfte der Natur (Lebensring)"],
            "Eigenschaft erhöhen/senken": ["Attributo (Körperkraft)"],
            "Graben": [],
        },
        "aufstiege": [
            ("talent", "Tiermeister"),
            ("talent", "Machtpunkte"),
            ("attribut", VER),
            ("talent", "Elementarer Meister"),
            ("talent", "Neue Mächte", {"Barriere": ["Steinwand"], "Wachsen/Schrumpfen": ["Riesengestalt"]}),
            ("talent", "Magische Handlung"),
            ("attribut", WIL),
            ("fertigkeit", "Zaubern (WIL)", "Überleben"),
            ("talent", "Naturbursche"),
        ],
        "wahlen": {"Magische Handlung": [["Trank des ungehinderten Weges", "Gestalt aus Rauch"]]},
        "ausruestung": {"Lebensring": 1, "Kampfstab": 1, "Wildnispaket": 1, "Zauberkomponentenbeutel": 1, "Reisekleidung": 1},
        "angelegt": ["Kampfstab"],
    },
    "Romoxosch_A": {
        "profil": ("Romoxosch", "Zwergischer Söldner – Armbruster und Schlosser, den Gold in jede Tiefe lockt", "61", "männlich", "Rogolan, Garethi"),
        "volk": "Zwerg",
        "handicaps": ["Gierig_schwer", "Misstrauisch_leicht", "Nichtschwimmer"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 6, STAE: 8, KON: 8, WIL: 6},
        "fertigkeiten": {"Kämpfen": 6, "Schießen": 6, "Diebeskunst": 6, "Reparieren": 6, "Athletik": 6, "Wahrnehmung": 6,
                         "Einschüchtern": 4, "Überleben": 4},
        "talente": ["Mutig"],
        "ausruestung": {"Streitaxt": 1, "Schwere Armbrust": 1, "Bolzen (10)": 2, "Kettenhemd": 1, "Zwergenhelm": 1,
                        "Diebeswerkzeug": 1, "Abenteurerpaket": 1, "Reisekleidung": 1},
        "angelegt": ["Streitaxt", "Kettenhemd", "Zwergenhelm"],
    },
    "Ssrrhyl_A": {
        "profil": ("Ssrrhyl", "Achaz-Geweihter der H’Szint, die Menschen Hesinde nennen – belesen, vorlaut, vorsichtig", "31", "männlich", "Rssahh, Garethi"),
        "volk": "Achaz",
        "handicaps": ["Feige", "Große Klappe", "Chauvinistisch_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, VER: 8, KON: 6, WIL: 8},
        "fertigkeiten": {"Glaube": 8, "Allgemeinwissen": 8, "Götter & Kulte": 6, "Magie & Sphärenkunde": 6, "Recherche": 4,
                         "Sprache": 4, "Heilen": 4},
        "talente": ["AH (Wunder: Hesinde)"],
        "maechte": {
            "Arkanes entdecken/verbergen": ["Blick der Weberin", "Sicht auf Madas Welt"],
            "Verwirrung": ["Zweifel schüren"],
            "Abwehren": ["Schonfrist"],
        },
        "aufstiege": [
            ("talent", "Neue Mächte", {"Linderung": ["Klarer Geist"], "Schutz": ["Schlangenhaut (Schlangenstab)"]}),
            ("talent", "Machtpunkte"),
            ("talent", "Gnade"),
            ("talent", "Kühler Kopf"),
            ("talent", "Neue Mächte", {
                "Sprachen sprechen": ["Hoftag der Sprachen", "Entzifferung"],
                "Arkaner Schutz": ["Magieschutz", "Wall gegen Schadensmagie (Buch der Schlange, Schlangenstab)"],
            }),
            ("talent", "Schnelle Machtregeneration"),
            ("talent", "Neue Mächte", {
                "Tier Beschwören": ["Schlangenruf", "Schlangenstab"],
                "Eigenschaft erhöhen/senken": ["Canyzeths Weisheit"],
            }),
        ],
        "ausruestung": {"Schlangenstab": 1, "Kampfstab": 1, "Kaltwetterkleidung": 1, "Reisekleidung": 1, "Geweihtenpaket": 1,
                        "Annalen des Götteralters": 1},
        "angelegt": ["Kampfstab"],
    },
    "Tallula_A": {
        "profil": ("Tallula", "Tsageweihte – quirlige Heilerin, die Streit lieber wegtanzt als austrägt", "20", "weiblich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Pazifist_leicht", "Schwur_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Glaube": 8, "Athletik": 8, "Kämpfen": 6, "Heilen": 6, "Überreden": 6, "Wahrnehmung": 6, "Darbietung": 4},
        "talente": ["AH (Wunder: Tsa)", "Aufmerksamkeit"],
        "maechte": {
            "Heilung": ["Eidechsenregeneration", "Tsas Lebensschutz"],
            "Schutz": ["Eidechsenhaut"],
            "Abwehren": ["Friedvolle Aura", "Aura der Friedfertigkeit (Prisma, Eidechsenkleidung)"],
        },
        "aufstiege": [
            ("talent", "Neue Mächte", {
                "Linderung": ["Freiheit des Lichts (Prisma)"],
                "Schutz vor Naturgewalten": ["Zuflucht finden"],
            }),
            ("talent", "Gnade"),
            ("talent", "Tierempathie"),
            ("talent", "Neue Mächte", {"Heiligtum": ["Aura des Regenbogens"], "Gestaltwandeln": ["Eidechsengestalt"]}),
            ("talent", "Beziehungen"),
            ("attribut", GES),
            ("talent", "Neue Mächte", {"Arkaner Schutz": ["Magieschutz"], "Aufspüren": ["Göttlicher Fingerzeig"]}),
        ],
        "ausruestung": {"Prisma": 1, "Kampfstab": 1, "Feine Kleidung": 1, "Reisekleidung": 1, "Geweihtenpaket": 1, "Heilertasche": 1,
                        "Schleuder": 1, "Schleudersteine (20)": 1},
        "angelegt": ["Kampfstab"],
    },
    "Valerio_F": {
        "profil": ("Valerio Tarnell", "Phexgeweihter – charmanter Streuner, Meisterdieb und gesuchter Schelm", "27", "männlich", "Garethi, Bosparano"),
        "volk": "Mensch",
        "handicaps": ["Gesucht_schwer", "Gierig_leicht", "Amorös_leicht"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Diebeskunst": 8, "Heimlichkeit": 8, "Überreden": 8, "Glaube": 6, "Athletik": 6, "Wahrnehmung": 6, "Kämpfen": 4},
        "talente": ["AH (Wunder: Phex)", "Attraktiv"],
        "maechte": {
            "Verriegeln/Entriegeln": ["Phexens Meisterschlüssel"],
            "Empathie": ["Mondsilberzunge", "Ehrliche Geschäfte (Mondamulett)"],
            "Dunkelsicht": ["Auge des Mondes"],
        },
        "aufstiege": [
            ("talent", "Charismatisch"),
            ("talent", "Dieb"),
            ("fertigkeit", "Überreden"),
            ("talent", "Großes Glück"),
        ],
        "ausruestung": {"Mondamulett": 1, "Rapier": 1, "Dolch": 1, "Gambeson (Wattierter Waffenrock)": 1, "Feine Kleidung": 1,
                        "Reisekleidung": 1, "Diebespaket": 1},
        "angelegt": ["Rapier", "Gambeson (Wattierter Waffenrock)"],
    },
    # --- Ergänzungen: Völker und Traditionen, die bisher fehlten ---
    "Alari_A": {
        "profil": ("Alari Sternenlied", "Auelfische Zauberweberin – Sängerin und Bogenschützin, der die Menschen ein Rätsel bleiben", "124", "weiblich", "Isdira, Garethi"),
        "volk": "Elf",
        "handicaps": ["Neugierig", "Sanftmütig", "Vorsichtig"],
        "attribute": {GES: 6, VER: 6, STAE: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Zaubern (WIL)": 8, "Darbietung": 8, "Schießen": 6, "Athletik": 6, "Heimlichkeit": 6, "Überleben": 4, "Kämpfen": 4},
        "talente": ["AH (Fey)", "Magische Handlung"],
        "maechte": {
            "Heilung": ["Balsam Salabunde"],
            "Empathie": ["Bannbaladin", "Sensibar"],
            "Blenden": ["Blitz dich find"],
            "Schutz": ["Armatrutz"],
        },
        "wahlen": {"Magische Handlung": [["Melodie der Kunstfertigkeit", "Lied der Erholung"]]},
        "ausruestung": {"Seeleninstrument": 1, "Kurzbogen": 1, "Pfeile (20)": 2, "Wolfsmesser": 1, "Ledertunika": 1,
                        "Lederbeinlinge": 1, "Wildnispaket": 1, "Reisekleidung": 1},
        "angelegt": ["Wolfsmesser", "Ledertunika", "Lederbeinlinge"],
    },
    "Radegunde_A": {
        "profil": ("Radegunde Moosgrund", "Krötenhexe – spitzzüngige Kräuterfrau mit Vertrautem, Besen und langem Gedächtnis", "38", "weiblich", "Garethi"),
        "volk": "Mensch",
        "handicaps": ["Geheimnis_schwer", "Rachsüchtig_leicht", "Eitel"],
        "attribute": {GES: 6, VER: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Zaubern (WIL)": 8, "Magie & Sphärenkunde": 4, "Fliegen": 6, "Heilen": 6, "Überreden": 6, "Wahrnehmung": 6,
                         "Alchemie": 4, "Überleben": 4},
        "talente": ["AH (Hexe)", "Magische Handlung", "Flugsalbe"],
        "maechte": {
            "Strahl": ["Hexengalle"],
            "Heilung": ["Hexenspeichel", "Heilsüppchen (Hexenkessel)"],
            "Arkaner Schutz": ["Schleier der Unwissenheit"],
        },
        "wahlen": {"Magische Handlung": [["Hexenschuss", "Ängste mehren"]]},
        "ausruestung": {"Fluggerät": 1, "Hexenkessel": 1, "Dolch": 1, "Heilertasche": 1, "Herbarium Kuslikum": 1,
                        "Abenteurerpaket": 1, "Umhang, leicht (mit Kapuze)": 1},
        "angelegt": ["Dolch"],
    },
    "Swafgard_A": {
        "profil": ("Swafgard Hjalmsdottir", "Thorwalsche Seekriegerin – laut, treu und stets als Erste über der Bordwand", "26", "weiblich", "Thorwalsch, Garethi"),
        "volk": "Mensch",
        "handicaps": ["Übermütig", "Loyal", "Große Klappe"],
        "einloesen": ["attribut"],
        "attribute": {GES: 6, STAE: 8, KON: 8, WIL: 6},
        "fertigkeiten": {"Kämpfen": 8, "Athletik": 6, "Seefahrt": 6, "Einschüchtern": 6, "Überleben": 4, "Sagen & Legenden": 4,
                         "Provozieren": 4},
        "talente": ["Barbar", "Kräftig"],
        "ausruestung": {"Streitaxt": 1, "Wurfaxt": 2, "Holzschild": 1, "Kettenhemd": 1, "Kettenhaube": 1, "Lederbeinlinge": 1,
                        "Kaltwetterkleidung": 1, "Söldnerpaket": 1},
        "angelegt": ["Streitaxt", "Holzschild", "Kettenhemd", "Kettenhaube", "Lederbeinlinge"],
    },
    "Tobo_A": {
        "profil": ("Tobo Wirbelwind", "Schelm – von Kobolden aufgezogen, nimmt nichts ernst außer einem guten Streich", "19", "männlich", "Garethi, Koboldisch"),
        "volk": "Mensch",
        "handicaps": ["Neugierig", "Tick", "Anhänglich"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, KON: 6, WIL: 8},
        "fertigkeiten": {"Zaubern (WIL)": 8, "Darbietung": 6, "Provozieren": 6, "Diebeskunst": 6, "Heimlichkeit": 6, "Athletik": 6,
                         "Überreden": 6},
        "talente": ["AH (Schelm)", "Glück"],
        "maechte": {
            "Illusion": ["Auris Illusionis", "Oculus Illusionis"],
            "Verwirrung": ["Massenverwirrung (Narrenkappe)"],
            "Linderung": ["Trösten (Schelmenspielzeug)"],
        },
        "wahlen": {"Magische Handlung": [["Juckpulver", "Schelmenkleister"]]},
        "ausruestung": {"Narrenkappe": 1, "Schelmenspielzeug": 1, "Schleuder": 1, "Schleudersteine (20)": 1,
                        "Gambeson (Wattierter Waffenrock)": 1, "Unterhalterpaket": 1, "Falscher Bart": 1, "Würfel": 1},
        "angelegt": ["Gambeson (Wattierter Waffenrock)"],
    },
    "Elko_A": {
        "profil": ("Elko Fuchsfährte", "Halbelfischer Waldläufer – Fährtenleser und Schütze, nirgends ganz zu Hause", "29", "männlich", "Garethi, Isdira"),
        "volk": "Halbelf",
        "volk_wahl": "talent",
        "handicaps": ["Einzelgänger", "Misstrauisch_leicht", "Vorsichtig"],
        "einloesen": ["attribut"],
        "attribute": {GES: 8, VER: 6, STAE: 6, KON: 6, WIL: 6},
        "fertigkeiten": {"Schießen": 8, "Überleben": 6, "Heimlichkeit": 8, "Athletik": 6, "Wahrnehmung": 6, "Kämpfen": 6, "Heilen": 4},
        "talente": ["Waldläufer", "Volltreffer"],
        "ausruestung": {"Kompositbogen": 1, "Pfeile (20)": 2, "Kurzschwert": 1, "Dolch": 1, "Lederharnisch": 1, "Lederbeinlinge": 1,
                        "Wildnispaket": 1, "Reisekleidung": 1},
        "angelegt": ["Kurzschwert", "Lederharnisch", "Lederbeinlinge"],
    },
}


class BauplanFehler(Exception):
    pass


def _seiten(wert) -> int:
    treffer = re.search(r"\d+", str(wert or ""))
    return int(treffer.group()) if treffer else 0


class _Bau:
    """Ein entstehender Charakter; jede Aktion bricht bei Ablehnung ab."""

    def __init__(self, kennung: str, plan: dict):
        self.kennung, self.plan = kennung, plan
        self.setting = load_setting(SETTING)
        self.daten = initialisiere_charakter_daten(plan["profil"][0], SETTING)

    def fehler(self, text: str) -> BauplanFehler:
        return BauplanFehler(f"{self.kennung}: {text}")

    def tu(self, aktion, element: str | None = None, **felder) -> None:
        antwort = aktion(SpiellogikRequest(charakter_daten=self.daten, element_name=element, **felder))
        if not antwort.success:
            raise self.fehler(f"{aktion.__name__}({element}): {antwort.message}")
        self.daten = antwort.charakter_daten or self.daten

    def fertigkeit_steigern(self, name: str) -> None:
        # Über dem Attribut fragt die App nur nach; bezahlt wird das Doppelte
        self.tu(spiellogik.fertigkeit_steigern, name, ignoriere_pruefungen=True)

    def maechte(self, maechte: dict[str, list[str]]) -> None:
        for macht, auspraegungen in maechte.items():
            self.tu(spiellogik.macht_waehlen, macht)
            unbekannt = set(auspraegungen) - {a["name"] for a in self.setting["maechte"][macht].get("auspraegungen", [])}
            if unbekannt:
                raise self.fehler(f"{macht}: Ausprägung unbekannt: {sorted(unbekannt)}")
            if auspraegungen:
                self.tu(spiellogik.macht_auspraegungen, macht, auswahl=auspraegungen)

    def erschaffung(self) -> None:
        plan = self.plan
        self.daten["profil_daten"] = dict(zip(("Name", "Konzept", "Alter", "Geschlecht", "Sprachen"), plan["profil"]))
        self.tu(spiellogik.volk_waehlen, plan["volk"])
        if plan.get("volk_wahl"):
            self.tu(spiellogik.volk_wahl, plan["volk_wahl"])
        for handicap in plan["handicaps"]:
            self.tu(spiellogik.handicap_waehlen, handicap)
        for option in plan.get("einloesen", []):
            self.tu(spiellogik.handicap_punkte_einloesen, option)
        for name, ziel in plan["attribute"].items():
            while self.daten["attribute"][name]["wert"] < ziel:
                self.tu(spiellogik.attribut_steigern, name)
        for name, ziel in plan["fertigkeiten"].items():
            def fertig() -> bool:
                w = self.daten["fertigkeiten"][name]["wuerfel"]
                return w["modifier"] > -2 and w["value"] >= ziel
            while not fertig():
                self.fertigkeit_steigern(name)
        for talent in plan["talente"]:
            self.tu(spiellogik.talent_waehlen, talent)
        self.maechte(plan.get("maechte", {}))
        for name, anzahl in plan["ausruestung"].items():
            self.tu(spiellogik.ausruestung_kaufen, name, menge=anzahl)
        for name in plan.get("angelegt", []):
            self.tu(spiellogik.ausruestung_anlegen, name)
        offen = {k: v for k, v in self.daten.items() if k in (
            "verbleibende_attributsteigerungen", "verbleibende_fertigkeitssteigerungen",
            "verbleibende_handicap_punkte", "verbleibende_talente") and v}
        if offen:
            raise self.fehler(f"offene Punkte: {offen}")
        if self.daten["gesamt_handicap_punkte"] != 4:
            raise self.fehler("Handicaps ergeben nicht 4 Punkte")
        self.tu(spiellogik.erschaffung_abschliessen)

    def aufstiege(self) -> None:
        attribut_raenge = set()
        for art, name, *rest in self.plan.get("aufstiege", []):
            self.tu(spiellogik.aufstieg_hinzufuegen)
            if art == "attribut":
                self.tu(spiellogik.attribut_steigern, name)
                # SWADE: höchstens ein Attribut je Rang (die App prüft das nicht)
                rang = charakter_rang(self.daten)
                if rang in attribut_raenge:
                    raise self.fehler(f"zweites Attribut im Rang {rang}")
                attribut_raenge.add(rang)
            elif art == "fertigkeit":
                for fertigkeit in (name, *rest):
                    self.fertigkeit_steigern(fertigkeit)
            else:
                self.tu(spiellogik.talent_waehlen, name)
                self.maechte(rest[0] if rest else {})
            if self.daten["verbleibende_aufstiege"]:
                raise self.fehler(f"Aufstieg nicht ausgegeben: {art} {name}")

    def pruefe(self) -> dict:
        """Regeln, die die App nur anzeigt. Gibt die abgeleiteten Werte zurück."""
        katalog = self.setting["ausruestung"]
        werte = spiellogik.berechne_abgeleitete_werte(SpiellogikRequest(charakter_daten=self.daten))
        if werte["verbleibende_maechte"]:
            raise self.fehler(f"{werte['verbleibende_maechte']} Mächte-Slots frei")
        if werte["ruestung_malus"]:
            raise self.fehler("Rüstung oder Schild zu schwer")
        if werte["gesamtgewicht"] > werte["traglast"]:
            raise self.fehler("überladen")

        staerke = self.daten["attribute"][STAE]["wert"]
        for name in self.daten["ausruestung_selected"]:
            if _seiten(katalog[name].get("mindeststaerke")) > staerke:
                raise self.fehler(f"{name} verlangt mehr Stärke")

        # Panzerung 1–2 ist leicht, 3 mittelschwer, 4 schwer; ausgenommen die
        # Panzerung 1 aus Stoff, die für "jede Rüstung" trotzdem zählt
        getragen = max(
            (max(katalog[n].get(z) or 0 for z in ("torso", "arme", "beine", "kopf"))
             for n, e in self.daten["ausruestung_selected"].items()
             if e["angelegt"] and katalog[n]["kategorie"] == "Rüstung"), default=0)
        schild = any(e["angelegt"] and katalog[n]["kategorie"] == "Schild"
                     for n, e in self.daten["ausruestung_selected"].items())
        handicaps = self.daten["selected_handicaps"]
        if "Behindernde_Rüstung_schwer" in handicaps and (getragen or schild):
            raise self.fehler("zaubert nicht in Rüstung")
        if {"Behindernde_Rüstung_leicht", "Rüstungsbeschränkung_leicht"} & set(handicaps) and getragen >= 3:
            raise self.fehler("nur leichte Rüstung erlaubt")
        if "Rüstungsbeschränkung_mittelschwer" in handicaps and getragen >= 4:
            raise self.fehler("keine schwere Rüstung erlaubt")

        for talent, wahl in self.plan.get("wahlen", {}).items():
            if self.daten["talent_wahlen"].get(talent) != wahl:
                raise self.fehler(f"{talent}: Wahl nicht vollständig übernommen")
        for macht, gewuenscht in self._alle_maechte().items():
            if set(gewaehlte_auspraegungen(self.daten, macht)) != set(gewuenscht):
                raise self.fehler(f"{macht}: Ausprägungen nicht übernommen")
        return werte

    def _alle_maechte(self) -> dict[str, list[str]]:
        alle = dict(self.plan.get("maechte", {}))
        for aufstieg in self.plan.get("aufstiege", []):
            if len(aufstieg) > 2 and isinstance(aufstieg[2], dict):
                alle.update(aufstieg[2])
        return alle


def baue_archetyp(kennung: str) -> tuple[dict, dict]:
    """(charakter_daten, abgeleitete Werte) zum Bauplan."""
    bau = _Bau(kennung, BAUPLAENE[kennung])
    bau.erschaffung()
    bau.aufstiege()
    for talent, wahl in bau.plan.get("wahlen", {}).items():
        bau.tu(spiellogik.talent_wahl, talent, wahlen=wahl)
    werte = bau.pruefe()
    # Zufalls-IDs und Uhrzeit durch feste Werte ersetzen
    for nr, eintrag in enumerate((bau.daten.get("steigerungs_journal") or {}).get("entries", []), 1):
        eintrag["timestamp"] = ZEITSTEMPEL
        if "id" in eintrag:
            eintrag["id"] = f"{nr:012x}"
    # Einmal durch JSON, damit der Vergleich mit der Datei exakt ist
    return json.loads(json.dumps(bau.daten, ensure_ascii=False)), werte


def pfad_fuer(kennung: str) -> Path:
    return ARCHETYPEN_DIR / f"Archetyp_Savage_Aventurien_{kennung}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true", help="Dateien schreiben")
    args = parser.parse_args()

    fehler = 0
    for kennung in BAUPLAENE:
        try:
            daten, w = baue_archetyp(kennung)
        except BauplanFehler as e:
            print(f"FEHLER {e}")
            fehler += 1
            continue
        print(f"{kennung:12} {w['rang']:15} {w['aufstiege_gesamt']:2} Aufstiege  Parade {w['parade']}  "
              f"Robustheit {w['robustheit']} ({w['panzerung']})  BW {w['bewegungsweite']}  MP {w['machtpunkte']}  "
              f"Geld {w['vermoegen']:g}  Last {w['gesamtgewicht']:g}/{w['traglast']:g} kg")
        if args.apply:
            pfad_fuer(kennung).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if fehler:
        sys.exit(1)
    if not args.apply:
        print("Probelauf – mit --apply schreiben")


if __name__ == "__main__":
    main()
