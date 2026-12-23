"""Magische Handlung in Savage Aventurien: Auswahl je Tradition, Rang,
kostenlose erste Wahl und Migration der alten Talente."""

import re

import pytest
from fastapi.testclient import TestClient

from app.services.charakter_init import ergaenze_fehlende_eigenschaften, initialisiere_charakter_daten, load_setting
from app.services.charakterbogen import generiere_charakterbogen
from app.services.talent_wahlen import (
    DUBLETTEN,
    GESTRICHEN,
    IN_AUSWAHL,
    migriere_traditionen,
    migriere_zusammenlegungen,
    talent_anzeigenamen,
)
from main import app

client = TestClient(app)
SETTING = "Savage Aventurien"
MH = "Magische Handlung"


def aktion(pfad, daten, name=None, **extra):
    r = client.post(f"/api/spiellogik/{pfad}", json={"charakter_daten": daten, "element_name": name, **extra})
    assert r.status_code == 200
    return r.json()


def figur(*talente, volk=None):
    d = initialisiere_charakter_daten("X", SETTING)
    if volk:
        d = aktion("volk/waehlen", d, volk)["charakter_daten"]
    d["verbleibende_talente"] = 9
    for t in talente:
        d = aktion("talent/waehlen", d, t, ignoriere_pruefungen=True)["charakter_daten"]
    return d


def test_optionen_sind_vollstaendig():
    s = load_setting(SETTING)
    wahl = s["talente"][MH]["wahl"]
    maechte = set(s["maechte"]) | {"Eigenschaft erhöhen", "Eigenschaft senken", "Tier beschwören", "wie gewählt"}
    assert len(wahl["optionen"]) == 50
    for name, o in wahl["optionen"].items():
        assert o["gruppe"] in wahl["gruppen"] and o["rang"] in "AFVH", name
        assert o["macht"] in maechte and o["machtpunkte"] and o["beschreibung"], name
    for g in wahl["gruppen"].values():
        assert all(f.startswith("Volk: ") and f[6:] in s["voelker"] or f in s["talente"] for f in g["fuer"])
    assert not {n for alte in IN_AUSWAHL.values() for n in alte} & set(s["talente"])


def test_nur_eigene_tradition_und_rang():
    d = figur("AH (Hexe)", MH)
    r = aktion("talent/wahl", d, MH, wahlen=[["Beute!", "Ängste mehren"]])
    assert r["success"]
    d = r["charakter_daten"]
    assert f"{MH} (Beute!, Ängste mehren)" in talent_anzeigenamen(d)
    for wahl, text in (
        (["Juckpulver"], "anderen Tradition"),
        (["Todesfluch"], "Rang"),
        (["Gibt es nicht"], "Unbekannte"),
        (["Beute!", "Ängste mehren", "Hexenschuss"], "Höchstens 2 Handlungen"),
    ):
        r = aktion("talent/wahl", d, MH, wahlen=[wahl])
        assert not r["success"] and text in r["message"]
        assert r["bestaetigung_moeglich"] is (text in ("anderen Tradition", "Rang"))


def test_zweite_kopie_ohne_doppelte():
    d = figur("AH (Hexe)", MH, MH)
    assert "Mehrfach" in aktion("talent/wahl", d, MH, wahlen=[["Beute!"], ["Beute!"]])["message"]
    assert aktion("talent/wahl", d, MH, wahlen=[["Beute!"], ["Hexenschuss"]])["success"]


@pytest.mark.parametrize("ah,volk,erlaubt", [
    ("AH (Geode)", None, True), ("AH (Magier)", "Halbelf", True), ("AH (Magier)", "Mensch", False), (None, "Elf", False),
])
def test_voraussetzung(ah, volk, erlaubt):
    d = figur(*[ah] if ah else [], volk=volk)
    assert aktion("talent/waehlen", d, MH)["success"] is erlaubt


@pytest.mark.parametrize("ah", ["AH (Schelm)", "AH (Goblinzauberin)", "AH (Runenschöpfer)"])
def test_erste_wahl_kostenlos(ah):
    d = figur(ah)
    assert d["selected_talente"].count(MH) == 1 and d["verbleibende_talente"] == 8
    assert not migriere_traditionen(d, load_setting(SETTING))
    d = aktion("talent/waehlen", d, MH)["charakter_daten"]
    assert d["selected_talente"].count(MH) == 2 and d["verbleibende_talente"] == 7
    # Bestandsfigur bekommt sie beim Laden, eine gekaufte bleibt daneben
    alt = {"selected_talente": [ah, MH], "talent_zahlungen": {MH: ["slot"]}}
    assert migriere_traditionen(alt, load_setting(SETTING))
    assert alt["selected_talente"].count(MH) == 2 and alt["talent_zahlungen"] == {MH: ["slot"]}
    assert not migriere_traditionen(alt, load_setting(SETTING))


