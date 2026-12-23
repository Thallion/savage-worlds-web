"""Bevorzugte Mächte in Savage Aventurien: Talentwahl, Voraussetzung, Migration
der alten Fassungen sowie vollständige Waffenwerte."""

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.services.charakter_init import (
    ergaenze_fehlende_eigenschaften,
    initialisiere_charakter_daten,
    load_setting,
)
from app.services.statblock import generiere_statblock
from app.services.talent_wahlen import ALTE_FASSUNGEN, talent_anzeigenamen
from main import app

client = TestClient(app)
SETTING = "Savage Aventurien"
BM = "Bevorzugte Mächte"


def aktion(pfad, daten, name=None, **extra):
    r = client.post(
        f"/api/spiellogik/{pfad}", json={"charakter_daten": daten, "element_name": name, **extra}
    )
    assert r.status_code == 200
    return r.json()


@pytest.fixture
def magier():
    d = initialisiere_charakter_daten("Magier", SETTING)
    d["verbleibende_talente"] = 5
    d = aktion("talent/waehlen", d, "AH (Magier)", ignoriere_pruefungen=True)["charakter_daten"]
    for macht in ("Geschoss", "Schutz", "Heilung", "Abwehren"):
        d = aktion("macht/waehlen", d, macht, ignoriere_pruefungen=True)["charakter_daten"]
    return d


def mit_bm(daten, kopien=1):
    for _ in range(kopien):
        daten = aktion("talent/waehlen", daten, BM, ignoriere_pruefungen=True)["charakter_daten"]
    return daten


def test_magier_bekommt_keine_schule(magier):
    assert magier["selected_talente"] == ["AH (Magier)", "Zauberbücher"]


def test_alte_fassungen_sind_weg():
    talente = load_setting(SETTING)["talente"]
    assert not {"Schule", *ALTE_FASSUNGEN} & set(talente)
    assert talente[BM]["wahl"] == {"typ": "maechte", "anzahl": 3}


def test_wahl_setzen_und_anzeigen(magier):
    d = mit_bm(magier)
    d = aktion("talent/wahl", d, BM, wahlen=[["Geschoss", "Schutz"]])["charakter_daten"]
    assert talent_anzeigenamen(d)[-1] == "Bevorzugte Mächte (Geschoss, Schutz)"
    for pfad in ("charakterbogen", "statblock"):
        r = client.post(f"/api/spiellogik/{pfad}", json={"charakter_daten": d})
        assert "Bevorzugte Mächte (Geschoss, Schutz)" in r.text
    assert client.post("/api/spiellogik/charakterbogen/pdf", json={"charakter_daten": d}).status_code == 200


@pytest.mark.parametrize(
    "wahlen",
    [
        [["Geschoss", "Schutz", "Heilung", "Abwehren"]],  # mehr als drei
        [["Fliegen"]],  # nicht beherrscht
        [["Geschoss", "Geschoss"]],
        [["Geschoss"], ["Schutz"]],  # mehr Wahlen als Kopien
    ],
)
def test_ungueltige_wahl(magier, wahlen):
    assert not aktion("talent/wahl", mit_bm(magier), BM, wahlen=wahlen)["success"]


def test_talent_ohne_wahl_abgelehnt(magier):
    assert not aktion("talent/wahl", magier, "Zauberbücher", wahlen=[["Geschoss"]])["success"]


def test_zwei_kopien(magier):
    d = mit_bm(magier, 2)
    assert not aktion("talent/wahl", d, BM, wahlen=[["Geschoss"], ["Geschoss"]])["success"]
    d = aktion("talent/wahl", d, BM, wahlen=[["Geschoss"], ["Schutz"]])["charakter_daten"]
    # Verlernte Macht verschwindet aus der Wahl
    d = aktion("macht/entfernen", d, "Schutz")["charakter_daten"]
    assert d["talent_wahlen"] == {BM: [["Geschoss"], []]}
    d = aktion("talent/entfernen", d, BM)["charakter_daten"]
    assert d["talent_wahlen"] == {BM: [["Geschoss"]]}
    d = aktion("talent/entfernen", d, BM)["charakter_daten"]
    assert "talent_wahlen" not in d


