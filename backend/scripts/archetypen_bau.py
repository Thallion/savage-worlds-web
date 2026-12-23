"""Baut Archetypen aus Bauplänen, gemeinsam genutzt von generiere_archetypen_*.py.

Jeder Bauplan läuft Schritt für Schritt durch die Endpunkte der Spiellogik,
genau wie ein Klick im Editor. Rang, Voraussetzungen, Punkte und Geld werden
dabei geprüft; "Trotzdem auswählen" gibt es nur für das eine Talent, das die
Settingregel Heldenhaftigkeit (50 Fathoms) oder Herausragendes Individuum
(Rippers) ohne passenden Rang erlaubt.

Aufbau eines Bauplans:
  profil                  (Name, Konzept, Alter, Geschlecht, Sprachen)
  volk, volk_wahl         Abstammung und ggf. ihre Wahl
  handicaps               müssen genau 4 Punkte ergeben
  attribute/fertigkeiten  Zielwerte bei der Erschaffung (Volksboni inklusive)
  einloesen               Handicap-Punkte für "attribut", "fertigkeit", "startgeld"
                          (Talente bezahlen ihre 2 Punkte beim Wählen selbst)
  talente                 Talente der Erschaffung, ohne die automatischen
  heldenhaft              welches davon Fortgeschritten verlangen darf
  maechte                 {Macht: [Ausprägungen]}
  aufstiege               ("attribut", X) | ("fertigkeit", X[, Y]) | ("talent", X[, {Macht: [...]}])
  wahlen                  {Talent: [[Auswahl je Kopie]]}, am Ende gesetzt (Element, Schutzgott und Rune sofort)
  ausruestung             {Gegenstand: Anzahl}; "angelegt": was davon getragen wird
  preise                  {Gegenstand: abweichender Stückpreis}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from app.api import spiellogik
from app.schemas.spiellogik import SpiellogikRequest
from app.services.archetypen import ARCHETYPEN_DIR
from app.services.aufstiege import charakter_rang
from app.services.charakter_init import initialisiere_charakter_daten, load_setting
from app.services.macht_auspraegungen import gewaehlte_auspraegungen
from app.services.talent_voraussetzungen import pruefe_voraussetzungen

# Fester Zeitstempel, damit derselbe Bauplan immer dieselbe Datei ergibt
ZEITSTEMPEL = "2026-12-23 12:00:00"
STAE = "Stärke"


class BauplanFehler(Exception):
    pass


def _seiten(wert) -> int:
    treffer = re.search(r"\d+", str(wert or ""))
    return int(treffer.group()) if treffer else 0


class _Bau:
    """Ein entstehender Charakter; jede Aktion bricht bei Ablehnung ab."""

    def __init__(self, setting_name: str, kennung: str, plan: dict):
        self.kennung, self.plan = kennung, plan
        self.setting = load_setting(setting_name)
        self.daten = initialisiere_charakter_daten(plan["profil"][0], setting_name)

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

    def talent(self, name: str) -> None:
        heldenhaft = name == self.plan.get("heldenhaft") and not self.daten["char_gen_completed"]
        if heldenhaft:
            s = self.setting
            fehlt = pruefe_voraussetzungen(s["talente"][name], self.daten, s["talente"], s["handicaps"], s["voelker"])
            if fehlt or s["talente"][name]["rang"] != "F":
                raise self.fehler(f"{name} ist nicht heldenhaft wählbar: {fehlt}")
        self.tu(spiellogik.talent_waehlen, name, ignoriere_pruefungen=heldenhaft)
        # Element, Schutzgott und Rune entscheiden, welche Mächte gelernt werden dürfen
        if (self.setting["talente"][name].get("wahl") or {}).get("bezeichnung") in ("Element", "Schutzgott", "Rune"):
            kopien = self.daten["selected_talente"].count(name)
            self.tu(spiellogik.talent_wahl, name, wahlen=self.plan["wahlen"][name][:kopien])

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
            self.talent(talent)
        self.maechte(plan.get("maechte", {}))
        for name, anzahl in plan["ausruestung"].items():
            self.tu(spiellogik.ausruestung_kaufen, name, menge=anzahl, preis=plan.get("preise", {}).get(name))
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
                self.talent(name)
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


def baue_archetyp(setting_name: str, kennung: str, plan: dict) -> tuple[dict, dict]:
    """(charakter_daten, abgeleitete Werte) zum Bauplan."""
    bau = _Bau(setting_name, kennung, plan)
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


def pfad_fuer(setting_name: str, kennung: str) -> Path:
    return ARCHETYPEN_DIR / f"Archetyp_{setting_name.replace(' ', '_')}_{kennung}.json"


def main(setting_name: str, bauplaene: dict[str, dict]) -> None:
    parser = argparse.ArgumentParser(description=f"Erzeugt die Archetypen für {setting_name}")
    parser.add_argument("--apply", action="store_true", help="Dateien schreiben")
    args = parser.parse_args()

    fehler = 0
    for kennung, plan in bauplaene.items():
        try:
            daten, w = baue_archetyp(setting_name, kennung, plan)
        except BauplanFehler as e:
            print(f"FEHLER {e}")
            fehler += 1
            continue
        print(f"{kennung:24} {w['rang']:15} {w['aufstiege_gesamt']:2} Aufstiege  Parade {w['parade']}  "
              f"Robustheit {w['robustheit']} ({w['panzerung']})  BW {w['bewegungsweite']}  MP {w['machtpunkte']}  "
              f"Geld {w['vermoegen']:g}  Last {w['gesamtgewicht']:g}/{w['traglast']:g} kg")
        if args.apply:
            pfad_fuer(setting_name, kennung).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if fehler:
        sys.exit(1)
    if not args.apply:
        print("Probelauf – mit --apply schreiben")