def test_migration_behaelt_bezahlung():
    s = load_setting(SETTING)
    d = {
        "selected_talente": ["AH (Fey)", "Elfenlieder", "Zusätzlicher Hex"],
        "talent_zahlungen": {"Elfenlieder": ["slot"], "Zusätzlicher Hex": ["aufstieg"]},
        "steigerungs_journal": {"entries": [{"type": "talent_hinzugefuegt", "details": {"name": "Zusätzlicher Hex"}}]},
    }
    assert migriere_zusammenlegungen(d, s)
    assert d["selected_talente"] == ["AH (Fey)", MH, MH]
    assert d["talent_wahlen"] == {MH: [["Melodie der Kunstfertigkeit"], []]}
    assert sorted(d["talent_zahlungen"][MH]) == ["aufstieg", "slot"]
    assert d["steigerungs_journal"]["entries"][0]["details"]["name"] == MH
    assert not migriere_zusammenlegungen(d, s)


def test_regeltext_auf_dem_bogen():
    d = figur("AH (Hexe)", MH)
    d = aktion("talent/wahl", d, MH, wahlen=[["Beute!"]])["charakter_daten"]
    werte = client.post("/api/spiellogik/berechne", json={"charakter_daten": d}).json()
    html = generiere_charakterbogen(d, load_setting(SETTING), werte)
    assert "Beute! (2 MP, Tierfreund): Bei misslungener" in html and "Bis Sonnenaufgang" in html


# --- Weitere Zusammenlegungen ---


def test_listen_ziele_und_entfallene():
    t = load_setting(SETTING)["talente"]
    assert not ({*DUBLETTEN, *GESTRICHEN}) & set(t)
    assert set(DUBLETTEN.values()) <= set(t)
    for neu, alte in IN_AUSWAHL.items():
        optionen = t[neu]["wahl"]["optionen"]
        assert all(o in optionen for wahl in alte.values() for o in wahl), neu
    # Keine Voraussetzung und kein Auto-Talent verweist auf Entferntes
    for name, talent in t.items():
        assert set(talent.get("auto_talente") or []) <= set(t), name
        assert not set(DUBLETTEN) & set(map(str, talent["voraussetzungen"])), name


def test_mystische_kraefte_pakete():
    d = figur("Mystische Kräfte")
    r = aktion("talent/wahl", d, "Mystische Kräfte", wahlen=[["Barbar"]])
    assert not r["success"] and "STÄ W8" in r["message"] and r["bestaetigung_moeglich"]
    r = aktion("talent/wahl", d, "Mystische Kräfte", wahlen=[["Barbar"]], ignoriere_pruefungen=True)
    # Trotzdem übernommen; die Zahl der Pakete bleibt hart
    assert r["success"]
    assert not aktion("talent/wahl", d, "Mystische Kräfte", wahlen=[["Barbar", "Schurke"]], ignoriere_pruefungen=True)["success"]
    d["attribute"]["Stärke"]["wert"] = 8
    assert aktion("talent/wahl", d, "Mystische Kräfte", wahlen=[["Barbar"]])["success"]
    assert "nicht mehrfach" in aktion("talent/waehlen", d, "Mystische Kräfte", ignoriere_pruefungen=True)["message"]


def test_pakete_und_entdeckungen_migrieren():
    d = {
        "selected_talente": ["Kampfsegen", "Entdeckung", "Große Entdeckung"],
        "talent_zahlungen": {"Kampfsegen": ["aufstieg"]},
    }
    assert migriere_zusammenlegungen(d, load_setting(SETTING))
    assert d["selected_talente"] == ["Mystische Kräfte", "Entdeckung", "Entdeckung"]
    assert d["talent_wahlen"] == {"Mystische Kräfte": [["Kampfsegen"]]}
    assert d["talent_zahlungen"] == {"Mystische Kräfte": ["aufstieg"]}