@pytest.mark.parametrize(
    "ah,fertigkeit",
    [
        ("AH (Magier)", "Zaubern (VER)"),
        ("AH (Hexe)", "Zaubern (WIL)"),
        ("AH (Wunder: Praios)", "Glaube"),
        ("AH (Barde)", "Darbietung"),
        ("AH (Alchemist)", "Alchemie"),
    ],
)
def test_arkane_fertigkeit_der_eigenen_tradition(ah, fertigkeit):
    d = initialisiere_charakter_daten("Test", SETTING)
    d["selected_talente"] = [ah]
    d["verbleibende_talente"] = 1
    d["aufstiege_gesamt"] = 4  # Fortgeschritten
    d["char_gen_completed"] = True
    r = aktion("talent/waehlen", d, BM)
    assert "Arkane Fertigkeit W8" in r["message"]
    d["fertigkeiten"][fertigkeit]["wuerfel"] = {"value": 8, "modifier": 0}
    assert aktion("talent/waehlen", d, BM)["success"]


def test_migration_alter_fassungen(magier):
    d = magier
    d["selected_talente"] += ["Schule", "Bevorzugte Macht", "Bevorzugte Mächte (Magier)"]
    d["talent_effekte"]["AH (Magier)"][0]["talente"].append("Schule")
    d["talent_zahlungen"].update({"Bevorzugte Macht": ["aufstieg"], "Bevorzugte Mächte (Magier)": "slot"})
    d["steigerungs_journal"] = {
        "entries": [{"type": "talent_hinzugefuegt", "details": {"name": "Bevorzugte Macht"}}]
    }
    slots = d["verbleibende_talente"]
    neu, geaendert = ergaenze_fehlende_eigenschaften(d)
    assert geaendert
    assert "Schule" not in json.dumps(neu, ensure_ascii=False)
    assert neu["verbleibende_talente"] == slots  # Schule war gratis
    assert neu["selected_talente"].count(BM) == 2
    assert sorted(neu["talent_zahlungen"][BM]) == ["aufstieg", "slot"]
    # Arkaner Schutz und Aufheben beherrscht dieser Magier nicht
    assert neu["talent_wahlen"] == {BM: [[], ["Abwehren"]]}
    assert neu["steigerungs_journal"]["entries"][0]["details"]["name"] == BM
    assert not ergaenze_fehlende_eigenschaften(neu)[1]


def test_migration_bezahlte_schule_wird_erstattet(magier):
    magier["selected_talente"].append("Schule")
    magier["talent_zahlungen"]["Schule"] = ["aufstieg"]
    neu, _ = ergaenze_fehlende_eigenschaften(magier)
    assert neu["verbleibende_aufstiege"] == magier.get("verbleibende_aufstiege", 0) + 1


def test_migration_laesst_pathfinder_in_ruhe():
    d = initialisiere_charakter_daten("Ezren", "Savage Pathfinder")
    d["selected_talente"] = ["Schule", "Bevorzugte Mächte (Magier)"]
    assert ergaenze_fehlende_eigenschaften(d)[0]["selected_talente"] == d["selected_talente"]


def test_statblock_ohne_wahl(magier):
    d = mit_bm(magier)
    werte = client.post("/api/spiellogik/berechne", json={"charakter_daten": d}).json()
    assert "Bevorzugte Mächte" in str(generiere_statblock(d, load_setting(SETTING), werte))


def test_waffen_haben_sw_werte():
    for name, item in load_setting(SETTING)["ausruestung"].items():
        if item["kategorie"] != "Waffe":
            continue
        assert item.get("typ") in ("Nahkampf", "Fernkampf"), name
        assert item.get("mindeststaerke"), name
        schaden = item["eigenschaften"]["Schaden"]
        assert schaden, name
        # Nennt der Text am Anfang einen Schaden, muss er zum Wert passen
        m = re.match(r"Stä\+W\d+(\+\d)?", item["beschreibung"])
        assert not m or m[0] == schaden, name
        assert not re.search(r"\d[WD]6\+\d", item["beschreibung"]), f"{name}: DSA-Trefferpunkte"


# --- Ringzauber der Geoden: Ausprägungen statt Talente ---


def test_ringzauber_verweisen_auf_vorhandene_auspraegungen():
    from app.services.talent_wahlen import RINGZAUBER

    setting = load_setting("Savage Aventurien")
    assert not [t for t in setting["talente"].values() if t["kategorie"] == "Lebensring"]
    for macht, auspraegung in filter(None, RINGZAUBER.values()):
        assert f"{auspraegung} (Lebensring)" in {a["name"] for a in setting["maechte"][macht]["auspraegungen"]}


def test_gewaehlte_ringzauber_bekommen_den_artefaktnamen():
    from app.services.macht_auspraegungen import migriere_verschobene_auspraegungen

    setting = load_setting("Savage Aventurien")
    d = {
        "selected_maechte": ["Geschoss", "Heilung"],
        "macht_auspraegungen": {"Geschoss": ["Eispfeil", "Eiskristalle"], "Heilung": ["Heilkräfte der Natur"]},
    }
    assert migriere_verschobene_auspraegungen(d, setting)
    assert d["macht_auspraegungen"] == {
        "Geschoss": ["Eispfeil", "Eiskristalle (Lebensring)"],
        "Heilung": ["Heilkräfte der Natur (Lebensring)"],
    }
    assert "eigene_auspraegungen" not in d
    assert not migriere_verschobene_auspraegungen(d, setting)


def test_migration_erstattet_ringzauber():
    from app.services.talent_wahlen import migriere_ringzauber

    setting = load_setting("Savage Aventurien")
    d = {
        "char_gen_completed": True,
        "verbleibende_aufstiege": 1,
        "selected_talente": ["AH (Geode)", "Bindung des Rings", "Heilkräfte der Natur", "Wasserbann", "Eiskristalle"],
        "selected_maechte": ["Heilung"],
        "talent_effekte": {"AH (Geode)": [{"talente": ["Bindung des Rings"]}]},
        "talent_zahlungen": {"Heilkräfte der Natur": ["aufstieg"], "Wasserbann": "handicap_punkte"},
        "steigerungs_journal": {"entries": [
            {"type": "talent_hinzugefuegt", "details": {"name": "Heilkräfte der Natur"}},
            {"type": "talent_hinzugefuegt", "details": {"name": "Mutig"}},
        ]},
    }
    assert migriere_ringzauber(d, setting)
    assert d["selected_talente"] == ["AH (Geode)"]
    assert d["verbleibende_aufstiege"] == 3  # Heilkräfte, Eiskristalle (Quelle unbekannt)
    assert d["verbleibende_handicap_punkte"] == 2
    assert d["macht_auspraegungen"] == {"Heilung": ["Heilkräfte der Natur (Lebensring)"]}
    assert [e["details"]["name"] for e in d["steigerungs_journal"]["entries"]] == ["Mutig"]
    assert not migriere_ringzauber(d, setting)


# --- Angleichung der Traditionen ---


def test_alle_traditionen_starten_mit_15_machtpunkten():
    talente = load_setting("Savage Aventurien")["talente"]
    assert {t["machtpunkte"] for n, t in talente.items() if n.startswith("AH (")} == {15}


def test_gebundene_machtpunkte_sind_ein_eigener_vorrat():
    d = initialisiere_charakter_daten("M", "Savage Aventurien")
    d["selected_talente"] = ["AH (Magier)", "Schattentänzer III"]
    r = client.post("/api/spiellogik/berechne", json={"charakter_daten": d}).json()
    assert r["machtpunkte"] == 15
    assert r["gebundene_machtpunkte"] == {"Schattentänzer III": 10}
    d["selected_maechte"] = ["Licht/Dunkelheit"]
    assert "15 + 10 gebunden Machtpunkte" in generiere_statblock(d, load_setting("Savage Aventurien"), r)