def test_dubletten_umbenannt_oder_erstattet():
    s = load_setting(SETTING)
    d = {
        "char_gen_completed": True,
        "selected_talente": ["Schnelles Schießen", "Verbessertes Schießen", "Göttliche Meisterschaft",
                             "Arkane Meisterschaft (Magier)", "Kraftvoller Schlag", "Wildling"],
        "talent_zahlungen": {"Schnelles Schießen": ["slot"], "Kraftvoller Schlag": ["handicap_punkte"]},
    }
    assert migriere_zusammenlegungen(d, s)
    assert d["selected_talente"] == ["Schnellfeuer", "Verbessertes Schnellfeuer", "Epische Meisterschaft", "Wildling"]
    assert d["talent_zahlungen"] == {"Schnellfeuer": ["slot"]}
    assert d["verbleibende_handicap_punkte"] == 2 and d["verbleibende_aufstiege"] == 1
    assert not migriere_zusammenlegungen(d, s)
    # andere Settings bleiben unberührt
    d = {"selected_talente": ["Berserker"]}
    assert not migriere_zusammenlegungen(d, load_setting("SWAE"))


@pytest.mark.parametrize("effekte", [{}, {"Barbar": [{"talente": ["Berserker", "Behände", "Kampfrausch"]}]}])
def test_barbar_verliert_berserker_ohne_erstattung(effekte):
    d = {"selected_talente": ["Barbar", "Berserker", "Behände", "Kampfrausch"], "talent_effekte": effekte}
    assert migriere_zusammenlegungen(d, load_setting(SETTING))
    assert d["selected_talente"] == ["Barbar", "Behände", "Kampfrausch"]
    assert "verbleibende_talente" not in d
    assert figur("Barbar")["selected_talente"] == ["Barbar", "Behände", "Kampfrausch"]


LEICHT, SCHWER = "Behindernde_Rüstung_leicht", "Behindernde_Rüstung_schwer"


def test_schwertmagier_hat_nur_die_leichte_stufe():
    for reihenfolge in (("AH (Magier)", "Schwertmagier"), ("Schwertmagier", "AH (Magier)")):
        d = figur(*reihenfolge)
        assert LEICHT in d["selected_handicaps"] and SCHWER not in d["selected_handicaps"]
    # Abwählen stellt die schwere Stufe wieder her ...
    ohne = aktion("talent/entfernen", d, "Schwertmagier")["charakter_daten"]
    assert SCHWER in ohne["selected_handicaps"] and LEICHT not in ohne["selected_handicaps"]
    # ... aber nur, solange AH (Magier) sie mitbringt
    d = figur("AH (Magier)", "Schwertmagier")
    for t in ("AH (Magier)", "Schwertmagier"):
        d = aktion("talent/entfernen", d, t, ignoriere_pruefungen=True)["charakter_daten"]
    assert not {LEICHT, SCHWER} & set(d["selected_handicaps"])


def test_schwertmagier_altbestand_verliert_schwere_stufe():
    d = figur("AH (Magier)", "Schwertmagier")
    d["selected_handicaps"].append(SCHWER)
    neu, geaendert = ergaenze_fehlende_eigenschaften(d)
    assert geaendert and SCHWER not in neu["selected_handicaps"]


def test_selbst_gewaehltes_handicap_bleibt():
    d = figur()
    d["selected_handicaps"].append(SCHWER)
    d = aktion("talent/waehlen", d, "Schwertmagier", ignoriere_pruefungen=True)["charakter_daten"]
    assert SCHWER in d["selected_handicaps"]


def test_geode_kauft_magische_handlung_nur_einmal():
    d = figur("AH (Geode)", MH)
    r = aktion("talent/waehlen", d, MH, ignoriere_pruefungen=True)
    assert not r["success"] and "keine weitere Auswahl" in r["message"]
    # eine zweite Tradition öffnet neue Handlungen
    d = figur("AH (Geode)", "AH (Druide)", MH)
    assert aktion("talent/waehlen", d, MH, ignoriere_pruefungen=True)["success"]


def test_klerikerpaket_heisst_geweihtenpaket():
    d = figur()
    d["ausruestung_selected"] = {"Klerikerpaket": {"anzahl": 2}}
    neu, geaendert = ergaenze_fehlende_eigenschaften(d)
    assert geaendert and neu["ausruestung_selected"] == {"Geweihtenpaket": {"anzahl": 2}}


def test_keine_fremden_waehrungen():
    setting = load_setting(SETTING)
    for art in ("talente", "ausruestung"):
        for name, e in setting[art].items():
            assert not re.search(r"\d ?(GM|G)\b|\$", e.get("beschreibung") or ""), name