@pytest.mark.parametrize("ah_bezahlt", [False, True])
def test_klasse_alchemist_wird_zum_ah(ah_bezahlt):
    from app.services.talent_voraussetzungen import macht_kapazitaet
    from app.services.talent_wahlen import migriere_traditionen

    setting = load_setting("Savage Aventurien")
    d = {
        "selected_talente": ["Alchemist", "AH (Alchemist)", "Entdeckung", "Meisteralchemist"],
        "selected_handicaps": ["Behindernde_Rüstung_leicht"],
        "talent_zahlungen": {"Alchemist": ["handicap_punkte"], "Entdeckung": ["slot"], "Meisteralchemist": ["slot"]},
        "talent_effekte": {"Alchemist": [{"talente": ["AH (Alchemist)"], "handicaps": ["Behindernde_Rüstung_leicht"]}]},
        "talent_wahlen": {"Entdeckung": [["Giftkunst"]]},
    }
    if ah_bezahlt:
        d["talent_zahlungen"]["AH (Alchemist)"] = ["slot"]
        d["talent_effekte"] = {"AH (Alchemist)": [{"handicaps": ["Materialkomponenten"]}]}
        d["selected_handicaps"] = ["Materialkomponenten"]
    assert migriere_traditionen(d, setting)
    assert d["selected_talente"] == ["AH (Alchemist)"] and "talent_wahlen" not in d
    assert d["selected_handicaps"] == ["Materialkomponenten"]
    assert d["verbleibende_talente"] == 2
    assert d.get("verbleibende_handicap_punkte", 0) == (2 if ah_bezahlt else 0)
    assert d["talent_zahlungen"] == {"AH (Alchemist)": ["slot" if ah_bezahlt else "handicap_punkte"]}
    assert macht_kapazitaet(d, setting["talente"]) == (3, 15)
    assert not migriere_traditionen(d, setting)


def test_offenbarung_nur_einmal_und_grosse_gestrichen():
    from app.services.talent_wahlen import migriere_traditionen

    d = initialisiere_charakter_daten("G", "Savage Aventurien")
    d["verbleibende_talente"] = 2
    d["selected_talente"] = ["AH (Wunder: Aves)", "Offenbarung"]
    r = aktion("talent/waehlen", d, "Offenbarung", ignoriere_pruefungen=True)
    assert "nicht mehrfach" in r["message"]
    d = {"char_gen_completed": True, "selected_talente": ["AH (Wunder: Aves)", "Große Offenbarung"]}
    assert migriere_traditionen(d, load_setting("Savage Aventurien"))
    assert d["selected_talente"] == ["AH (Wunder: Aves)", "Flink"] and d["verbleibende_aufstiege"] == 1


def test_angrosch_nur_fuer_zwerge_mit_eigenen_sonderfertigkeiten():
    d = initialisiere_charakter_daten("Z", "Savage Aventurien")
    d["verbleibende_talente"] = 1
    assert "Volk: Zwerg" in aktion("talent/waehlen", d, "AH (Wunder: Angrosch)")["message"]
    d = aktion("talent/waehlen", d, "AH (Wunder: Angrosch)", ignoriere_pruefungen=True)["charakter_daten"]
    assert {"Feuerschutz (Ingerimm)", "Meister des Handwerks (Ingerimm)"} <= set(d["selected_talente"])


def test_hexe_erhaelt_vertrauten_kostenlos():
    d = initialisiere_charakter_daten("H", "Savage Aventurien")
    d["verbleibende_talente"] = 1
    d = aktion("talent/waehlen", d, "AH (Hexe)", ignoriere_pruefungen=True)["charakter_daten"]
    assert "Vertrauter" in d["selected_talente"] and d["verbleibende_talente"] == 0
    assert not aktion("talent/entfernen", d, "Vertrauter")["success"]
    d = aktion("talent/entfernen", d, "AH (Hexe)")["charakter_daten"]
    assert d["selected_talente"] == []


def test_migration_hexe_und_magier():
    from app.services.talent_wahlen import migriere_traditionen

    setting = load_setting("Savage Aventurien")
    hexe = {
        "char_gen_completed": True,
        "selected_talente": ["AH (Hexe)", "Vertrauter", "Verbesserter Vertrauter"],
        "talent_zahlungen": {"Vertrauter": ["aufstieg"]},
        "talent_effekte": {"AH (Hexe)": [{"handicaps": ["Behindernde_Rüstung_schwer"]}]},
    }
    assert migriere_traditionen(hexe, setting)
    assert sorted(hexe["selected_talente"]) == ["AH (Hexe)", "Verbesserter Vertrauter", "Vertrauter"]
    assert hexe["verbleibende_aufstiege"] == 1
    assert hexe["talent_effekte"]["AH (Hexe)"] == [{"handicaps": ["Behindernde_Rüstung_schwer"], "talente": ["Vertrauter"]}]
    assert not migriere_traditionen(hexe, setting)

    neu = {"selected_talente": ["AH (Hexe)"]}
    assert migriere_traditionen(neu, setting)
    assert neu["selected_talente"] == ["AH (Hexe)", "Vertrauter"] and "verbleibende_talente" not in neu

    magier = {
        "selected_talente": ["AH (Magier)", "Zauberbücher", "Arkane Verbindung"],
        "talent_effekte": {"AH (Magier)": [{"talente": ["Zauberbücher", "Arkane Verbindung"]}]},
    }
    assert migriere_traditionen(magier, setting)
    assert magier["selected_talente"] == ["AH (Magier)", "Zauberbücher"]
    assert "verbleibende_talente" not in magier

    pathfinder = {"selected_talente": ["AH (Magier)", "Arkane Verbindung"]}
    assert not migriere_traditionen(pathfinder, load_setting("Savage Pathfinder"))


# --- Traditionsartefakte: Kräfte sind Ausprägungen, keine Talente ---

ARTEFAKT_TALENTE = [
    "Bindung des Stabes", "Fokus des Stabes", "Flammenschwert", "Kraftfokus",
    "Kugelzauber", "Dolch des Druiden",
]


def test_artefaktkraefte_verweisen_auf_vorhandene_auspraegungen():
    setting = load_setting("Savage Aventurien")
    artefakte = {
        n: a["beschreibung"] for n, a in setting["ausruestung"].items()
        if a["kategorie"] == "Traditionsartefakt" and " -> " in a["beschreibung"]
    }
    assert len(artefakte) == 58
    for name, text in artefakte.items():
        for eintrag in text.split("beherrschen: ")[1].split(" · "):
            kraft, macht = eintrag.split(" -> ")
            namen = [a["name"] for a in setting["maechte"][macht]["auspraegungen"]]
            assert any(n == kraft or n.startswith(f"{kraft} (") for n in namen), (name, eintrag)


def test_migration_erstattet_artefakt_talente():
    from app.services.talent_wahlen import migriere_traditionen

    setting = load_setting("Savage Aventurien")
    assert not set(ARTEFAKT_TALENTE) & set(setting["talente"])
    d = {
        "char_gen_completed": True,
        "verbleibende_aufstiege": 1,
        "selected_talente": ["AH (Magier)", *ARTEFAKT_TALENTE, "Zauberspeicher"],
    }
    assert migriere_traditionen(d, setting)
    assert d["selected_talente"] == ["AH (Magier)", "Zauberspeicher"]
    assert d["verbleibende_aufstiege"] == 1 + len(ARTEFAKT_TALENTE)
    assert not migriere_traditionen(d, setting)
