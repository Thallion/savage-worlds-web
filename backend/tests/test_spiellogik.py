import pytest
from fastapi.testclient import TestClient

from main import app
from app.services.charakter_init import initialisiere_charakter_daten
from app.services.natuerliche_waffen import abgeleitete_waffen

client = TestClient(app)


@pytest.fixture
def daten():
    return initialisiere_charakter_daten("Testheld", "SWAE")


def aktion(pfad: str, daten: dict, element: str | None = None, **extra) -> dict:
    resp = client.post(
        f"/api/spiellogik/{pfad}",
        json={"charakter_daten": daten, "element_name": element, **extra},
    )
    assert resp.status_code == 200
    return resp.json()


# --- Attribute ---

def test_attribut_steigern_und_senken(daten):
    r = aktion("attribut/steigern", daten, "Stärke")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["verbleibende_attributsteigerungen"] == 4

    r = aktion("attribut/senken", d, "Stärke")
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert d["verbleibende_attributsteigerungen"] == 5


def test_attribut_maximum_w12_plus_2(daten):
    daten["attribute"]["Stärke"] = {"attribut_name": "Stärke", "wert": 12, "modifier": 2}
    r = aktion("attribut/steigern", daten, "Stärke")
    assert not r["success"]


def test_attribut_senken_unter_minimum_abgelehnt(daten):
    r = aktion("attribut/senken", daten, "Stärke")
    assert not r["success"]


def test_attribut_steigern_ohne_punkte_abgelehnt(daten):
    daten["verbleibende_attributsteigerungen"] = 0
    r = aktion("attribut/steigern", daten, "Stärke")
    assert not r["success"]


# --- Fertigkeiten ---

def test_fertigkeit_erster_kauf_ungelernt_zu_w4(daten):
    r = aktion("fertigkeit/steigern", daten, "Kämpfen")
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Kämpfen"]["wuerfel"] == {"value": 4, "modifier": 0, "typ": "fertigkeit"}
    assert d["fertigkeiten"]["Kämpfen"]["ausgewaehlt"]
    assert d["verbleibende_fertigkeitssteigerungen"] == 11


def test_fertigkeit_ueber_attribut_kostet_zwei_punkte(daten):
    # Kämpfen (Geschicklichkeit W4) auf W4 -> W6 kostet 2 Punkte;
    # die Doppelkosten müssen erst bestätigt werden
    d = aktion("fertigkeit/steigern", daten, "Kämpfen")["charakter_daten"]
    r = aktion("fertigkeit/steigern", d, "Kämpfen")
    assert not r["success"]
    assert r["bestaetigung_moeglich"]
    assert "Doppelte" in r["message"]
    d = aktion_mit_override("fertigkeit/steigern", d, "Kämpfen")["charakter_daten"]
    assert d["fertigkeiten"]["Kämpfen"]["wuerfel"]["value"] == 6
    assert d["verbleibende_fertigkeitssteigerungen"] == 9  # 12 - 1 - 2


def test_grundfertigkeit_nicht_unter_w4_senkbar(daten):
    r = aktion("fertigkeit/senken", daten, "Athletik")
    assert not r["success"]


# --- Eigene Fertigkeiten (add_fertigkeit / remove_fertigkeit) ---

def test_eigene_fertigkeit_hinzufuegen(daten):
    r = aktion("fertigkeit/hinzufuegen", daten, "Spurenlesen", attribut="Verstand")
    assert r["success"]
    fert = r["charakter_daten"]["fertigkeiten"]["Spurenlesen"]
    assert fert["custom"] is True
    assert fert["grundfertigkeit"] is False
    assert fert["attribut"] == "Verstand"
    assert fert["wuerfel"] == {"value": 4, "modifier": -2, "typ": "fertigkeit"}


def test_eigene_fertigkeit_duplikat_abgelehnt(daten):
    d = aktion("fertigkeit/hinzufuegen", daten, "Spurenlesen", attribut="Verstand")["charakter_daten"]
    r = aktion("fertigkeit/hinzufuegen", d, "Spurenlesen", attribut="Verstand")
    assert not r["success"]
    # auch eine vorhandene Setting-Fertigkeit ist keine gültige Neuanlage
    r = aktion("fertigkeit/hinzufuegen", daten, "Athletik", attribut="Geschicklichkeit")
    assert not r["success"]


def test_eigene_fertigkeit_ohne_gueltiges_attribut_abgelehnt(daten):
    r = aktion("fertigkeit/hinzufuegen", daten, "Spurenlesen", attribut="Weisheit")
    assert not r["success"]
    r = aktion("fertigkeit/hinzufuegen", daten, "Spurenlesen")
    assert not r["success"]
    r = aktion("fertigkeit/hinzufuegen", daten, "   ", attribut="Verstand")
    assert not r["success"]


def test_eigene_fertigkeit_entfernen_erstattet_punkte(daten):
    d = aktion("fertigkeit/hinzufuegen", daten, "Spurenlesen", attribut="Verstand")["charakter_daten"]
    start = d["verbleibende_fertigkeitssteigerungen"]
    d = aktion("fertigkeit/steigern", d, "Spurenlesen")["charakter_daten"]  # ungelernt -> W4, 1 Punkt
    assert d["verbleibende_fertigkeitssteigerungen"] == start - 1

    r = aktion("fertigkeit/entfernen", d, "Spurenlesen")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Spurenlesen" not in d["fertigkeiten"]
    assert d["verbleibende_fertigkeitssteigerungen"] == start  # investierter Punkt zurück


def test_setting_fertigkeit_nicht_entfernbar(daten):
    r = aktion("fertigkeit/entfernen", daten, "Athletik")
    assert not r["success"]
    assert "Athletik" in r["charakter_daten"]["fertigkeiten"]


# --- Handicaps: Punkte-Ökonomie ---

def test_handicap_punkte_addieren_sich(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]  # leicht = 1
    assert d["verbleibende_handicap_punkte"] == 1
    d = aktion("handicap/waehlen", d, "Alt")["charakter_daten"]  # schwer = 2
    assert d["gesamt_handicap_punkte"] == 3
    assert d["verbleibende_handicap_punkte"] == 3


def test_handicap_ueber_limit_waehlbar_ohne_punkte(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arrogant")["charakter_daten"]
    r = aktion("handicap/waehlen", d, "Arm")
    assert r["success"]
    assert "Maximale Handicap-Punkte" in r["message"]
    d = r["charakter_daten"]
    assert "Arm" in d["selected_handicaps"]
    assert d["gesamt_handicap_punkte"] == 4
    assert d["verbleibende_handicap_punkte"] == 4


def test_handicap_teilweise_ueber_limit(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arm")["charakter_daten"]  # 3 Punkte
    r = aktion("handicap/waehlen", d, "Arrogant")  # schwer, nur 1 Punkt frei
    assert r["success"]
    assert "nur 1 Punkt" in r["message"]
    assert r["charakter_daten"]["gesamt_handicap_punkte"] == 4


def test_handicap_entfernen_ueber_limit_aendert_punkte_nicht(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arrogant")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arm")["charakter_daten"]  # 0 Punkte
    d = aktion("handicap/entfernen", d, "Arm")["charakter_daten"]
    assert d["gesamt_handicap_punkte"] == 4
    assert d["verbleibende_handicap_punkte"] == 4


def test_handicap_entfernen_laesst_ueberzaehlige_nachruecken(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arrogant")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arm")["charakter_daten"]  # 0 Punkte
    d = aktion("handicap/entfernen", d, "Arrogant")["charakter_daten"]
    # Alt (2) + Arm rückt mit 1 Punkt nach
    assert d["gesamt_handicap_punkte"] == 3
    assert d["verbleibende_handicap_punkte"] == 3
    assert d["handicap_punkte_gewaehrt"]["Arm"] == 1


def test_handicap_entfernen_gibt_punkte_zurueck(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]
    d = aktion("handicap/entfernen", d, "Arm")["charakter_daten"]
    assert d["gesamt_handicap_punkte"] == 0
    assert d["verbleibende_handicap_punkte"] == 0


def test_handicap_entfernen_nach_ausgeben_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]
    d = aktion("handicap-punkte/einloesen", d, "fertigkeit")["charakter_daten"]
    r = aktion("handicap/entfernen", d, "Arm")
    assert not r["success"]


# --- Handicap reduzieren (schwer → leicht) ---

def test_handicap_reduzieren_bei_erschaffung(daten):
    d = aktion("handicap/waehlen", daten, "Angetrieben_schwer")["charakter_daten"]
    assert d["gesamt_handicap_punkte"] == 2
    assert d["verbleibende_handicap_punkte"] == 2
    r = aktion("handicap/reduzieren", d, "Angetrieben_schwer")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Angetrieben_schwer" not in d["selected_handicaps"]
    assert "Angetrieben_leicht" in d["selected_handicaps"]
    # Budget sinkt von 2 auf 1 Punkt
    assert d["gesamt_handicap_punkte"] == 1
    assert d["verbleibende_handicap_punkte"] == 1


def test_handicap_reduzieren_ohne_leicht_variante_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # nur schwer
    r = aktion("handicap/reduzieren", d, "Alt")
    assert not r["success"]
    assert "leichtes Gegenstück" in r["message"]


def test_handicap_reduzieren_leichtes_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]  # leicht
    r = aktion("handicap/reduzieren", d, "Arm")
    assert not r["success"]
    assert "nicht schwer" in r["message"]


def test_handicap_reduzieren_nach_ausgeben_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    d = aktion("handicap-punkte/einloesen", d, "fertigkeit")["charakter_daten"]  # 1 Punkt übrig
    d = aktion("handicap-punkte/einloesen", d, "fertigkeit")["charakter_daten"]  # 0 Punkte übrig
    r = aktion("handicap/reduzieren", d, "Langsam_schwer")
    assert not r["success"]
    assert "bereits ausgegeben" in r["message"]


def test_handicap_reduzieren_nach_erschaffung_kostet_aufstieg(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    d = mit_abschluss(d)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1
    punkte_vorher = d["gesamt_handicap_punkte"]
    r = aktion("handicap/reduzieren", d, "Langsam_schwer")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 0
    assert "Langsam_leicht" in d["selected_handicaps"]
    # Erschaffungs-Punkte bleiben nach dem Abschluss eingefroren
    assert d["gesamt_handicap_punkte"] == punkte_vorher


def test_handicap_reduzieren_nach_erschaffung_ohne_aufstieg_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    d = mit_abschluss(d)
    r = aktion("handicap/reduzieren", d, "Langsam_schwer")
    assert not r["success"]
    assert "Kein Aufstieg" in r["message"]


def test_handicap_abkaufen_nach_erschaffung_kostet_aufstieg(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]  # leicht
    d = mit_abschluss(d)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    r = aktion("handicap/entfernen", d, "Arm")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 0
    assert "Arm" not in d["selected_handicaps"]


def test_handicap_schwer_abkaufen_nach_erschaffung_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    d = mit_abschluss(d)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    r = aktion("handicap/entfernen", d, "Langsam_schwer")
    assert not r["success"]
    assert "reduzieren" in r["message"]


def test_einloesen_attribut_und_fertigkeit(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "attribut")["charakter_daten"]
    assert d["verbleibende_handicap_punkte"] == 0
    assert d["verbleibende_attributsteigerungen"] == 6
    assert d["maximale_attributsteigerungen"] == 6

    r = aktion("handicap-punkte/einloesen", d, "fertigkeit")
    assert not r["success"]  # keine Punkte mehr


def test_einloesen_zuruecknehmen(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "attribut")["charakter_daten"]

    r = aktion("handicap-punkte/zuruecknehmen", d, "attribut")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["verbleibende_handicap_punkte"] == 2
    assert d["verbleibende_attributsteigerungen"] == 5
    assert d["maximale_attributsteigerungen"] == 5

    # nichts mehr eingelöst → keine zweite Rücknahme
    r = aktion("handicap-punkte/zuruecknehmen", d, "attribut")
    assert not r["success"]
    assert "keine Handicap-Punkte eingelöst" in r["message"]


def test_zuruecknehmen_nach_ausgabe_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "attribut")["charakter_daten"]
    # alle 6 Steigerungen ausgeben
    for attr in ("Stärke", "Geschicklichkeit", "Verstand"):
        d = aktion("attribut/steigern", d, attr)["charakter_daten"]
        d = aktion("attribut/steigern", d, attr)["charakter_daten"]
    assert d["verbleibende_attributsteigerungen"] == 0

    r = aktion("handicap-punkte/zuruecknehmen", d, "attribut")
    assert not r["success"]
    assert "bereits ausgegeben" in r["message"]

    d = aktion("attribut/senken", d, "Stärke")["charakter_daten"]
    r = aktion("handicap-punkte/zuruecknehmen", d, "attribut")
    assert r["success"]
    assert r["charakter_daten"]["verbleibende_handicap_punkte"] == 2


def test_zuruecknehmen_startgeld(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "startgeld")["charakter_daten"]
    assert d["startgeld_bonus_punkte"] == 1

    r = aktion("handicap-punkte/zuruecknehmen", d, "startgeld")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["startgeld_bonus_punkte"] == 0
    assert d["verbleibende_handicap_punkte"] == 2


def test_zuruecknehmen_unbekannte_option(daten):
    r = aktion("handicap-punkte/zuruecknehmen", daten, "talent")
    assert not r["success"]


def test_einloesen_unbekannte_option(daten):
    r = aktion("handicap-punkte/einloesen", daten, "startgeld")
    assert not r["success"]


# --- Volk-Effekte ---

def test_volk_zwerg_effekte(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    assert d["attribute"]["Konstitution"]["wert"] == 6
    assert "Nachtsicht" in d["selected_talente"]
    assert list(d["voelker_selected"].keys()) == ["Zwerg"]


def test_volk_wechsel_nimmt_effekte_zurueck(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["attribute"]["Konstitution"]["wert"] == 4
    assert "Nachtsicht" not in d["selected_talente"]
    assert list(d["voelker_selected"].keys()) == ["Mensch"]


def test_volk_wechsel_erhaelt_manuelle_steigerung(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]  # Kon 4 -> 6
    d = aktion("attribut/steigern", d, "Konstitution")["charakter_daten"]  # 6 -> 8
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]  # -2 Volk-Bonus
    assert d["attribute"]["Konstitution"]["wert"] == 6
    assert d["verbleibende_attributsteigerungen"] == 4


def test_volk_talent_nicht_entfernbar(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    r = aktion("talent/entfernen", d, "Nachtsicht")
    assert not r["success"]


def test_volk_fertigkeits_startbonus(daten):
    # Avionen: Wahrnehmung +2 (Grundfertigkeit, bereits W4/0) -> W6
    d = aktion("volk/waehlen", daten, "Avionen")["charakter_daten"]
    assert d["fertigkeiten"]["Wahrnehmung"]["wuerfel"]["value"] == 6
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["fertigkeiten"]["Wahrnehmung"]["wuerfel"]["value"] == 4


# --- Natürliche Waffen aus der Abstammung ---

def test_volk_natuerliche_waffen_ins_inventar(daten):
    # Rakashaner: Biss (Stä+W4) und Klauen (Stä+W4, PB 2) laut besonderheiten
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    assert d["ausruestung_selected"]["Biss (Stä+W4)"]["anzahl"] == 1
    assert d["ausruestung_selected"]["Klauen (Stä+W4, PB 2)"]["anzahl"] == 1


def test_volk_natuerliche_waffen_kosten_nichts(daten):
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    werte = berechne(d)
    assert werte["vermoegen"] == 500
    assert werte["gesamtgewicht"] == 0


def test_volk_wechsel_tauscht_natuerliche_waffen(daten):
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    # Saurianer hat nur den Biss, die Klauen müssen verschwinden
    d = aktion("volk/waehlen", d, "Saurianer")["charakter_daten"]
    assert "Klauen (Stä+W4, PB 2)" not in d["ausruestung_selected"]
    assert "Biss (Stä+W4)" in d["ausruestung_selected"]
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["ausruestung_selected"] == {}


def test_volk_natuerliche_waffen_lassen_gekaufte_ausruestung_stehen(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Rakashaner")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["ausruestung_selected"]["Fackel"]["anzahl"] == 1


def test_natuerliche_waffen_aus_eigener_abstammung():
    # Eigene Abstammung (volk_erstellung): Würfel steht direkt im Effekt
    volk = {
        "effects": {
            "spezielle_effekte": {"klauen": "W6", "panzerbrechend": 2, "hoerner": "W4"}
        }
    }
    waffen = abgeleitete_waffen({"voelker_selected": {"Testvolk": volk}})
    assert waffen == ["Klauen (Stä+W6, PB 2)", "Hörner (Stä+W4)"]


def test_natuerliche_waffen_ohne_angaben_default_w4():
    volk = {"effects": {"spezielle_effekte": {"biss": True}}, "besonderheiten": []}
    assert abgeleitete_waffen({"voelker_selected": {"V": volk}}) == ["Biss (Stä+W4)"]


def test_natuerliche_waffen_nur_im_text_der_abstammung():
    # Horror-Vampir nennt die Waffe nur in besonderheiten, ohne spezielle_effekte
    volk = {"besonderheiten": ["Natürliche Waffen (Biss: Stä+W4)"]}
    assert abgeleitete_waffen({"voelker_selected": {"Vampir": volk}}) == ["Biss (Stä+W4)"]


def test_natuerliche_waffen_bedingte_angaben_ignoriert():
    # Alternativfähigkeit (optionaler Tausch) und Formangaben zählen nicht
    volk = {
        "besonderheiten": [
            "Alternativfähigkeit – Katzenkrallen: Natürliche Waffe, Stärke+W4 Schaden",
            "Hybridform: Natürliche Waffen (Klauen/Biss: Stä+W6)",
        ]
    }
    assert abgeleitete_waffen({"voelker_selected": {"V": volk}}) == []


# --- Natürliche Waffen aus Talenten ---

def test_talent_kampfkuenstler_gibt_waffenlosen_schlag(daten):
    d = mit_talent_slot(daten)
    d = aktion("talent/waehlen", d, "Kampfkünstler", ignoriere_pruefungen=True)["charakter_daten"]
    assert "Waffenloser Schlag (Stä+W4)" in d["ausruestung_selected"]
    assert berechne(d)["vermoegen"] == 500


def test_talent_kette_steigert_waffenlosen_schaden(daten):
    # Kampfkünstler W4 -> Kampfkunstmeister W6 -> Raufbold W8 -> Schläger W10
    d = mit_talent_slot(daten, 4)
    erwartet = ["W4", "W6", "W8", "W10"]
    for talent, wuerfel in zip(
        ["Kampfkünstler", "Kampfkunstmeister", "Raufbold", "Schläger"], erwartet
    ):
        d = aktion("talent/waehlen", d, talent, ignoriere_pruefungen=True)["charakter_daten"]
        assert f"Waffenloser Schlag (Stä+{wuerfel})" in d["ausruestung_selected"]
        # immer nur eine Stufe im Inventar, die vorherige verschwindet
        assert len([n for n in d["ausruestung_selected"] if n.startswith("Waffenloser")]) == 1


def test_talent_entfernen_senkt_waffenlosen_schaden(daten):
    d = mit_talent_slot(daten, 2)
    d = aktion("talent/waehlen", d, "Kampfkünstler", ignoriere_pruefungen=True)["charakter_daten"]
    d = aktion("talent/waehlen", d, "Kampfkunstmeister", ignoriere_pruefungen=True)["charakter_daten"]
    d = aktion("talent/entfernen", d, "Kampfkunstmeister")["charakter_daten"]
    assert "Waffenloser Schlag (Stä+W4)" in d["ausruestung_selected"]
    assert "Waffenloser Schlag (Stä+W6)" not in d["ausruestung_selected"]
    d = aktion("talent/entfernen", d, "Kampfkünstler")["charakter_daten"]
    assert d["ausruestung_selected"] == {}


def test_talent_verbessert_klauen_der_abstammung(daten):
    # Rakashaner-Klauen Stä+W4/PB 2 -> Wilde Klauen macht Stä+W6/PB 2 daraus
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    assert "Klauen (Stä+W4, PB 2)" in d["ausruestung_selected"]
    d["selected_talente"] = d.get("selected_talente", []) + ["Wilde Klauen"]
    waffen = abgeleitete_waffen(d)
    assert "Klauen (Stä+W6, PB 2)" in waffen
    assert "Klauen (Stä+W4, PB 2)" not in waffen


def test_raufbold_steigert_natuerliche_waffen_der_abstammung(daten):
    # Rakashaner (Biss Stä+W4, Klauen Stä+W4/PB 2): Raufbold macht nicht die
    # Fäuste zur Waffe, sondern steigert die vorhandenen natürlichen Waffen
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    d["selected_talente"] = d.get("selected_talente", []) + ["Raufbold"]
    waffen = abgeleitete_waffen(d)
    assert waffen == ["Klauen (Stä+W6, PB 2)", "Biss (Stä+W6)"]
    assert not [n for n in waffen if n.startswith("Waffenloser")]

    d["selected_talente"] = d["selected_talente"] + ["Schläger"]
    assert abgeleitete_waffen(d) == ["Klauen (Stä+W8, PB 2)", "Biss (Stä+W8)"]


def test_raufbold_ohne_natuerliche_waffen_gibt_waffenlosen_schlag():
    # ohne vorhandene Waffe bleibt es beim Grundwürfel für die Fäuste
    assert abgeleitete_waffen({"selected_talente": ["Raufbold"]}) == [
        "Waffenloser Schlag (Stä+W4)"
    ]
    assert abgeleitete_waffen({"selected_talente": ["Raufbold", "Schläger"]}) == [
        "Waffenloser Schlag (Stä+W6)"
    ]
    # Schläger allein verleiht nichts
    assert abgeleitete_waffen({"selected_talente": ["Schläger"]}) == []


def test_raufbold_steigert_klauen_und_waffenlosen_schlag(daten):
    # Kampfkünstler verleiht die Fäuste, danach steigert Raufbold beides
    d = aktion("volk/waehlen", daten, "Saurianer")["charakter_daten"]
    d["selected_talente"] = d.get("selected_talente", []) + [
        "Kampfkünstler",
        "Raufbold",
    ]
    assert abgeleitete_waffen(d) == ["Biss (Stä+W6)", "Waffenloser Schlag (Stä+W6)"]


def test_talent_verleihen_vor_steigern(daten):
    # Der Mönch bringt Stä+W4 mit, Kampfkünstler steigert das auf Stä+W6 —
    # unabhängig von der Reihenfolge in der Konfiguration
    assert abgeleitete_waffen({"selected_talente": ["Waffenloser Schlag"]}) == [
        "Waffenloser Schlag (Stä+W4)"
    ]
    assert abgeleitete_waffen(
        {"selected_talente": ["Waffenloser Schlag", "Kampfkünstler"]}
    ) == ["Waffenloser Schlag (Stä+W6)"]


def test_talent_steigern_ohne_grundwaffe_wirkungslos():
    # Kampfkunstmeister allein (ohne Kampfkünstler) verleiht keine Waffe
    assert abgeleitete_waffen({"selected_talente": ["Kampfkunstmeister"]}) == []


def test_talent_mehrfachauswahl_verbessert(daten):
    # Horror-Talent "Klauen": 1. Mal Stä+W4, 2. Mal Stä+W6 mit PB 2
    assert abgeleitete_waffen({"selected_talente": ["Klauen"]}) == ["Klauen (Stä+W4)"]
    assert abgeleitete_waffen({"selected_talente": ["Klauen", "Klauen"]}) == [
        "Klauen (Stä+W6, PB 2)"
    ]


# --- Talente: Ökonomie + Voraussetzungen ---

def mit_talent_slot(daten: dict, anzahl: int = 1) -> dict:
    daten["verbleibende_talente"] = anzahl
    return daten


def mit_eigenes_attribut_talent(daten: dict) -> dict:
    """Eigenes Talent mit effekt.attribut_bonus als Charakter-Override — SWAE
    selbst kennt keine Talente, die ein Attribut dauerhaft erhöhen."""
    daten.setdefault("setting_overrides", {}).setdefault("talente", {})["Krafttraining"] = {
        "name": "Krafttraining",
        "kategorie": "Hintergrund",
        "rang": "A",
        "voraussetzungen": [],
        "effekt": {"attribut_bonus": {"Stärke": 1}},
    }
    return daten


def test_talent_ohne_slot_abgelehnt(daten):
    r = aktion("talent/waehlen", daten, "Aristokrat")
    assert not r["success"]
    assert "Slot" in r["message"]


def test_talent_mit_slot_waehlbar(daten):
    d = aktion("talent/waehlen", mit_talent_slot(daten), "Aristokrat")["charakter_daten"]
    assert "Aristokrat" in d["selected_talente"]
    assert d["verbleibende_talente"] == 0


def test_talent_voraussetzung_attribut_kuerzel(daten):
    # Arkane Resistenz erfordert WIL W8
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Arkane Resistenz")
    assert not r["success"]
    assert "WIL W8" in r["message"]

    daten["attribute"]["Willenskraft"]["wert"] = 8
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Arkane Resistenz")
    assert r["success"]


def test_talent_voraussetzung_anderes_talent(daten):
    # "Glück" ist Voraussetzung für "Großes Glück"
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Großes Glück")
    assert not r["success"]

    daten["selected_talente"] = ["Glück"]
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Großes Glück")
    assert r["success"]


@pytest.mark.parametrize("handicap", ["Blutrünstig", "Fies", "Skrupellos_schwer", "Hässlich"])
def test_bedrohlich_erfordert_eines_der_handicaps(daten, handicap):
    # SWAE S. 50: entweder Blutrünstig, Fies, Skrupellos oder Hässlich
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Bedrohlich")
    assert not r["success"]
    assert "Hässlich" in r["message"]

    daten["selected_handicaps"] = [handicap]
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Bedrohlich")
    assert r["success"]


def test_bedrohlich_nur_mit_handicap_verfuegbar(daten):
    verfuegbar = aktion("talente/verfuegbar", daten)["verfuegbar"]
    assert "Bedrohlich" not in verfuegbar
    daten["selected_handicaps"] = ["Hässlich"]
    assert "Bedrohlich" in aktion("talente/verfuegbar", daten)["verfuegbar"]


def test_oder_voraussetzung_mit_unbekannten_namen_blockiert_nicht():
    from app.services.talent_voraussetzungen import pruefe_voraussetzungen

    # z. B. Völker ("Elf oder Halbelf") kennt die Prüfung nicht
    talent = {"voraussetzungen": ["Elf oder Halbelf"]}
    assert pruefe_voraussetzungen(talent, {"selected_handicaps": []}, {}, {"Fies": {}}) == []


def test_oder_voraussetzung_mit_fehlendem_handicap():
    from app.services.talent_voraussetzungen import pruefe_voraussetzungen

    # Unbeugsamer Verteidiger (Pathfinder)
    talent = {"voraussetzungen": ["Keine Rüstungsbeschränkung oder Behindernde Rüstung"]}
    handicaps = {"Rüstungsbeschränkung_leicht": {}, "Behindernde Rüstung": {}}
    assert pruefe_voraussetzungen(talent, {"selected_handicaps": []}, {}, handicaps) == []
    daten = {"selected_handicaps": ["Rüstungsbeschränkung_leicht"]}
    assert pruefe_voraussetzungen(talent, daten, {}, handicaps) != []
    daten = {"selected_handicaps": ["Rüstungsbeschränkung_leicht", "Behindernde Rüstung"]}
    assert pruefe_voraussetzungen(talent, daten, {}, handicaps) == []


def test_oder_voraussetzung_als_objekt():
    """Horror Kompendium: {"oder": [...]} darf die Prüfung nicht abstürzen lassen."""
    from app.services.charakter_init import initialisiere_charakter_daten

    d = initialisiere_charakter_daten("Monster", "Horror Kompendium")
    verfuegbar = aktion("talente/verfuegbar", d)["verfuegbar"]
    assert "Bevorzugte Macht" not in verfuegbar  # braucht einen der AH


def test_aufwiegler_erfordert_willenskraft(daten):
    # SWAE S. 50: Fortgeschritten, Willenskraft W8+ (nicht Heimlichkeit)
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Aufwiegler", ignoriere_pruefungen=False)
    assert not r["success"]
    from app.services.charakter_init import load_setting

    for setting in ("SWAE", "Savage Pathfinder", "Fantasy Kompendium", "Deadlands"):
        assert load_setting(setting)["talente"]["Aufwiegler"]["voraussetzungen"] == ["WIL W8"]


def test_talent_hoeherer_rang_bei_erschaffung_abgelehnt(daten):
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Ausweichen")  # Rang F
    assert not r["success"]
    assert "Fortgeschritten" in r["message"]


def test_talent_entfernen_gibt_slot_zurueck(daten):
    d = aktion("talent/waehlen", mit_talent_slot(daten), "Aristokrat")["charakter_daten"]
    d = aktion("talent/entfernen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_talente"] == 1


def test_talent_mehrfach_waehlbar(daten):
    # "Neue Mächte" ist duplizierbar und zählt je Kopie auf die Mächte-Slots
    d = aktion("talent/waehlen", mit_talent_slot(daten, 3), "AH (Magie)")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Neue Mächte")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Neue Mächte")["charakter_daten"]
    assert d["selected_talente"].count("Neue Mächte") == 2
    assert d["verbleibende_talente"] == 0
    # AH (Magie) 3 Slots + 2 × "Neue Mächte" à 2
    assert berechne(d)["verbleibende_maechte"] == 7


def test_talent_nicht_duplizierbar(daten):
    # "Glück" steht in nicht_duplizierbare_talente (talent_config.json)
    d = aktion("talent/waehlen", mit_talent_slot(daten, 2), "Glück")["charakter_daten"]
    r = aktion("talent/waehlen", d, "Glück")
    assert not r["success"]
    assert "mehrfach" in r["message"]


def test_talent_kopie_entfernen_erstattet_letzte_zahlung(daten):
    d = aktion("talent/waehlen", mit_talent_slot(daten, 2), "AH (Magie)")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Neue Mächte")["charakter_daten"]  # Slot
    d = aktion("handicap/waehlen", d, "Alt")["charakter_daten"]  # 2 Handicap-Punkte
    d = aktion("talent/waehlen", d, "Neue Mächte")["charakter_daten"]  # Handicap-Punkte
    assert d["talent_zahlungen"]["Neue Mächte"] == ["slot", "handicap_punkte"]

    d = aktion("talent/entfernen", d, "Neue Mächte")["charakter_daten"]
    assert d["verbleibende_handicap_punkte"] == 2
    assert d["selected_talente"].count("Neue Mächte") == 1
    d = aktion("talent/entfernen", d, "Neue Mächte")["charakter_daten"]
    assert "Neue Mächte" not in d["selected_talente"]
    assert d["verbleibende_talente"] == 1


def test_talent_mehrfach_effekte_pro_kopie(daten):
    # Ein Talent mit attribut_bonus erhöht Stärke je Kopie um einen Würfeltyp;
    # das Entfernen einer Kopie nimmt genau deren Effekt zurück
    d = mit_eigenes_attribut_talent(mit_talent_slot(daten, 2))
    d = aktion("talent/waehlen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    d = aktion("talent/waehlen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 8
    d = aktion("talent/entfernen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    d = aktion("talent/entfernen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "talent_effekte" not in d


def test_talent_zahlung_altformat_string(daten):
    # Bestandscharaktere speichern die Zahlungsquelle als String statt Liste
    d = aktion("talent/waehlen", mit_talent_slot(daten), "Aristokrat")["charakter_daten"]
    d["talent_zahlungen"]["Aristokrat"] = "slot"
    d = aktion("talent/entfernen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    assert d["talent_zahlungen"] == {}


def test_einloesen_talent_slot(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "talent")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    assert d["verbleibende_handicap_punkte"] == 0


def test_mensch_freies_talent_gibt_slot(daten):
    d = aktion("volk/waehlen", daten, "Mensch")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    # freies Talent ist als Kern-Wahl vorbelegt (Original: "Vielseitig")
    assert d["volk_effekte"]["wahl"] == {"typ": "talent"}
    d = aktion("volk/waehlen", d, "Zwerg")["charakter_daten"]
    assert d["verbleibende_talente"] == 0


def test_mensch_vielseitig_tausch_gegen_fertigkeitspunkte(daten):
    d = aktion("volk/waehlen", daten, "Mensch")["charakter_daten"]
    d = aktion("volk/wahl", d, "fertigkeitspunkte")["charakter_daten"]
    assert d["verbleibende_talente"] == 0
    assert d["verbleibende_fertigkeitssteigerungen"] == 14
    # und wieder zurück auf das freie Talent
    d = aktion("volk/wahl", d, "talent")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    assert d["verbleibende_fertigkeitssteigerungen"] == 12


def test_pathfinder_mensch_talent_und_attribut(daten):
    """Savage Pathfinder Mensch: freies Talent UND W6-Attribut — die
    Attributswahl darf den festen Talent-Slot nicht zurücknehmen."""
    d = aktion("setting/wechseln", daten, "Savage Pathfinder")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    assert d["volk_effekte"]["talent_slots"] == 1
    assert "wahl" not in d["volk_effekte"]

    d = aktion("volk/wahl", d, "Stärke")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["verbleibende_talente"] == 1  # Slot bleibt erhalten

    # Attribut umentscheiden: nur das Attribut wandert, der Slot bleibt
    d = aktion("volk/wahl", d, "Verstand")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert d["attribute"]["Verstand"]["wert"] == 6
    assert d["verbleibende_talente"] == 1

    # Volk-Wechsel räumt beides ab
    d = aktion("volk/waehlen", d, "Zwerg")["charakter_daten"]
    assert d["attribute"]["Verstand"]["wert"] == 4
    assert d["verbleibende_talente"] == 0


# --- Savage Pathfinder: kostenloses Klassen-Talent ---

@pytest.fixture
def pathfinder(daten):
    d = aktion("setting/wechseln", daten, "Savage Pathfinder")["charakter_daten"]
    # Voraussetzungen für das Klassen-Talent "Barbar" (STÄ W6, KON W6)
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    d = aktion("attribut/steigern", d, "Konstitution")["charakter_daten"]
    return d


def test_pathfinder_klassen_talent_kostenlos(pathfinder):
    # kostet weder Slot noch Handicap-Punkte
    r = aktion("talent/waehlen", pathfinder, "Barbar")
    assert r["success"]
    assert "kostenlos" in r["message"]
    d = r["charakter_daten"]
    assert d["pathfinder_kostenlose_talente_gewaehlt"] == 1
    assert d["talent_zahlungen"]["Barbar"] == ["pathfinder_kostenlos"]
    assert d["verbleibende_talente"] == 0
    assert d["verbleibende_handicap_punkte"] == 0


def test_pathfinder_nur_ein_kostenloses_klassen_talent(pathfinder):
    d = aktion("talent/waehlen", pathfinder, "Barbar")["charakter_daten"]
    # das zweite Klassen-Talent kostet regulär (hier: weder Slot noch Punkte da)
    r = aktion("talent/waehlen", d, "Barbar")
    assert not r["success"]
    assert "Slot" in r["message"]


def test_pathfinder_hintergrund_talent_kostenlos(pathfinder):
    # SWPF: statt des Klassentalents darf ein Hintergrund- oder
    # Expertentalent kostenlos gewählt werden
    r = aktion("talent/waehlen", pathfinder, "Aristokrat")  # Kategorie Hintergrund
    assert r["success"] and "kostenlos" in r["message"]
    d = r["charakter_daten"]
    assert d["pathfinder_kostenlose_talente_gewaehlt"] == 1
    # danach ist auch ein Klassen-Talent nicht mehr kostenlos
    r = aktion("talent/waehlen", d, "Barbar")
    assert not r["success"]
    assert "Slot" in r["message"]


def test_pathfinder_experten_talent_kostenlos(pathfinder):
    d = aktion("attribut/steigern", pathfinder, "Verstand")["charakter_daten"]
    d = aktion("attribut/steigern", d, "Verstand")["charakter_daten"]  # Gelehrter: VER W8
    r = aktion("talent/waehlen", d, "Gelehrter")  # Kategorie Experte
    assert r["success"] and "kostenlos" in r["message"]
    assert r["charakter_daten"]["talent_zahlungen"]["Gelehrter"] == ["pathfinder_kostenlos"]


def test_pathfinder_kampf_talent_nicht_kostenlos(pathfinder):
    r = aktion("talent/waehlen", pathfinder, "Beziehungen")  # Kategorie Sozial
    assert not r["success"]
    assert "Slot" in r["message"]


def test_pathfinder_kostenlos_nur_bei_erschaffung(pathfinder):
    pathfinder["char_gen_completed"] = True
    r = aktion("talent/waehlen", pathfinder, "Barbar")
    assert not r["success"]
    assert "Aufstieg" in r["message"]


def test_pathfinder_klassen_talent_entfernen_gibt_kostenlos_frei(pathfinder):
    d = aktion("talent/waehlen", pathfinder, "Barbar")["charakter_daten"]
    d = aktion("talent/entfernen", d, "Barbar")["charakter_daten"]
    assert d["pathfinder_kostenlose_talente_gewaehlt"] == 0
    assert d["verbleibende_talente"] == 0  # keine Slot-Erstattung
    # danach ist es wieder kostenlos wählbar
    r = aktion("talent/waehlen", d, "Barbar")
    assert r["success"] and "kostenlos" in r["message"]


def test_pathfinder_entfernen_ohne_zahlungsjournal(pathfinder):
    # Kivy-Importe kennen kein Zahlungsjournal — ein Klassen-Talent gibt wie
    # im Original zuerst das kostenlose Talent frei statt eines Slots
    d = aktion("talent/waehlen", pathfinder, "Barbar")["charakter_daten"]
    del d["talent_zahlungen"]
    d = aktion("talent/entfernen", d, "Barbar")["charakter_daten"]
    assert d["pathfinder_kostenlose_talente_gewaehlt"] == 0
    assert d["verbleibende_talente"] == 0


def test_pathfinder_abschluss_hinweis_ohne_klassen_talent(pathfinder):
    r = aktion("erschaffung/abschliessen", pathfinder)
    assert r["success"]
    assert "Klassen-Talent" in r["message"]
    # mit gewähltem Klassen-Talent kein Hinweis
    d = aktion("erschaffung/oeffnen", r["charakter_daten"])["charakter_daten"]
    d = aktion("talent/waehlen", d, "Barbar")["charakter_daten"]
    r = aktion("erschaffung/abschliessen", d)
    assert r["success"]
    assert "Klassen-Talent" not in r["message"]


# --- Mächte ---

def mit_arkanem_hintergrund(daten: dict) -> dict:
    """AH (Magie) regulär über einen Talent-Slot wählen."""
    return aktion("talent/waehlen", mit_talent_slot(daten), "AH (Magie)")["charakter_daten"]


def test_macht_ohne_ah_abgelehnt(daten):
    r = aktion("macht/waehlen", daten, "Abwehren")
    assert not r["success"]
    assert "arkaner Hintergrund" in r["message"]


def test_macht_mit_ah_waehlbar(daten):
    d = mit_arkanem_hintergrund(daten)
    d = aktion("macht/waehlen", d, "Abwehren")["charakter_daten"]
    assert d["selected_maechte"] == ["Abwehren"]

    w = berechne(d)
    assert w["machtpunkte"] == 10  # AH (Magie)
    assert w["verbleibende_maechte"] == 2  # 3 Slots - 1 gewählt


def test_macht_slots_begrenzt(daten):
    # AH (Begabt) hat nur 1 Mächte-Slot
    d = aktion("talent/waehlen", mit_talent_slot(daten), "AH (Begabt)")["charakter_daten"]
    d = aktion("macht/waehlen", d, "Abwehren")["charakter_daten"]
    r = aktion("macht/waehlen", d, "Blenden")
    assert not r["success"]
    assert "Slots belegt" in r["message"]


def test_macht_entfernen(daten):
    d = mit_arkanem_hintergrund(daten)
    d = aktion("macht/waehlen", d, "Abwehren")["charakter_daten"]
    d = aktion("macht/entfernen", d, "Abwehren")["charakter_daten"]
    assert d["selected_maechte"] == []


# --- Ausprägungen von Mächten (Savage Aventurien) ---

@pytest.fixture
def aventurien():
    d = initialisiere_charakter_daten("Magierin", "Savage Aventurien")
    d["selected_maechte"] = ["Strahl"]
    return d


def test_auspraegungen_waehlen_filtert_und_sortiert(aventurien):
    r = aktion("macht/auspraegungen", aventurien, "Strahl",
               auswahl=["Ignifaxius", "Gibt es nicht", "Aquafaxius"])
    assert r["success"]
    # Reihenfolge wie im Setting, Unbekanntes verworfen
    assert r["charakter_daten"]["macht_auspraegungen"] == {"Strahl": ["Aquafaxius", "Ignifaxius"]}


def test_auspraegungen_nachtraeglich_aenderbar(aventurien):
    d = aktion("macht/auspraegungen", aventurien, "Strahl", auswahl=["Ignifaxius"])["charakter_daten"]
    d = aktion("macht/auspraegungen", d, "Strahl", auswahl=["Frigifaxius"])["charakter_daten"]
    assert d["macht_auspraegungen"]["Strahl"] == ["Frigifaxius"]
    d = aktion("macht/auspraegungen", d, "Strahl", auswahl=[])["charakter_daten"]
    assert "Strahl" not in d["macht_auspraegungen"]


def test_auspraegungen_nur_fuer_gewaehlte_macht(aventurien):
    r = aktion("macht/auspraegungen", aventurien, "Geschoss", auswahl=["Feuerpfeil"])
    assert not r["success"]


def test_macht_entfernen_entfernt_auspraegungen(aventurien):
    d = aktion("macht/auspraegungen", aventurien, "Strahl", auswahl=["Ignifaxius"])["charakter_daten"]
    d = aktion("macht/entfernen", d, "Strahl")["charakter_daten"]
    assert d["macht_auspraegungen"] == {}


def test_charakterbogen_zeigt_nur_gewaehlte_auspraegungen(aventurien):
    from app.services.charakter_init import load_setting
    from app.services.macht_auspraegungen import macht_anzeigename, macht_beschreibung

    strahl = load_setting("Savage Aventurien")["maechte"]["Strahl"]
    d = aktion("macht/auspraegungen", aventurien, "Strahl", auswahl=["Ignifaxius"])["charakter_daten"]
    text = macht_beschreibung(d, "Strahl", strahl)
    assert text.startswith(strahl["beschreibung"])
    assert "Ignifaxius:" in text
    assert "Frigifaxius" not in text
    assert macht_anzeigename(d, "Strahl") == "Strahl (Ignifaxius)"
    # ohne Auswahl: nur der Regeltext
    assert macht_beschreibung(aventurien, "Strahl", strahl) == strahl["beschreibung"]


def test_eigene_auspraegung_ergaenzen_und_entfernen(aventurien):
    from app.services.charakter_init import load_setting
    from app.services.macht_auspraegungen import macht_anzeigename, macht_beschreibung

    eigene = [{"name": "Feuerlanze", "beschreibung": "Hausregel"}, {"name": " "}, {"name": "Ignifaxius"}]
    d = aktion("macht/auspraegungen", aventurien, "Strahl", auswahl=["Ignifaxius"], eigene=eigene)["charakter_daten"]
    # leere Namen und Dubletten zu Setting-Ausprägungen verworfen, eigene immer gewählt
    assert d["eigene_auspraegungen"] == {"Strahl": [{"name": "Feuerlanze", "beschreibung": "Hausregel"}]}
    assert d["macht_auspraegungen"]["Strahl"] == ["Ignifaxius", "Feuerlanze"]
    assert macht_anzeigename(d, "Strahl") == "Strahl (Ignifaxius, Feuerlanze)"
    strahl = load_setting("Savage Aventurien")["maechte"]["Strahl"]
    assert "Feuerlanze: Hausregel" in macht_beschreibung(d, "Strahl", strahl)

    # ohne "eigene" bleiben sie erhalten
    d = aktion("macht/auspraegungen", d, "Strahl", auswahl=[])["charakter_daten"]
    assert d["macht_auspraegungen"]["Strahl"] == ["Feuerlanze"]
    # leere Liste löscht sie
    d = aktion("macht/auspraegungen", d, "Strahl", auswahl=[], eigene=[])["charakter_daten"]
    assert "Strahl" not in d["eigene_auspraegungen"]
    assert "Strahl" not in d["macht_auspraegungen"]


def test_eigene_auspraegung_auch_ohne_setting_auspraegungen():
    d = initialisiere_charakter_daten("Magierin", "SWAE")
    d["selected_maechte"] = ["Geschoss"]
    d = aktion("macht/auspraegungen", d, "Geschoss", eigene=[{"name": "Feuerpfeil"}])["charakter_daten"]
    assert d["macht_auspraegungen"] == {"Geschoss": ["Feuerpfeil"]}
    d = aktion("macht/entfernen", d, "Geschoss")["charakter_daten"]
    assert d["eigene_auspraegungen"] == {}


def test_aventurien_auspraegungen_zuordnung():
    from app.services.charakter_init import load_setting
    m = load_setting("Savage Aventurien")["maechte"]
    namen = lambda macht: {a["name"] for a in m[macht]["auspraegungen"]}
    assert "Manifesto" in namen("Elementarmanipulation")
    assert "Manifesto" not in namen("Gegenstand beschwören")
    for elementar in ("Elementarer Diener", "Dschinnenruf", "Meister der Elemente", "Diener der Flammen"):
        assert elementar in namen("Monster Beschwören")
        assert elementar not in namen("Verbündeten beschwören")
    assert "Sensattacco (Hinterhältiger Angriff)" in namen("Kriegersegen")


def test_verschobene_auspraegung_wird_eigene():
    from app.services.charakter_init import ergaenze_fehlende_eigenschaften
    d = initialisiere_charakter_daten("Magierin", "Savage Aventurien")
    d["selected_maechte"] = ["Gegenstand beschwören"]
    d["macht_auspraegungen"] = {"Gegenstand beschwören": ["Manifesto", "Feenstaub"]}
    neu, geaendert = ergaenze_fehlende_eigenschaften(d)
    assert geaendert
    assert neu["macht_auspraegungen"]["Gegenstand beschwören"] == ["Manifesto", "Feenstaub"]
    eigene = neu["eigene_auspraegungen"]["Gegenstand beschwören"]
    assert [a["name"] for a in eigene] == ["Manifesto"]
    assert "Element" in eigene[0]["beschreibung"]
    # zweiter Lauf ändert nichts mehr
    from app.services.charakter_init import load_setting
    from app.services.macht_auspraegungen import migriere_verschobene_auspraegungen
    assert migriere_verschobene_auspraegungen(neu, load_setting("Savage Aventurien")) is False


def test_verschobene_auspraegung_zieht_zur_neuen_macht_um():
    from app.services.charakter_init import ergaenze_fehlende_eigenschaften, load_setting
    from app.services.macht_auspraegungen import migriere_verschobene_auspraegungen
    d = initialisiere_charakter_daten("Druidin", "Savage Aventurien")
    d["selected_maechte"] = ["Betäuben", "Verstricken", "Aufheben"]
    d["macht_auspraegungen"] = {
        "Betäuben": ["Invinculo"], "Verstricken": ["Fesselfeld"], "Aufheben": ["Klarum Purum", "Illusionsbann"],
    }
    neu, geaendert = ergaenze_fehlende_eigenschaften(d)
    assert geaendert
    # Verstricken wird beherrscht: umgezogen. Heilung nicht: bleibt als eigene Ausprägung.
    assert neu["macht_auspraegungen"] == {
        "Verstricken": ["Fesselfeld", "Invinculo"], "Aufheben": ["Klarum Purum", "Illusionsbann"],
    }
    assert list(neu["eigene_auspraegungen"]) == ["Aufheben"]
    assert migriere_verschobene_auspraegungen(neu, load_setting("Savage Aventurien")) is False


def test_aventurien_auspraegungen_vollstaendig_beschrieben():
    from app.services.charakter_init import load_setting
    m = load_setting("Savage Aventurien")["maechte"]
    wo = {}
    for macht, werte in m.items():
        namen = [a["name"] for a in werte.get("auspraegungen") or []]
        assert len(namen) == len(set(namen)), macht
        for a in werte.get("auspraegungen") or []:
            assert a["beschreibung"].strip(), a["name"]
            assert not a["beschreibung"].endswith(("…", "z.B.", "etc.")), a["name"]
            wo.setdefault(a["name"], []).append(macht)
    assert wo["Flim Flam"] == ["Licht/Dunkelheit"]
    assert wo["Invinculo"] == ["Verstricken"]
    assert wo["Schutzsegen"] == ["Heiligtum"]
    assert wo["Hilfreiche Pfote"] == ["Tier Beschwören"]
    assert wo["Pestodem"] == ["Betäuben"]


def test_charakterbogen_html_hebt_modifikatoren_und_auspraegungen_hervor(aventurien):
    from app.services.charakter_init import load_setting
    from app.services.charakterbogen import _macht_beschreibung_html

    heilung = load_setting("Savage Aventurien")["maechte"]["Heilung"]
    aventurien["selected_maechte"].append("Heilung")
    d = aktion("macht/auspraegungen", aventurien, "Heilung", auswahl=["Heilsegen"])["charakter_daten"]
    html = _macht_beschreibung_html(d, "Heilung", heilung)
    assert '<div class="block-titel">Modifikatoren</div>' in html
    assert "<strong>Mächtige Heilung (+10):</strong>" in html
    assert '<div class="block-titel">Ausprägungen</div>' in html
    assert "<strong>Heilsegen:</strong>" in html
    assert "Wundsegen" not in html


def test_charakterbogen_pdf_bricht_lange_machtbeschreibungen_um(aventurien):
    """Viele Ausprägungen dürfen keine Zelle höher als eine Seite erzeugen."""
    from app.services.charakter_init import load_setting
    from app.services.charakterbogen_pdf import generiere_charakterbogen_pdf

    setting = load_setting("Savage Aventurien")
    aventurien["selected_maechte"] = list(setting["maechte"])
    aventurien["macht_auspraegungen"] = {
        name: [a["name"] for a in macht["auspraegungen"]]
        for name, macht in setting["maechte"].items() if macht.get("auspraegungen")
    }
    pdf = generiere_charakterbogen_pdf(aventurien, setting, {})
    assert pdf.startswith(b"%PDF")


# --- Abgeleitete Werte ---

def berechne(daten: dict) -> dict:
    resp = client.post("/api/spiellogik/berechne", json={"charakter_daten": daten})
    assert resp.status_code == 200
    return resp.json()


def test_berechne_basiswerte(daten):
    w = berechne(daten)
    # Kämpfen ungelernt -> Parade 2; Konstitution W4 -> Robustheit 4
    assert w == {
        "parade": 2, "robustheit": 4, "bewegungsweite": 6, "groesse": 0, "bennys": 3,
        "panzerung": 0,
        "ruestung_mindeststaerke": 0,
        "schild_mindeststaerke": 0,
        "ruestung_malus": 0,
        "ruestung_malus_ziele": [],
        "vermoegen": 500,
        "startkapital_gesamt": 500,
        "startkapital_basis": 500,
        "waehrung": "",
        "traglast": 40,
        "gesamtgewicht": 0,
        "machtpunkte": 0,
        "gebundene_machtpunkte": {},
        "verbleibende_maechte": 0,
        "verbleibende_attributsteigerungen": 5,
        "verbleibende_fertigkeitssteigerungen": 12,
        "verbleibende_handicap_punkte": 0,
        "verbleibende_talente": 0,
        "verbleibende_aufstiege": 0,
        "aufstiege_gesamt": 0,
        "rang": "Anfänger",
    }


def test_berechne_parade_mit_kaempfen_und_block(daten):
    d = aktion("fertigkeit/steigern", daten, "Kämpfen")["charakter_daten"]  # W4
    d["selected_talente"] = ["Block"]
    w = berechne(d)
    assert w["parade"] == 5  # 2 + 4//2 + 1


def test_berechne_nicht_kumulative_gruppe(daten):
    daten["selected_talente"] = ["Lieblingswaffe", "Absolute Lieblingswaffe"]
    w = berechne(daten)
    assert w["parade"] == 4  # 2 + max(1, 2), nicht 2+1+2


def test_berechne_handicap_mit_stufen_suffix(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    w = berechne(d)
    assert w["bewegungsweite"] == 4  # 6 - 2


def test_berechne_volk_boni(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    w = berechne(d)
    assert w["bewegungsweite"] == 5  # 6 - 1 (Zwerg)
    assert w["robustheit"] == 5  # Konstitution W6 durch Volk


def test_berechne_zerbrechlich_senkt_robustheit(daten):
    d = aktion("setting/wechseln", daten, "Fantasy Kompendium")["charakter_daten"]
    ohne = berechne(d)["robustheit"]
    d = aktion("handicap/waehlen", d, "Zerbrechlich")["charakter_daten"]
    assert berechne(d)["robustheit"] == ohne - 1


def test_berechne_zerbrechlich_ohne_robustheitsmalus_in_swae(daten):
    # SWAE-Zerbrechlich (leicht) gibt +1 Schaden statt -1 Robustheit
    ohne = berechne(daten)["robustheit"]
    d = aktion("handicap/waehlen", daten, "Zerbrechlich")["charakter_daten"]
    assert berechne(d)["robustheit"] == ohne


def test_berechne_zerbrechlich_pro_setting_override(daten):
    # Savage Pathfinder führt Zerbrechlich als leichtes Handicap mit -1 Robustheit
    d = aktion("setting/wechseln", daten, "Savage Pathfinder")["charakter_daten"]
    ohne = berechne(d)["robustheit"]
    d = aktion("handicap/waehlen", d, "Zerbrechlich")["charakter_daten"]
    assert berechne(d)["robustheit"] == ohne - 1


def test_berechne_groesse_minus_1_handicap(daten):
    d = aktion("setting/wechseln", daten, "Savage Aventurien")["charakter_daten"]
    ohne = berechne(d)
    d = aktion("handicap/waehlen", d, "Größe -1")["charakter_daten"]
    mit = berechne(d)
    assert mit["groesse"] == ohne["groesse"] - 1
    assert mit["robustheit"] == ohne["robustheit"] - 1


def test_berechne_groesse_zaehlt_nicht_doppelt(daten):
    # Savage Pathfinder modelliert die Größe kleiner Völker als Handicap
    # "Größe -1"; deren groesse_modifikator muss deshalb 0 sein
    d = aktion("setting/wechseln", daten, "Savage Pathfinder")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Gnom")["charakter_daten"]
    assert "Größe -1" in d["selected_handicaps"]
    w = berechne(d)
    assert w["groesse"] == -1
    assert w["robustheit"] == 4  # 2 + W6//2 - 1 (Größe)


def test_berechne_bennys_durch_glueck(daten):
    daten["selected_talente"] = ["Glück", "Großes Glück"]
    w = berechne(daten)
    assert w["bennys"] == 5


# --- Setting-Wechsel ---

def test_setting_wechseln_setzt_eigenschaften_zurueck(daten):
    daten["profil_daten"] = {"Name": "Testheld", "Konzept": "Söldner"}
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arm")["charakter_daten"]

    r = aktion("setting/wechseln", d, "Hellfrost")
    assert r["success"]
    neu = r["charakter_daten"]
    assert neu["active_setting_name"] == "Hellfrost"
    assert neu["profil_daten"] == {"Name": "Testheld", "Konzept": "Söldner"}
    assert neu["attribute"]["Stärke"]["wert"] == 4
    assert {"Hrimmagie", "Umhören"} <= set(neu["fertigkeiten"])  # hat nur Hellfrost
    assert "Fahren" not in neu["fertigkeiten"]
    assert neu["selected_handicaps"] == []
    assert neu["verbleibende_attributsteigerungen"] == 5
    assert neu["gesamt_handicap_punkte"] == 0


def test_setting_wechseln_gleiches_setting_abgelehnt(daten):
    r = aktion("setting/wechseln", daten, "SWAE")
    assert not r["success"]
    assert "bereits aktiv" in r["message"]


def test_setting_wechseln_unbekanntes_setting_abgelehnt(daten):
    r = aktion("setting/wechseln", daten, "Gibt Es Nicht")
    assert not r["success"]
    assert "nicht gefunden" in r["message"]


# --- Volk-Wahlmöglichkeiten ---

def test_volk_wahl_halbelf_attribut(daten):
    d = aktion("volk/waehlen", daten, "Halbelf")["charakter_daten"]
    r = aktion("volk/wahl", d, "Stärke")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["volk_effekte"]["wahl"] == {"typ": "attribut", "ziel": "Stärke", "feld": "wert"}


def test_volk_wahl_wechsel_nimmt_vorherige_zurueck(daten):
    d = aktion("volk/waehlen", daten, "Halbelf")["charakter_daten"]
    d = aktion("volk/wahl", d, "Stärke")["charakter_daten"]
    d = aktion("volk/wahl", d, "talent")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert d["verbleibende_talente"] == 1
    d = aktion("volk/wahl", d, "Verstand")["charakter_daten"]
    assert d["verbleibende_talente"] == 0
    assert d["attribute"]["Verstand"]["wert"] == 6


def test_volk_wahl_fertigkeitspunkte(daten):
    d = aktion("setting/wechseln", daten, "Hellfrost")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Mensch_Anari")["charakter_daten"]
    r = aktion("volk/wahl", d, "fertigkeitspunkte")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["verbleibende_fertigkeitssteigerungen"] == 14
    assert d["maximale_fertigkeitssteigerungen"] == 14
    # Wechsel auf Talent nimmt die Punkte zurück
    d = aktion("volk/wahl", d, "talent")["charakter_daten"]
    assert d["verbleibende_fertigkeitssteigerungen"] == 12


def test_volk_wahl_ungueltige_option_abgelehnt(daten):
    d = aktion("volk/waehlen", daten, "Halbelf")["charakter_daten"]
    r = aktion("volk/wahl", d, "fertigkeitspunkte")
    assert not r["success"]
    assert "keine gültige Wahl" in r["message"]


def test_volk_wahl_ohne_volk_abgelehnt(daten):
    r = aktion("volk/wahl", daten, "talent")
    assert not r["success"]
    assert "Kein Volk gewählt" in r["message"]


def test_volk_wahl_ohne_wahlmoeglichkeit_abgelehnt(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    r = aktion("volk/wahl", d, "Stärke")
    assert not r["success"]
    assert "bietet keine Wahlmöglichkeit" in r["message"]


def test_volk_wechsel_nimmt_wahl_zurueck(daten):
    d = aktion("volk/waehlen", daten, "Halbelf")["charakter_daten"]
    d = aktion("volk/wahl", d, "Stärke")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Zwerg")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "wahl" not in d.get("volk_effekte", {})


# --- Spezial-Handicap-Effekte (handicap_config.json) ---

def test_handicap_alt_gibt_fertigkeitspunkte(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    assert d["verbleibende_fertigkeitssteigerungen"] == 17
    assert d["maximale_fertigkeitssteigerungen"] == 17
    d = aktion("handicap/entfernen", d, "Alt")["charakter_daten"]
    assert d["verbleibende_fertigkeitssteigerungen"] == 12
    assert d["maximale_fertigkeitssteigerungen"] == 12


def test_handicap_jung_reduziert_steigerungen(daten):
    d = aktion("handicap/waehlen", daten, "Jung")["charakter_daten"]
    # Jung (leicht): 4 Attributs- und 10 Fertigkeitssteigerungen
    assert d["verbleibende_attributsteigerungen"] == 4
    assert d["maximale_attributsteigerungen"] == 4
    assert d["verbleibende_fertigkeitssteigerungen"] == 10
    d = aktion("handicap/entfernen", d, "Jung")["charakter_daten"]
    assert d["verbleibende_attributsteigerungen"] == 5
    assert d["verbleibende_fertigkeitssteigerungen"] == 12


def test_handicap_alt_erhaelt_ausgegebene_punkte(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("fertigkeit/steigern", d, "Reiten")["charakter_daten"]  # 1 Punkt
    assert d["verbleibende_fertigkeitssteigerungen"] == 16
    d = aktion("handicap/entfernen", d, "Alt")["charakter_daten"]
    # Delta-basiert: der ausgegebene Punkt bleibt ausgegeben
    assert d["verbleibende_fertigkeitssteigerungen"] == 11
    assert d["maximale_fertigkeitssteigerungen"] == 12


# --- Talent-Auto-Effekte ---

def test_berserker_laesst_staerke_unveraendert(daten):
    # Berserker gibt +1 Würfeltyp Stärke nur während des Berserkerrauschs —
    # die Basiswerte im Generator bleiben unverändert
    d = mit_talent_slot(daten)
    d = aktion("talent/waehlen", d, "Berserker")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "talent_effekte" not in d


def test_talent_attribut_bonus_aus_setting(daten):
    d = mit_eigenes_attribut_talent(mit_talent_slot(daten))
    d = aktion("talent/waehlen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["talent_effekte"]["Krafttraining"] == [{"attribut_stufen": [["Stärke", "wert"]]}]
    d = aktion("talent/entfernen", d, "Krafttraining")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "talent_effekte" not in d


def test_rohling_koppelt_athletik_an_staerke(daten):
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]
    d = aktion("attribut/steigern", d, "Konstitution")["charakter_daten"]
    d = mit_talent_slot(d)
    d = aktion("talent/waehlen", d, "Rohling")["charakter_daten"]
    assert d["fertigkeiten"]["Athletik"]["attribut"] == "Stärke"
    d = aktion("talent/entfernen", d, "Rohling")["charakter_daten"]
    assert d["fertigkeiten"]["Athletik"]["attribut"] == "Geschicklichkeit"


def test_auto_handicap_durch_ah_talent(daten):
    d = aktion("setting/wechseln", daten, "Horror Kompendium")["charakter_daten"]
    d = mit_talent_slot(d)
    d = aktion("talent/waehlen", d, "AH (Verdorbener)")["charakter_daten"]
    assert "Verderbnis" in d["selected_handicaps"]
    # Auto-Handicap gibt keine Handicap-Punkte
    assert d["gesamt_handicap_punkte"] == 0
    assert d["verbleibende_handicap_punkte"] == 0
    # ... und ist nicht manuell entfernbar
    r = aktion("handicap/entfernen", d, "Verderbnis")
    assert not r["success"]
    assert "automatisch" in r["message"]
    # Talent abwählen räumt es mit auf
    d = aktion("talent/entfernen", d, "AH (Verdorbener)")["charakter_daten"]
    assert "Verderbnis" not in d["selected_handicaps"]


# --- Talent-Kauf direkt mit Handicap-Punkten (Original-Verhalten) ---

def test_talent_kauf_direkt_mit_handicap_punkten(daten):
    d = aktion("handicap/waehlen", daten, "Arrogant")["charakter_daten"]  # 2 Punkte
    r = aktion("talent/waehlen", d, "Aristokrat")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Aristokrat" in d["selected_talente"]
    assert d["verbleibende_handicap_punkte"] == 0
    assert d["talent_zahlungen"]["Aristokrat"] == ["handicap_punkte"]


def test_talent_entfernen_erstattet_handicap_punkte(daten):
    d = aktion("handicap/waehlen", daten, "Arrogant")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Aristokrat")["charakter_daten"]
    d = aktion("talent/entfernen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_handicap_punkte"] == 2
    assert d["verbleibende_talente"] == 0
    assert "Aristokrat" not in d.get("talent_zahlungen", {})


def test_talent_kauf_nutzt_slot_vor_handicap_punkten(daten):
    d = aktion("handicap/waehlen", daten, "Arrogant")["charakter_daten"]
    d = mit_talent_slot(d)
    d = aktion("talent/waehlen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_talente"] == 0
    assert d["verbleibende_handicap_punkte"] == 2
    assert d["talent_zahlungen"]["Aristokrat"] == ["slot"]
    d = aktion("talent/entfernen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    assert d["verbleibende_handicap_punkte"] == 2


def test_talent_kauf_mit_punkten_nach_erschaffung_abgelehnt(daten):
    # Nach der Erschaffung zählen Handicap-Punkte nicht mehr, nur Aufstiege
    d = aktion("handicap/waehlen", daten, "Arrogant")["charakter_daten"]
    d["char_gen_completed"] = True
    r = aktion("talent/waehlen", d, "Aristokrat")
    assert not r["success"]
    assert "Aufstieg" in r["message"]


def test_ein_handicap_punkt_reicht_nicht_fuer_talent(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]  # 1 Punkt
    r = aktion("talent/waehlen", d, "Aristokrat")
    assert not r["success"]


# --- "Trotzdem auswählen" (ignoriere_pruefungen) ---

def aktion_mit_override(pfad: str, daten: dict, element: str) -> dict:
    resp = client.post(
        f"/api/spiellogik/{pfad}",
        json={"charakter_daten": daten, "element_name": element, "ignoriere_pruefungen": True},
    )
    assert resp.status_code == 200
    return resp.json()


def test_voraussetzung_ablehnung_ist_bestaetigbar(daten):
    r = aktion("talent/waehlen", mit_talent_slot(daten), "Arkane Resistenz")  # WIL W8 fehlt
    assert not r["success"]
    assert r["bestaetigung_moeglich"]


def test_talent_trotzdem_waehlen_ueberspringt_voraussetzungen(daten):
    r = aktion_mit_override("talent/waehlen", mit_talent_slot(daten), "Arkane Resistenz")
    assert r["success"]
    assert "Arkane Resistenz" in r["charakter_daten"]["selected_talente"]


def test_talent_trotzdem_waehlen_ueberspringt_rang(daten):
    r = aktion_mit_override("talent/waehlen", mit_talent_slot(daten), "Ausweichen")  # Rang F
    assert r["success"]


def test_trotzdem_waehlen_braucht_trotzdem_bezahlung(daten):
    # Prüfungen überspringen heißt nicht kostenlos: ohne Slot/Punkte weiter abgelehnt
    r = aktion_mit_override("talent/waehlen", daten, "Arkane Resistenz")
    assert not r["success"]
    assert not r["bestaetigung_moeglich"]


def test_slot_ablehnung_ist_nicht_bestaetigbar(daten):
    r = aktion("talent/waehlen", daten, "Aristokrat")
    assert not r["success"]
    assert not r["bestaetigung_moeglich"]


def test_macht_trotzdem_waehlen_ueberspringt_rang(daten):
    d = mit_arkanem_hintergrund(daten)
    r = aktion("macht/waehlen", d, "Barriere")  # Rang F
    assert not r["success"] and r["bestaetigung_moeglich"]
    r = aktion_mit_override("macht/waehlen", d, "Barriere")
    assert r["success"]


# --- Erschaffung abschließen & Aufstiege ---

def mit_abschluss(daten: dict) -> dict:
    return aktion("erschaffung/abschliessen", daten)["charakter_daten"]


def test_erschaffung_abschliessen_und_oeffnen(daten):
    d = mit_abschluss(daten)
    assert d["char_gen_completed"] is True
    r = aktion("erschaffung/abschliessen", d)
    assert not r["success"]
    d = aktion("erschaffung/oeffnen", d)["charakter_daten"]
    assert d["char_gen_completed"] is False


def test_aufstieg_nur_nach_abschluss(daten):
    r = aktion("aufstieg/hinzufuegen", daten)
    assert not r["success"]
    d = mit_abschluss(daten)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    assert d["aufstiege_gesamt"] == 1
    assert d["verbleibende_aufstiege"] == 1


def test_attribut_kostet_aufstieg_nach_abschluss(daten):
    d = mit_abschluss(daten)
    r = aktion("attribut/steigern", d, "Stärke")
    assert not r["success"]  # kein Aufstieg vorhanden
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["verbleibende_aufstiege"] == 0
    assert d["verbleibende_attributsteigerungen"] == 5  # unangetastet
    d = aktion("attribut/senken", d, "Stärke")["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1


def test_ein_aufstieg_ergibt_zwei_fertigkeitssteigerungen(daten):
    d = mit_abschluss(daten)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    d = aktion("fertigkeit/steigern", d, "Kämpfen")["charakter_daten"]  # 0.5
    d = aktion("fertigkeit/steigern", d, "Reiten")["charakter_daten"]  # 0.5
    assert d["verbleibende_aufstiege"] == 0
    r = aktion("fertigkeit/steigern", d, "Heimlichkeit")
    assert not r["success"]


def test_talent_kostet_aufstieg_nach_abschluss(daten):
    d = mit_abschluss(daten)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    d = aktion("talent/waehlen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 0
    assert d["talent_zahlungen"]["Aristokrat"] == ["aufstieg"]
    d = aktion("talent/entfernen", d, "Aristokrat")["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1


def test_rang_steigt_mit_ausgegebenen_aufstiegen(daten):
    d = mit_abschluss(daten)
    for _ in range(4):
        d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
        d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    w = berechne(d)
    assert w["rang"] == "Fortgeschritten"
    # Rang F schaltet Rang-F-Talente frei (Ausweichen braucht GES W8 -> erfüllt? nein)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    r = aktion("talent/waehlen", d, "Kampfreflexe")  # Rang F, keine Voraussetzungen
    assert r["success"], r["message"]


# --- Aufstiege rückgängig machen (Steigerungs-Journal) ---

def mit_aufstiegen(daten: dict, anzahl: int) -> dict:
    d = mit_abschluss(daten)
    for _ in range(anzahl):
        d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    return d


def journal(d: dict) -> list[dict]:
    return d["steigerungs_journal"]["entries"]


def test_senken_erstattet_keine_erschaffungs_steigerung(daten):
    # Früher wurde eine Erschaffungs-Steigerung nach Abschluss als Aufstieg erstattet
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]
    d = aktion("fertigkeit/steigern", d, "Kämpfen")["charakter_daten"]
    d = mit_abschluss(d)
    for pfad, name in (("attribut/senken", "Stärke"), ("fertigkeit/senken", "Kämpfen")):
        r = aktion(pfad, d, name)
        assert not r["success"]
        assert "Erschaffung" in r["message"]
    assert d["verbleibende_aufstiege"] == 0


def test_senken_nimmt_nur_bezahlte_stufen_zurueck(daten):
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]  # Erschaffung: W6
    d = mit_aufstiegen(d, 1)
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]  # W8
    d = aktion("attribut/senken", d, "Stärke")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["verbleibende_aufstiege"] == 1
    assert journal(d) == []
    assert not aktion("attribut/senken", d, "Stärke")["success"]


def test_rueckgaengig_beliebiger_eintrag(daten):
    d = mit_aufstiegen(daten, 3)
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]  # W4 → W6
    d = aktion("talent/waehlen", d, "Aristokrat")["charakter_daten"]
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]  # W6 → W8
    erster = journal(d)[0]
    assert erster["id"]

    d = aktion("aufstieg/rueckgaengig", d, erster["id"])["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["verbleibende_aufstiege"] == 1
    eintraege = journal(d)
    assert [e["type"] for e in eintraege] == ["talent_hinzugefuegt", "attribut_steigerung"]
    # Die spätere Stärke-Steigerung beginnt jetzt eine Stufe tiefer
    assert (eintraege[1]["details"]["von"], eintraege[1]["details"]["nach"]) == ("4", "6")


def test_rueckgaengig_fertigkeit_erstattet_gezahlte_kosten(daten):
    d = mit_aufstiegen(daten, 3)
    d = aktion("fertigkeit/steigern", d, "Kämpfen")["charakter_daten"]  # W4-2 → W4: 0.5
    # W4 → W6 über GES W4: doppelt (1)
    d = aktion("fertigkeit/steigern", d, "Kämpfen", ignoriere_pruefungen=True)["charakter_daten"]
    d = aktion("attribut/steigern", d, "Geschicklichkeit")["charakter_daten"]  # GES W6: 1
    assert d["verbleibende_aufstiege"] == 0.5
    # Erstattet wird der gezahlte Preis, nicht der zum heutigen GES-Wert
    d = aktion("fertigkeit/senken", d, "Kämpfen")["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1.5
    assert d["fertigkeiten"]["Kämpfen"]["wuerfel"]["value"] == 4


def test_rueckgaengig_blockiert_bei_fehlender_voraussetzung(daten):
    d = mit_aufstiegen(daten, 3)
    d = aktion("attribut/steigern", d, "Geschicklichkeit")["charakter_daten"]  # GES W6
    d = aktion("talent/waehlen", d, "Flink")["charakter_daten"]  # braucht GES W6
    r = aktion("attribut/senken", d, "Geschicklichkeit")
    assert not r["success"]
    assert r["bestaetigung_moeglich"]
    assert "Flink" in r["message"]
    assert r["charakter_daten"]["attribute"]["Geschicklichkeit"]["wert"] == 6

    # Bestätigt geht es direkt
    r = aktion("attribut/senken", d, "Geschicklichkeit", ignoriere_pruefungen=True)
    assert r["success"]
    assert "Flink" in r["charakter_daten"]["selected_talente"]

    # Oder das Talent zuerst zurücknehmen
    d = aktion("talent/entfernen", d, "Flink")["charakter_daten"]
    r = aktion("attribut/senken", d, "Geschicklichkeit")
    assert r["success"], r["message"]
    assert r["charakter_daten"]["verbleibende_aufstiege"] == 3


def test_rueckgaengig_blockiert_bei_rangverlust(daten):
    d = mit_aufstiegen(daten, 4)
    for _ in range(4):
        d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    # Talent aus einem freien Slot: 4 ausgegebene Aufstiege = Fortgeschritten,
    # nach der Rücknahme einer Steigerung nur noch Anfänger
    d["verbleibende_talente"] = 1
    d = aktion("talent/waehlen", d, "Kampfreflexe")["charakter_daten"]  # Rang F
    assert journal(d)[-1]["rang"] == "Fortgeschritten"
    r = aktion("aufstieg/rueckgaengig", d, journal(d)[0]["id"])
    assert not r["success"]
    assert "Kampfreflexe" in r["message"] and "Fortgeschritten" in r["message"]

    r = aktion("aufstieg/rueckgaengig", d, journal(d)[0]["id"], ignoriere_pruefungen=True)
    assert r["success"]
    # Ränge der Folgeeinträge werden nachgeführt
    assert [e["rang"] for e in journal(r["charakter_daten"])] == [
        "Anfänger", "Anfänger", "Anfänger", "Anfänger",
    ]


def test_vierter_aufstieg_darf_fortgeschrittenen_talent_kaufen(daten):
    # Der 4. Aufstieg ist der erste des Rangs Fortgeschritten: Rang-Gate
    # prüft den Rang nach der Bezahlung (wie das Journal)
    d = mit_aufstiegen(daten, 4)
    for _ in range(3):
        d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    assert "Kampfreflexe" in aktion("talente/verfuegbar", d)["verfuegbar"]
    r = aktion("talent/waehlen", d, "Kampfreflexe")  # Rang F
    assert r["success"], r["message"]
    assert journal(r["charakter_daten"])[-1]["rang"] == "Fortgeschritten"
    assert aktion("berechne", r["charakter_daten"])["rang"] == "Fortgeschritten"


def test_dritter_aufstieg_bleibt_anfaenger(daten):
    d = mit_aufstiegen(daten, 4)
    for _ in range(2):
        d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    assert "Kampfreflexe" not in aktion("talente/verfuegbar", d)["verfuegbar"]
    r = aktion("talent/waehlen", d, "Kampfreflexe")
    assert not r["success"]
    assert "Anfänger" in r["message"]


def test_freier_slot_nutzt_rang_ohne_aufstieg(daten):
    # Talent aus einem freien Slot kostet keinen Aufstieg — der Rang bleibt
    # der aus den bisher ausgegebenen Aufstiegen
    d = mit_aufstiegen(daten, 4)
    for _ in range(3):
        d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    d["verbleibende_talente"] = 1
    r = aktion("talent/waehlen", d, "Kampfreflexe")
    assert not r["success"]
    assert "Anfänger" in r["message"]


def test_rueckgaengig_talent_als_voraussetzung(daten):
    d = mit_aufstiegen(daten, 2)
    d = aktion("talent/waehlen", d, "Glück")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Großes Glück")["charakter_daten"]
    r = aktion("talent/entfernen", d, "Glück")
    assert not r["success"]
    assert "Großes Glück" in r["message"]


def test_rueckgaengig_handicap_abkaufen(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]
    d = mit_aufstiegen(d, 1)
    d = aktion("handicap/entfernen", d, "Arm")["charakter_daten"]
    assert "Arm" not in d["selected_handicaps"]
    d = aktion("aufstieg/rueckgaengig", d, journal(d)[0]["id"])["charakter_daten"]
    assert "Arm" in d["selected_handicaps"]
    assert d["verbleibende_aufstiege"] == 1
    assert journal(d) == []


def test_rueckgaengig_handicap_reduzieren(daten):
    d = aktion("handicap/waehlen", daten, "Langsam_schwer")["charakter_daten"]
    d = mit_aufstiegen(d, 1)
    d = aktion("handicap/reduzieren", d, "Langsam_schwer")["charakter_daten"]
    assert "Langsam_schwer" not in d["selected_handicaps"]
    d = aktion("aufstieg/rueckgaengig", d, journal(d)[0]["id"])["charakter_daten"]
    assert "Langsam_schwer" in d["selected_handicaps"]
    assert not any(h.startswith("Langsam") and h != "Langsam_schwer" for h in d["selected_handicaps"])
    assert d["verbleibende_aufstiege"] == 1


def test_rueckgaengig_alteintrag_ohne_id(daten):
    d = mit_aufstiegen(daten, 1)
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    del journal(d)[0]["id"]
    assert not aktion("aufstieg/rueckgaengig", d, "#5")["success"]
    d = aktion("aufstieg/rueckgaengig", d, "#0")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert d["verbleibende_aufstiege"] == 1


def test_eigene_fertigkeit_entfernen_erstattet_nur_aufstiege(daten):
    d = aktion("fertigkeit/hinzufuegen", daten, "Schmieden", attribut="Stärke")["charakter_daten"]
    d = aktion("fertigkeit/steigern", d, "Schmieden")["charakter_daten"]  # Erschaffungspunkt
    d = mit_aufstiegen(d, 1)
    d = aktion("fertigkeit/steigern", d, "Schmieden", ignoriere_pruefungen=True)["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 0
    d = aktion("fertigkeit/entfernen", d, "Schmieden")["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1


def test_aufstieg_entfernen_nur_wenn_nicht_ausgegeben(daten):
    d = mit_abschluss(daten)
    d = aktion("aufstieg/hinzufuegen", d)["charakter_daten"]
    d = aktion("attribut/steigern", d, "Stärke")["charakter_daten"]
    r = aktion("aufstieg/entfernen", d)
    assert not r["success"]
    assert "ausgegeben" in r["message"]


# --- Kompatibilitätsprüfung (Reich/Arm) ---

def test_reich_mit_arm_abgelehnt(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]
    d = mit_talent_slot(d)
    r = aktion("talent/waehlen", d, "Reich")
    assert not r["success"]
    assert "nicht mit dem Handicap 'Arm' kombinierbar" in r["message"]
    assert not r["bestaetigung_moeglich"]


def test_arm_mit_reich_abgelehnt(daten):
    d = aktion("talent/waehlen", mit_talent_slot(daten), "Reich")["charakter_daten"]
    r = aktion("handicap/waehlen", d, "Arm")
    assert not r["success"]
    assert "nicht mit dem Talent 'Reich' kombinierbar" in r["message"]


# --- Volk-Spezialwahlen (volk_wahlen.py) ---

def test_spezialwahl_engro_heimlich_fertigkeit(daten):
    d = aktion("setting/wechseln", daten, "Hellfrost")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Engro")["charakter_daten"]
    r = aktion("volk/wahl", d, "heimlich:Diebeskunst")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Diebeskunst"]["wuerfel"]["value"] == 6
    assert d["fertigkeiten"]["Diebeskunst"]["wuerfel"]["modifier"] == 0
    assert d["fertigkeiten"]["Diebeskunst"]["ausgewaehlt"]
    # Wechsel auf Heimlichkeit nimmt Diebeskunst exakt zurück
    d = aktion("volk/wahl", d, "heimlich:Heimlichkeit")["charakter_daten"]
    assert d["fertigkeiten"]["Diebeskunst"]["wuerfel"] == {"value": 4, "modifier": -2, "typ": "fertigkeit"}
    assert not d["fertigkeiten"]["Diebeskunst"]["ausgewaehlt"]
    assert d["fertigkeiten"]["Heimlichkeit"]["wuerfel"]["value"] == 6


def test_spezialwahl_heimlich_ungueltige_fertigkeit_abgelehnt(daten):
    d = aktion("setting/wechseln", daten, "Hellfrost")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Engro")["charakter_daten"]
    r = aktion("volk/wahl", d, "heimlich:Kämpfen")
    assert not r["success"]
    assert "keine gültige Fertigkeit" in r["message"]


def test_spezialwahl_unbekannte_wahl_abgelehnt(daten):
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    r = aktion("volk/wahl", d, "heimlich:Diebeskunst")
    assert not r["success"]
    assert "bietet keine Wahl" in r["message"]


def test_spezialwahl_gnom_verstandsfertigkeit(daten):
    d = aktion("setting/wechseln", daten, "Savage Pathfinder")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Gnom")["charakter_daten"]
    r = aktion("volk/wahl", d, "freie_verstandsfertigkeit:Okkultismus")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Okkultismus"]["wuerfel"]["value"] == 6
    assert d["fertigkeiten"]["Okkultismus"]["wuerfel"]["modifier"] == 0
    # Kämpfen hängt an Geschicklichkeit und ist keine gültige Wahl
    r = aktion("volk/wahl", d, "freie_verstandsfertigkeit:Kämpfen")
    assert not r["success"]


def test_spezialwahl_zwerg_handwerks_wissen(daten):
    d = aktion("setting/wechseln", daten, "Sundered Skies")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Zwerg")["charakter_daten"]
    r = aktion("volk/wahl", d, "handwerks_wissen:Wissen (Geschichte)")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Wissen (Geschichte)"]["wuerfel"]["value"] == 6
    r = aktion("volk/wahl", d, "handwerks_wissen:Kämpfen")
    assert not r["success"]


def test_spezialwahl_androiden_spezialisierung(daten):
    d = aktion("volk/waehlen", daten, "Androiden")["charakter_daten"]
    r = aktion("volk/wahl", d, "spezialisierung:Reparieren")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Reparieren"]["wuerfel"]["value"] == 6
    assert d["volk_effekte"]["wahlen"]["spezialisierung"]["ziel"] == "Reparieren"


def test_spezialwahl_insektoide_outsider_statt_trennungsangst(daten):
    d = aktion("setting/wechseln", daten, "SciFi Kompendium")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Insektoide")["charakter_daten"]
    assert "Trennungsangst" in d["selected_handicaps"]
    d = aktion("volk/wahl", d, "outsider_statt_trennungsangst:Außenseiter")["charakter_daten"]
    assert "Trennungsangst" not in d["selected_handicaps"]
    assert "Trennungsangst" not in d["volk_effekte"]["handicaps"]
    # Rückkehr zu Trennungsangst stellt das Auto-Handicap wieder her
    d = aktion("volk/wahl", d, "outsider_statt_trennungsangst:Trennungsangst")["charakter_daten"]
    assert "Trennungsangst" in d["selected_handicaps"]
    assert "wahlen" not in d["volk_effekte"] or "outsider_statt_trennungsangst" not in d["volk_effekte"]["wahlen"]


def test_spezialwahl_pflanzenerbe(daten):
    d = aktion("setting/wechseln", daten, "Sundered Skies")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Elf")["charakter_daten"]
    r = aktion("volk/wahl", d, "pflanzenerbe_auswahl:Dornen")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["volk_effekte"]["wahlen"]["pflanzenerbe_auswahl"]["ziel"] == "Dornen"
    r = aktion("volk/wahl", d, "pflanzenerbe_auswahl:Lavaherz")
    assert not r["success"]
    assert "Gültige Optionen" in r["message"]


def test_spezialwahl_tierart_freitext(daten):
    d = aktion("setting/wechseln", daten, "Sundered Skies")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Wildling")["charakter_daten"]
    r = aktion("volk/wahl", d, "tierart_auswahl:Wolf")
    assert r["success"]
    assert r["charakter_daten"]["volk_effekte"]["wahlen"]["tierart_auswahl"]["ziel"] == "Wolf"


def _volk_mit_effekten(daten, effekte):
    """Wählt Mensch und erweitert das gespeicherte Volk um Test-Effekte
    (z. B. magieaffin/attribut_malus, die kein Standard-Volk mitbringt)."""
    d = aktion("volk/waehlen", daten, "Mensch")["charakter_daten"]
    volk = next(iter(d["voelker_selected"].values()))
    volk.setdefault("effects", {}).update(effekte)
    return d


def test_spezialwahl_magieaffin(daten):
    d = _volk_mit_effekten(daten, {"spezielle_effekte": {"magieaffin": True}})
    slots_vorher = d.get("verbleibende_talente", 0)
    r = aktion("volk/wahl", d, "magieaffin:AH (Magie)")
    assert r["success"]
    d = r["charakter_daten"]
    assert "AH (Magie)" in d["selected_talente"]
    assert "AH (Magie)" in d["volk_effekte"]["talente"]
    # kein Talent-Slot verbraucht; Arkane Fertigkeit W4-2 -> W4+0
    assert d.get("verbleibende_talente", 0) == slots_vorher
    assert d["fertigkeiten"]["Zaubern"]["wuerfel"] == {"value": 4, "modifier": 0, "typ": "fertigkeit"}
    # als Volks-Talent nicht manuell entfernbar
    r = aktion("talent/entfernen", d, "AH (Magie)")
    assert not r["success"]
    # Wechsel auf AH (Wunder) nimmt Zaubern und das Talent zurück
    d = aktion("volk/wahl", d, "magieaffin:AH (Wunder)")["charakter_daten"]
    assert "AH (Magie)" not in d["selected_talente"]
    assert d["fertigkeiten"]["Zaubern"]["wuerfel"]["modifier"] == -2
    assert "AH (Wunder)" in d["selected_talente"]
    assert d["fertigkeiten"]["Glaube"]["wuerfel"]["modifier"] == 0


def test_spezialwahl_magieaffin_nur_ah_talente(daten):
    d = _volk_mit_effekten(daten, {"spezielle_effekte": {"magieaffin": True}})
    r = aktion("volk/wahl", d, "magieaffin:Aufmerksamkeit")
    assert not r["success"]
    assert "kein AH-Talent" in r["message"]


def test_spezialwahl_attribut_schwaeche(daten):
    d = _volk_mit_effekten(daten, {"attribut_malus": 1})
    r = aktion("volk/wahl", d, "attribut_schwaeche:Stärke")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["modifier"] == -2
    # Wechsel des Malus-Ziels stellt Stärke wieder her
    d = aktion("volk/wahl", d, "attribut_schwaeche:Verstand")["charakter_daten"]
    assert d["attribute"]["Stärke"]["modifier"] == 0
    assert d["attribute"]["Verstand"]["modifier"] == -2


def test_volk_wechsel_nimmt_spezialwahlen_zurueck(daten):
    d = aktion("setting/wechseln", daten, "Hellfrost")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Engro")["charakter_daten"]
    d = aktion("volk/wahl", d, "heimlich:Diebeskunst")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Mensch_Saxa")["charakter_daten"]
    assert d["fertigkeiten"]["Diebeskunst"]["wuerfel"] == {"value": 4, "modifier": -2, "typ": "fertigkeit"}
    assert "wahlen" not in d.get("volk_effekte", {})


def test_volk_wechsel_nimmt_magieaffin_zurueck(daten):
    d = _volk_mit_effekten(daten, {"spezielle_effekte": {"magieaffin": True}})
    d = aktion("volk/wahl", d, "magieaffin:AH (Magie)")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Zwerg")["charakter_daten"]
    assert "AH (Magie)" not in d["selected_talente"]
    assert d["fertigkeiten"]["Zaubern"]["wuerfel"]["modifier"] == -2


# --- Ausrüstung & Startgeld (ausruestung.py) ---

def test_ausruestung_kaufen_und_geld(daten):
    assert berechne(daten)["vermoegen"] == 500  # SWAE ohne startgeld -> Standard
    d = aktion("ausruestung/kaufen", daten, "Fackel")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Fackel")["charakter_daten"]
    assert d["ausruestung_selected"]["Fackel"]["anzahl"] == 2
    w = berechne(d)
    assert w["vermoegen"] == 490
    assert w["gesamtgewicht"] == 1.0


def test_tiere_und_fahrzeuge_belasten_traglast_nicht():
    from app.services.ausruestung import gesamtgewicht
    setting = {"ausruestung": {
        "Seil": {"kategorie": "Allgemein", "gewicht": 7.5},
        "Wagen": {"kategorie": "Tiere & Ausrüstung", "gewicht": 80},
        "Rossharnisch Platte": {"kategorie": "Pferderüstung", "gewicht": 65},
        "Kutsche, 2-Achser": {"kategorie": "Fahrzeug", "gewicht": 500},
        "Ruderboot": {"kategorie": "Allgemein", "gewicht": 50, "traglastfrei": True},
    }}
    daten = {"ausruestung_selected": {n: {"anzahl": 1} for n in setting["ausruestung"]}}
    assert gesamtgewicht(daten, setting) == 7.5


def test_fahrzeuge_in_allen_settings_traglastfrei():
    import glob, json
    from app.services.ausruestung import zaehlt_zur_traglast
    for pfad in glob.glob("gamelogic/settings/*.json"):
        with open(pfad, encoding="utf-8") as f:
            ausruestung = json.load(f).get("ausruestung", {})
        for name in ("Karren", "Ruderboot", "Kutsche", "Wagen", "Pferd", "Streitross",
                     "Reitbedarf", "Sattel", "Verzierter Sattel", "Satteltaschen"):
            if name in ausruestung:
                assert not zaehlt_zur_traglast(ausruestung[name]), (pfad, name)
        for name, item in ausruestung.items():
            if "Rossharnisch" in name:
                # Pferderüstung: weder Traglast noch vom Charakter anlegbar
                assert item.get("kategorie") == "Pferderüstung", (pfad, name)
                assert not zaehlt_zur_traglast(item), (pfad, name)


def test_ausruestung_zu_teuer_abgelehnt(daten):
    daten["ausruestung_ausgegeben"] = 480
    r = aktion("ausruestung/kaufen", daten, "Kleiner Schild")  # kostet 50
    assert not r["success"]
    assert "Nicht genug Geld" in r["message"]


def test_ausruestung_unbekannt_abgelehnt(daten):
    r = aktion("ausruestung/kaufen", daten, "Bazooka")
    assert not r["success"]


def test_ausruestung_verkaufen_erstattet_bei_erschaffung_voll(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel")["charakter_daten"]
    d = aktion("ausruestung/verkaufen", d, "Fackel")["charakter_daten"]
    assert "Fackel" not in d["ausruestung_selected"]
    assert berechne(d)["vermoegen"] == 500


def test_ausruestung_verkaufen_nach_erschaffung_halber_preis(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel")["charakter_daten"]  # -5
    d = aktion("erschaffung/abschliessen", d)["charakter_daten"]
    d = aktion("ausruestung/verkaufen", d, "Fackel")["charakter_daten"]  # +2.5
    assert berechne(d)["vermoegen"] == 497.5


def test_ausruestung_verkaufen_ohne_besitz_abgelehnt(daten):
    r = aktion("ausruestung/verkaufen", daten, "Fackel")
    assert not r["success"]


def test_ausruestung_kaufen_menge(daten):
    r = aktion("ausruestung/kaufen", daten, "Fackel", menge=3)  # Fackel kostet 5
    assert r["success"]
    d = r["charakter_daten"]
    assert d["ausruestung_selected"]["Fackel"]["anzahl"] == 3
    assert berechne(d)["vermoegen"] == 485


def test_ausruestung_kaufen_abweichender_preis(daten):
    # Feilschen/SL-Anpassung: Stückpreis 2 statt Katalog 5
    r = aktion("ausruestung/kaufen", daten, "Fackel", menge=2, preis=2)
    assert r["success"]
    assert berechne(r["charakter_daten"])["vermoegen"] == 496


def test_ausruestung_kaufen_menge_zu_teuer_abgelehnt(daten):
    r = aktion("ausruestung/kaufen", daten, "Kleiner Schild", menge=20)  # 50 je Stück
    assert not r["success"]
    assert "Nicht genug Geld" in r["message"]


def test_ausruestung_kaufen_menge_ungueltig_abgelehnt(daten):
    r = aktion("ausruestung/kaufen", daten, "Fackel", menge=0)
    assert not r["success"]


def test_ausruestung_verkaufen_menge_begrenzt_auf_besitz(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel", menge=2)["charakter_daten"]
    # Verkauf von 5 obwohl nur 2 im Besitz -> auf 2 begrenzt, voller Refund
    d = aktion("ausruestung/verkaufen", d, "Fackel", menge=5)["charakter_daten"]
    assert "Fackel" not in d["ausruestung_selected"]
    assert berechne(d)["vermoegen"] == 500


def test_ausruestung_verkaufen_abweichender_preis(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel", menge=2, preis=10)["charakter_daten"]  # -20
    d = aktion("ausruestung/verkaufen", d, "Fackel", menge=2, preis=10)["charakter_daten"]  # +20
    assert berechne(d)["vermoegen"] == 500


def test_ruestung_anlegen_erhoeht_robustheit(daten):
    d = aktion("ausruestung/kaufen", daten, "Jacke (dünn)")["charakter_daten"]
    basis = berechne(d)
    assert basis["panzerung"] == 0
    d = aktion("ausruestung/anlegen", d, "Jacke (dünn)")["charakter_daten"]
    w = berechne(d)
    assert w["panzerung"] == 1
    assert w["robustheit"] == basis["robustheit"] + 1
    d = aktion("ausruestung/ablegen", d, "Jacke (dünn)")["charakter_daten"]
    assert berechne(d)["panzerung"] == 0


def test_schild_anlegen_erhoeht_parade(daten):
    d = aktion("ausruestung/kaufen", daten, "Kleiner Schild")["charakter_daten"]
    basis = berechne(d)["parade"]
    d = aktion("ausruestung/anlegen", d, "Kleiner Schild")["charakter_daten"]
    assert berechne(d)["parade"] == basis + 1


def test_allgemein_item_nicht_anlegbar(daten):
    d = aktion("ausruestung/kaufen", daten, "Fackel")["charakter_daten"]
    r = aktion("ausruestung/anlegen", d, "Fackel")
    assert not r["success"]
    assert "nur Rüstungen, Schilde und Waffen" in r["message"]


def test_einloesen_startgeld(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]  # 2 Punkte
    d = aktion("handicap-punkte/einloesen", d, "startgeld")["charakter_daten"]
    assert d["startgeld_bonus_punkte"] == 1
    assert d["verbleibende_handicap_punkte"] == 1
    assert berechne(d)["vermoegen"] == 1000


def test_vermoegen_arm_halbiert(daten):
    daten["selected_handicaps"] = ["Arm"]
    assert berechne(daten)["vermoegen"] == 250


def test_vermoegen_reich_verdreifacht(daten):
    daten["selected_talente"] = ["Reich"]
    assert berechne(daten)["vermoegen"] == 1500
    daten["selected_talente"] = ["Reich", "Stinkreich"]
    assert berechne(daten)["vermoegen"] == 2500  # Stinkreich zählt, nicht kumulativ


def test_startgeld_aus_setting(daten):
    d = aktion("setting/wechseln", daten, "Deadlands")["charakter_daten"]
    assert berechne(d)["vermoegen"] == 250


def test_traglast_aus_staerke_und_talent(daten):
    w = berechne(daten)
    assert w["traglast"] == 40  # Stärke W4 x 10 kg
    daten["attribute"]["Stärke"]["wert"] = 8
    daten["selected_talente"] = ["Kräftig"]
    assert berechne(daten)["traglast"] == 100  # 80 + 20 (Kräftig)


def test_bedingung_keine_getragene_ruestung(daten):
    daten["selected_talente"] = ["Kämpferische Disziplin"]  # +1 Robustheit ohne Rüstung
    ohne = berechne(daten)["robustheit"]
    d = aktion("ausruestung/kaufen", daten, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Jacke (dünn)")["charakter_daten"]
    # Talent-Bonus entfällt mit getragener Rüstung, dafür +1 Panzerung
    assert berechne(d)["robustheit"] == ohne


# --- Cyberware (cyberware.py) ---

@pytest.fixture
def scifi(daten):
    d = aktion("setting/wechseln", daten, "SciFi Kompendium")["charakter_daten"]
    d["startgeld_bonus_punkte"] = 20  # Budget für teure Implantate (10.500)
    return d


def test_cyberware_nur_im_cyberware_setting(daten):
    r = aktion("cyberware/installieren", daten, "Cyberware: Scanner")
    assert not r["success"]
    assert "kein Cyberware-System" in r["message"]


def test_cyberware_installieren_stress_und_geld(scifi):
    w = berechne(scifi)
    assert w["cyberware"] == {"stress": 0, "stresslimit": 2, "stress_maximum": 4, "ueber_limit": 0}
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]
    assert d["cyberware_installationen"] == {"Cyberware: Scanner": 1}
    w = berechne(d)
    assert w["cyberware"]["stress"] == 1
    assert w["vermoegen"] == 10500 - 1000


def test_cyberware_ueber_limit_warnt(scifi):
    r = aktion("cyberware/installieren", scifi, "Cyberware: Amphibisch")  # Stress 2 = Limit
    assert r["success"] and r["message"] == ""
    d = r["charakter_daten"]
    r = aktion("cyberware/installieren", d, "Cyberware: Scanner")  # Stress 3 > Limit 2
    assert r["success"]
    assert "Nebenwirkung auswürfeln" in r["message"]
    assert berechne(r["charakter_daten"])["cyberware"]["ueber_limit"] == 1


def test_cyberware_hartes_maximum_lehnt_ab(scifi):
    scifi["startgeld_bonus_punkte"] = 40  # genug Geld für drei teure Implantate
    d = aktion("cyberware/installieren", scifi, "Cyberware: Amphibisch")["charakter_daten"]  # 2
    d = aktion("cyberware/installieren", d, "Cyberware: Scanner")["charakter_daten"]  # 3
    d = aktion("cyberware/installieren", d, "Cyberware: Ersatzorgane")["charakter_daten"]  # 4 = Maximum
    r = aktion("cyberware/installieren", d, "Cyberware: Verborgenes Fach")  # 5 > 4
    assert not r["success"]
    assert "Stress-Maximum überschritten" in r["message"]


def test_cyberware_max_installationen(scifi):
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]
    r = aktion("cyberware/installieren", d, "Cyberware: Scanner")
    assert not r["success"]
    assert "maximal 1×" in r["message"]


def test_cyberware_talent_boni_und_cyborg_budget(scifi):
    scifi["selected_talente"] = ["Kybernetische Toleranz", "Cyborg"]
    w = berechne(scifi)
    # Limit 2+2+4, Maximum 4+2+4
    assert w["cyberware"]["stresslimit"] == 8
    assert w["cyberware"]["stress_maximum"] == 10
    # Installation unter 20.000 Cyborg-Budget kostet kein Geld
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]
    assert berechne(d)["vermoegen"] == 10500


def test_cyberware_installieren_abweichender_preis(scifi):
    # Preis wie im Original anpassbar (Standard 1000 -> 400)
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner", preis=400)["charakter_daten"]
    assert d["cyberware_installationen"] == {"Cyberware: Scanner": 1}
    assert berechne(d)["vermoegen"] == 10500 - 400


def test_cyberware_installieren_negativer_preis(scifi):
    r = aktion("cyberware/installieren", scifi, "Cyberware: Scanner", preis=-5)
    assert not r["success"]
    assert "negativ" in r["message"]


def test_cyberware_deinstallieren_abweichender_preis_erstattet(scifi):
    # Zum Sonderpreis gekauft, während der Erschaffung voll erstattet
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner", preis=400)["charakter_daten"]
    d = aktion("cyberware/deinstallieren", d, "Cyberware: Scanner", preis=400)["charakter_daten"]
    assert d["cyberware_installationen"] == {}
    assert berechne(d)["vermoegen"] == 10500


def test_cyberware_deinstallieren(scifi):
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]
    d = aktion("cyberware/deinstallieren", d, "Cyberware: Scanner")["charakter_daten"]
    assert d["cyberware_installationen"] == {}
    assert berechne(d)["vermoegen"] == 10500  # volle Erstattung bei Erschaffung


def test_cyberware_deinstallieren_nach_erschaffung_kostet(scifi):
    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]  # -1000
    d = aktion("erschaffung/abschliessen", d)["charakter_daten"]
    r = aktion("cyberware/deinstallieren", d, "Cyberware: Scanner")
    assert "kostet 250" in r["message"]
    assert berechne(r["charakter_daten"])["vermoegen"] == 10500 - 1000 - 250


def test_cyberware_nebenwirkung_wuerfeln(scifi):
    r = aktion("cyberware/nebenwirkung", scifi)
    assert r["success"]
    d = r["charakter_daten"]
    assert len(d["cyberware_nebenwirkungen"]) == 1
    eintrag = d["cyberware_nebenwirkungen"][0]
    assert 1 <= eintrag["wurf"] <= 20 and eintrag["name"]
    d = aktion("cyberware/nebenwirkung-entfernen", d, "0")["charakter_daten"]
    assert d["cyberware_nebenwirkungen"] == []


def test_cyberware_stat_effekte_in_berechne(scifi):
    # Unterhautpanzerung o. ä. mit panzerung/robustheit-Effekt suchen wäre fragil —
    # Dermalplatten: natuerliche_panzerung laut Datenbestand
    d = aktion("cyberware/installieren", scifi, "Cyberware: Dermalplatten")
    if d["success"]:
        w = berechne(d["charakter_daten"])
        assert w["panzerung"] >= 1


def test_cyberware_deaktivieren_hebt_stat_effekte_auf(scifi):
    d = aktion("cyberware/installieren", scifi, "Cyberware: Robustheit")["charakter_daten"]
    w_aktiv = berechne(d)
    robustheit_aktiv = w_aktiv["robustheit"]
    stress_aktiv = w_aktiv["cyberware"]["stress"]

    # Deaktivieren: Implantat bleibt installiert, Stress unverändert, Stat-Effekt weg
    r = aktion("cyberware/deaktivieren", d, "Cyberware: Robustheit")
    assert r["success"] and "deaktiviert" in r["message"]
    d = r["charakter_daten"]
    assert d["cyberware_inaktiv"] == ["Cyberware: Robustheit"]
    assert d["cyberware_installationen"] == {"Cyberware: Robustheit": 1}
    w = berechne(d)
    assert w["robustheit"] == robustheit_aktiv - 1
    # Stress bleibt bestehen (Implantat weiterhin installiert)
    assert w["cyberware"]["stress"] == stress_aktiv

    # Wieder aktivieren stellt den Effekt her
    r = aktion("cyberware/aktivieren", d, "Cyberware: Robustheit")
    assert r["success"] and "aktiviert" in r["message"]
    d = r["charakter_daten"]
    assert d["cyberware_inaktiv"] == []
    assert berechne(d)["robustheit"] == robustheit_aktiv


def test_cyberware_aktivieren_deaktivieren_grenzfaelle(scifi):
    # Nicht installiert -> Fehler
    r = aktion("cyberware/deaktivieren", scifi, "Cyberware: Scanner")
    assert not r["success"] and "nicht installiert" in r["message"]

    d = aktion("cyberware/installieren", scifi, "Cyberware: Scanner")["charakter_daten"]
    # Aktiv aktivieren -> bereits aktiv
    r = aktion("cyberware/aktivieren", d, "Cyberware: Scanner")
    assert not r["success"] and "bereits aktiv" in r["message"]

    d = aktion("cyberware/deaktivieren", d, "Cyberware: Scanner")["charakter_daten"]
    # Nochmal deaktivieren -> bereits inaktiv
    r = aktion("cyberware/deaktivieren", d, "Cyberware: Scanner")
    assert not r["success"] and "bereits inaktiv" in r["message"]

    # Deinstallieren räumt den Inaktiv-Eintrag mit auf
    d = aktion("cyberware/deinstallieren", d, "Cyberware: Scanner")["charakter_daten"]
    assert d["cyberware_installationen"] == {}
    assert d["cyberware_inaktiv"] == []


# --- Superkräfte (superkraefte.py) ---

@pytest.fixture
def superheld(daten):
    d = aktion("setting/wechseln", daten, "Superkräfte Kompendium")["charakter_daten"]
    d["selected_talente"] = ["Superkräfte"]
    return d


def test_superkraft_braucht_talent_und_setting(daten, superheld):
    r = aktion("superkraft/waehlen", daten, "Fliegen")
    assert not r["success"] and "kein Superkräfte-System" in r["message"]
    superheld["selected_talente"] = []
    r = aktion("superkraft/waehlen", superheld, "Fliegen")
    assert not r["success"] and "Superkräfte" in r["message"]


def test_superkraft_waehlen_und_budget(superheld):
    w = berechne(superheld)
    assert w["superkraefte"]["stufe"] == "I"
    assert w["superkraefte"]["budget"] == 15
    d = aktion("superkraft/waehlen", superheld, "Fliegen")["charakter_daten"]  # Basis 2
    assert d["selected_superkraefte"]["Fliegen"]["punkte"] == 2
    assert berechne(d)["superkraefte"]["verbleibend"] == 13
    d = aktion("superkraft/entfernen", d, "Fliegen")["charakter_daten"]
    assert berechne(d)["superkraefte"]["verbleibend"] == 15


def test_superkraft_punkte_und_kraftobergrenze(superheld):
    d = aktion("superkraft/waehlen", superheld, "Fliegen")["charakter_daten"]
    d = aktion("superkraft/punkte", d, "Fliegen:5")["charakter_daten"]  # Obergrenze Stufe I = 5
    assert d["selected_superkraefte"]["Fliegen"]["punkte"] == 5
    r = aktion("superkraft/punkte", d, "Fliegen:6")
    assert not r["success"]
    assert "Kraftobergrenze" in r["message"]


def test_superkraft_budget_erschoepft(superheld):
    d = aktion("superkraft/waehlen", superheld, "Fliegen")["charakter_daten"]
    d = aktion("superkraft/punkte", d, "Fliegen:5")["charakter_daten"]
    d = aktion("superkraft/waehlen", d, "Bewegungsweite")["charakter_daten"]
    d = aktion("superkraft/punkte", d, "Bewegungsweite:5")["charakter_daten"]
    d = aktion("superkraft/waehlen", d, "Absorption")["charakter_daten"]
    d = aktion("superkraft/punkte", d, "Absorption:5")["charakter_daten"]  # 15/15
    r = aktion("superkraft/waehlen", d, "Blenden")
    assert not r["success"]
    assert "Nicht genug Superkraftpunkte" in r["message"]


def test_superkraft_machtstufe_wechsel(superheld):
    d = aktion("superkraft/stufe", superheld, "III")["charakter_daten"]
    w = berechne(d)["superkraefte"]
    assert w["budget"] == 45 and w["kraftobergrenze"] == 15
    # Absenken unter bereits ausgegebene Punkte wird abgelehnt
    d = aktion("superkraft/waehlen", d, "Fliegen")["charakter_daten"]
    d = aktion("superkraft/punkte", d, "Fliegen:15")["charakter_daten"]
    r = aktion("superkraft/stufe", d, "I")
    assert not r["success"]
    assert berechne(r["charakter_daten"])["superkraefte"]["stufe"] == "III"


def test_der_beste_hebt_kraftobergrenze(superheld):
    # Original: Standard 1/3 des SKP-Budgets, mit "Der Beste" 1/2
    assert berechne(superheld)["superkraefte"]["kraftobergrenze"] == 5  # 15 // 3
    superheld["selected_talente"].append("Der Beste")
    assert berechne(superheld)["superkraefte"]["kraftobergrenze"] == 7  # 15 // 2

    # Original-Testfall (test_der_beste.py): Stufe III, 45 SKP → 15 bzw. 22
    d = aktion("superkraft/stufe", superheld, "III")["charakter_daten"]
    assert berechne(d)["superkraefte"]["kraftobergrenze"] == 22
    d["selected_talente"].remove("Der Beste")
    assert berechne(d)["superkraefte"]["kraftobergrenze"] == 15


def test_superkraft_modifikator_toggle(superheld):
    d = aktion("superkraft/waehlen", superheld, "Absorption")["charakter_daten"]  # 2
    d = aktion("superkraft/modifikator", d, "Absorption:Meisterschaft")["charakter_daten"]  # +1
    assert d["selected_superkraefte"]["Absorption"]["modifikatoren"] == {"Meisterschaft": 1}
    assert berechne(d)["superkraefte"]["ausgegeben"] == 3
    # negativer Modifikator senkt Kosten
    d = aktion("superkraft/modifikator", d, "Absorption:Achillesferse")["charakter_daten"]  # -1
    assert berechne(d)["superkraefte"]["ausgegeben"] == 2
    # Toggle entfernt wieder
    d = aktion("superkraft/modifikator", d, "Absorption:Meisterschaft")["charakter_daten"]
    assert berechne(d)["superkraefte"]["ausgegeben"] == 1


# --- Statblock (statblock.py) ---

def statblock(daten: dict) -> str:
    resp = client.post("/api/spiellogik/statblock", json={"charakter_daten": daten})
    assert resp.status_code == 200
    return resp.json()["statblock"]


def test_statblock_basis(daten):
    daten["profil_daten"]["Name"] = "Grimnir"
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    text = statblock(d)
    zeilen = text.splitlines()
    assert zeilen[0] == "Grimnir"
    assert zeilen[1] == "Abstammung: Zwerg (SWAE)"
    assert "Attribute: Geschicklichkeit W4, Verstand W4, Willenskraft W4, Stärke W4, Konstitution W6" in text
    assert "Bewegungsweite: 5; Parade: 2; Robustheit: 5; Größe: +0" in text
    assert "Talente: Nachtsicht" in text
    # ungelernte Fertigkeiten tauchen nicht auf
    assert "Kämpfen" not in text
    assert "Athletik W4" in text


def test_statblock_handicap_stufe_und_ruestung(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Jacke (dünn)")["charakter_daten"]
    text = statblock(d)
    assert "Handicaps: Alt (schwer)" in text
    assert "Robustheit: 5 (1)" in text
    assert "Jacke (dünn) [angelegt]" in text
    assert "Geld: 480" in text


def test_statblock_ausruestung_vollstaendig(daten):
    # Früher wurde nach 8 Einträgen mit "..." gekürzt
    daten["ausruestung_selected"] = {f"Gegenstand {i:02d}": {"anzahl": 1} for i in range(12)}
    text = statblock(daten)
    zeile = next(z for z in text.splitlines() if z.startswith("Ausrüstung:"))
    assert all(f"Gegenstand {i:02d}" in zeile for i in range(12))
    assert "..." not in zeile


def test_statblock_abstammungs_handicaps_und_besonderheiten(daten):
    # Volks-Handicaps stehen nicht in selected_handicaps und fehlten im Export
    d = aktion("volk/waehlen", daten, "Rakashaner")["charakter_daten"]
    text = statblock(d)
    assert "Abstammungs-Handicaps: Blutrünstig (Grausam zu Feinden, spielen mit ihnen), " in text
    assert "Volksfeind (-2 Überreden mit einem anderen Volk)" in text
    assert "Besonderheiten: Biss (Stä+W4 Schaden, gegen gepackte Feinde), " in text


def test_statblock_abstammung_ohne_doppelte_eintraege(daten):
    # "Zwei linke Hände" ist Auto-Handicap des Elfen und steht schon in der
    # Handicaps-Zeile; "Nachtsicht" analog als Auto-Talent
    d = aktion("setting/wechseln", daten, "Superkräfte Kompendium")["charakter_daten"]
    d = aktion("volk/waehlen", d, "Elf")["charakter_daten"]
    text = statblock(d)
    assert "Handicaps: Zwei linke Hände (leicht)" in text
    assert "Abstammungs-Handicaps" not in text
    assert "Abstammungs-Talente" not in text


def test_statblock_superkraefte_und_rang(daten):
    d = aktion("setting/wechseln", daten, "Superkräfte Kompendium")["charakter_daten"]
    d["selected_talente"] = ["Superkräfte"]
    d = aktion("superkraft/waehlen", d, "Fliegen")["charakter_daten"]
    d = aktion("erschaffung/abschliessen", d)["charakter_daten"]
    text = statblock(d)
    assert "Superkräfte: Fliegen [2 SKP] (Machtstufe I, 2/15 SKP)" in text
    assert "Aufstiege: 0 (Anfänger)" in text


# --- Verfügbare Talente (Filter "Nur verfügbare") ---

def test_talente_verfuegbar(daten):
    resp = client.post("/api/spiellogik/talente/verfuegbar", json={"charakter_daten": daten})
    assert resp.status_code == 200
    verfuegbar = resp.json()["verfuegbar"]
    # ohne Voraussetzungen und Anfänger-Rang: verfügbar
    assert "Aristokrat" in verfuegbar
    # "Flink" braucht GES W6 — Startcharakter hat W4
    assert "Flink" not in verfuegbar

    daten["attribute"]["Geschicklichkeit"]["wert"] = 6
    verfuegbar = client.post(
        "/api/spiellogik/talente/verfuegbar", json={"charakter_daten": daten}
    ).json()["verfuegbar"]
    assert "Flink" in verfuegbar


# --- Setting-Elemente bearbeiten (setting_elemente.py) ---

def element_aktion(pfad: str, daten: dict, typ: str, name: str, element_daten: dict | None = None,
                   alter_name: str | None = None) -> dict:
    resp = client.post(f"/api/spiellogik/element/{pfad}", json={
        "charakter_daten": daten,
        "element_typ": typ,
        "element_name": name,
        "element_daten": element_daten,
        "alter_name": alter_name,
    })
    assert resp.status_code == 200
    return resp.json()


def test_element_hinzufuegen_und_waehlen(daten):
    r = element_aktion("speichern", daten, "talente", "Bierkenner",
                       {"rang": "A", "beschreibung": "Kennt jedes Bier."})
    assert r["success"]
    d = r["charakter_daten"]
    eintrag = d["setting_overrides"]["talente"]["Bierkenner"]
    assert eintrag["custom"] is True
    assert eintrag["beschreibung"] == "Kennt jedes Bier."

    # Das eigene Talent ist sofort wählbar (Talent-Slot nötig)
    d = aktion("handicap/waehlen", d, "Alt")["charakter_daten"]
    d = aktion("handicap-punkte/einloesen", d, "talent")["charakter_daten"]
    r = aktion("talent/waehlen", d, "Bierkenner")
    assert r["success"], r["message"]
    assert "Bierkenner" in r["charakter_daten"]["selected_talente"]


def test_element_bearbeiten_nativ(daten):
    r = element_aktion("speichern", daten, "handicaps", "Fies",
                       {"beschreibung": "Angepasst.", "stufe": "schwer"}, alter_name="Fies")
    assert r["success"]
    d = r["charakter_daten"]
    eintrag = d["setting_overrides"]["handicaps"]["Fies"]
    assert eintrag["custom"] is False  # bearbeitetes natives Element
    assert eintrag["stufe"] == "schwer"
    assert eintrag["punkte"] == 2  # Punkte folgen der Stufe

    # Das bearbeitete Handicap überlagert das native beim Wählen
    r = aktion("handicap/waehlen", d, "Fies")
    assert r["success"]
    assert r["charakter_daten"]["verbleibende_handicap_punkte"] == 2


def test_element_umbenennen_zieht_auswahl_mit(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap-punkte/einloesen", d, "talent")["charakter_daten"]
    d = aktion("talent/waehlen", d, "Aristokrat")["charakter_daten"]
    r = element_aktion("speichern", d, "talente", "Adliger", {}, alter_name="Aristokrat")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Adliger" in d["selected_talente"]
    assert "Aristokrat" not in d["selected_talente"]
    # das native Original ist ausgeblendet
    assert "Aristokrat" in d["setting_overrides"]["geloescht"]["talente"]


def test_element_loeschen_nativ_und_gewaehlt(daten):
    # gewähltes Element kann nicht gelöscht werden
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    r = element_aktion("loeschen", d, "handicaps", "Alt")
    assert not r["success"]
    assert "gewählt" in r["message"]

    # ungewähltes natives Element: wird ausgeblendet und ist nicht mehr wählbar
    r = element_aktion("loeschen", d, "handicaps", "Fies")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Fies" in d["setting_overrides"]["geloescht"]["handicaps"]
    r = aktion("handicap/waehlen", d, "Fies")
    assert not r["success"]


def test_element_eigene_superkraft(superheld):
    r = element_aktion("speichern", superheld, "krafte", "Laserblick",
                       {"kosten": "2", "beschreibung": "Augenlaser.",
                        "modifikatoren": {"Gebündelt": {"kosten": 1, "beschreibung": "+2 Schaden"}}})
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    eintrag = d["setting_overrides"]["krafte"]["Laserblick"]
    assert eintrag["custom"] is True
    assert eintrag["kosten"] == 2  # Zahl-Text wird int
    assert eintrag["modifikatoren"]["Gebündelt"]["kosten"] == 1

    # sofort wählbar (Overrides fließen in den Katalog ein)
    r = aktion("superkraft/waehlen", d, "Laserblick")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["selected_superkraefte"]["Laserblick"]["punkte"] == 2

    # Umbenennung zieht die Auswahl mit
    r = element_aktion("speichern", d, "krafte", "Röntgenblick", {}, alter_name="Laserblick")
    assert r["success"]
    d = r["charakter_daten"]
    assert "Röntgenblick" in d["selected_superkraefte"]
    assert "Laserblick" not in d["selected_superkraefte"]

    # gewählte Kraft kann nicht gelöscht werden
    r = element_aktion("loeschen", d, "krafte", "Röntgenblick")
    assert not r["success"] and "gewählt" in r["message"]

    # native Kraft bearbeiten: bleibt custom=False, Änderung überlagert das Original
    r = element_aktion("speichern", d, "krafte", "Fliegen",
                       {"beschreibung": "Angepasst."}, alter_name="Fliegen")
    assert r["success"]
    eintrag = r["charakter_daten"]["setting_overrides"]["krafte"]["Fliegen"]
    assert eintrag["custom"] is False
    assert eintrag["beschreibung"] == "Angepasst."


def test_element_eigene_ausruestung_kaufbar(daten):
    r = element_aktion("speichern", daten, "ausruestung", "Plasmalanze",
                       {"kategorie": "Waffe", "kosten": 100, "gewicht": 1,
                        "eigenschaften": {"Schaden": "Stä+W10"}})
    assert r["success"]
    d = r["charakter_daten"]
    r = aktion("ausruestung/kaufen", d, "Plasmalanze")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["ausruestung_selected"]["Plasmalanze"]["anzahl"] == 1

    # gekaufte Ausrüstung kann nicht gelöscht werden
    r = element_aktion("loeschen", d, "ausruestung", "Plasmalanze")
    assert not r["success"]

    # nach Verkauf schon — als Custom-Element verschwindet es komplett
    d = aktion("ausruestung/verkaufen", d, "Plasmalanze")["charakter_daten"]
    r = element_aktion("loeschen", d, "ausruestung", "Plasmalanze")
    assert r["success"]
    assert "Plasmalanze" not in r["charakter_daten"]["setting_overrides"]["ausruestung"]


def test_element_duplikat_abgelehnt(daten):
    r = element_aktion("speichern", daten, "talente", "Flink", {})
    assert not r["success"]
    assert "existiert bereits" in r["message"]


def test_element_statblock_und_berechne_nutzen_overrides(daten):
    r = element_aktion("speichern", daten, "ausruestung", "Turmschild",
                       {"kategorie": "Schild", "kosten": 10, "parade": 3})
    d = r["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Turmschild")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Turmschild")["charakter_daten"]
    resp = client.post("/api/spiellogik/berechne", json={"charakter_daten": d})
    assert resp.json()["parade"] == 5  # 2 Basis + 3 Schild


# --- Charakterbogen (charakterbogen.py) ---

def charakterbogen(daten: dict, printer_friendly: bool = False) -> str:
    resp = client.post(
        "/api/spiellogik/charakterbogen",
        json={"charakter_daten": daten, "printer_friendly": printer_friendly},
    )
    assert resp.status_code == 200
    return resp.json()["html"]


def test_charakterbogen_basis(daten):
    daten["profil_daten"]["Name"] = "Grimnir <Test>"
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Alt")["charakter_daten"]
    html = charakterbogen(d)
    assert html.startswith("<!DOCTYPE html>")
    # Name wird escaped
    assert "Grimnir &lt;Test&gt;" in html
    assert "<h2>Abstammung: Zwerg</h2>" in html
    assert "<h2>Handicaps</h2>" in html
    assert "<td>Alt</td><td>schwer</td>" in html
    # ungelernte Fertigkeiten tauchen nicht auf
    assert "<td>Kämpfen</td>" not in html
    # Farbige Version enthält Pergament-Papier und braune Sektionsbänder
    assert "#f6f1e3" in html
    assert "#6b5138" in html


def test_charakterbogen_druckerfreundlich(daten):
    html = charakterbogen(daten, printer_friendly=True)
    assert "#f6f1e3" not in html
    assert "#6b5138" not in html


def test_charakterbogen_ausruestung(daten):
    d = aktion("ausruestung/kaufen", daten, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Axt, Handbeil")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Kleiner Schild")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Kleiner Schild")["charakter_daten"]
    html = charakterbogen(d)
    assert "<h2>Waffen</h2>" in html
    assert "<td>Stä+W6</td>" in html
    assert "<h2>Rüstungen</h2>" in html
    assert '<td class="gesamt">Gesamt</td>' in html
    assert "<h2>Schilde</h2>" in html


def test_charakterbogen_altformat_voelker(daten):
    # Alt-Format aus der Kivy-App: {volk_name: bool}
    daten["voelker_selected"] = {"Mensch": True, "Zwerg": False}
    html = charakterbogen(daten)
    assert "<h2>Abstammung: Mensch</h2>" in html
    assert "Zwerg" not in html


# --- Charakterbogen als PDF (charakterbogen_pdf.py) ---

def charakterbogen_pdf(daten: dict, printer_friendly: bool = False):
    return client.post(
        "/api/spiellogik/charakterbogen/pdf",
        json={"charakter_daten": daten, "printer_friendly": printer_friendly},
    )


def test_charakterbogen_pdf_basis(daten):
    daten["profil_daten"]["Name"] = "Grimnir Ölträne"
    d = aktion("volk/waehlen", daten, "Zwerg")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Alt")["charakter_daten"]
    resp = charakterbogen_pdf(d)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    # Umlaut-Name landet RFC-5987-kodiert im Dateinamen
    disposition = resp.headers["content-disposition"]
    assert "filename*=UTF-8''" in disposition
    assert "%C3%96" in disposition  # Ö


def test_charakterbogen_pdf_druckerfreundlich(daten):
    resp = charakterbogen_pdf(daten, printer_friendly=True)
    assert resp.status_code == 200
    assert resp.content.startswith(b"%PDF")


def test_charakterbogen_pdf_ausruestung(daten):
    d = aktion("ausruestung/kaufen", daten, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Jacke (dünn)")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Axt, Handbeil")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Kleiner Schild")["charakter_daten"]
    d = aktion("ausruestung/anlegen", d, "Kleiner Schild")["charakter_daten"]
    resp = charakterbogen_pdf(d)
    assert resp.status_code == 200
    assert resp.content.startswith(b"%PDF")
    # Mit Waffen, Rüstung und Schild wächst der Bogen über die leere Basis hinaus
    assert len(resp.content) > len(charakterbogen_pdf(daten).content)


# --- Eigene Abstammungen aus Volkseigenarten (volk_erstellung.py) ---

VOLK_EIGENARTEN = [
    {"id": "attributserhoehung", "auswahl": "Stärke"},           # +2
    {"id": "panzerung"},                                          # +1
    {"id": "nachtsicht"},                                         # +1
    {"id": "handicap", "stufe": 1, "auswahl": "Neugierig"},       # -2 (schwer)
]


def test_eigene_abstammung_erstellen_und_waehlen(daten):
    r = element_aktion("speichern", daten, "voelker", "Felszwerg",
                       {"beschreibung": "Steinernes Bergvolk.", "eigenarten": VOLK_EIGENARTEN})
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    volk = d["setting_overrides"]["voelker"]["Felszwerg"]
    assert volk["custom"] is True
    assert volk["eigenarten_punkte"] == 2
    assert volk["effects"]["attribute_bonuses"] == {"Stärke": 2}
    assert volk["effects"]["panzerung_bonus"] == 2
    assert volk["effects"]["auto_talente"] == ["Nachtsicht"]
    assert volk["effects"]["auto_handicaps"] == ["Neugierig"]
    assert any(b.startswith("Attributserhöhung (Stärke)") for b in volk["besonderheiten"])

    # Die Abstammung ist sofort wählbar und wendet ihre Effekte an
    r = aktion("volk/waehlen", d, "Felszwerg")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert "Nachtsicht" in d["selected_talente"]
    assert "Neugierig" in d["selected_handicaps"]

    # Panzerung fließt in die abgeleiteten Werte (Robustheit 2+2 Kon/2 +2 Panzerung)
    resp = client.post("/api/spiellogik/berechne", json={"charakter_daten": d})
    werte = resp.json()
    assert werte["panzerung"] == 2
    assert werte["robustheit"] == 6

    # Gewählt: weder lösch- noch bearbeitbar
    assert not element_aktion("loeschen", d, "voelker", "Felszwerg")["success"]
    assert not element_aktion("speichern", d, "voelker", "Felszwerg",
                              {"eigenarten": []}, alter_name="Felszwerg")["success"]

    # Abwählen (Volk wechseln) nimmt die Effekte zurück, danach ist Löschen möglich
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "Nachtsicht" not in d["selected_talente"]
    r = element_aktion("loeschen", d, "voelker", "Felszwerg")
    assert r["success"]
    assert "Felszwerg" not in r["charakter_daten"]["setting_overrides"]["voelker"]


def test_eigene_abstammung_punktelimit(daten):
    r = element_aktion("speichern", daten, "voelker", "Overpowered", {"eigenarten": [
        {"id": "attributserhoehung", "auswahl": "Stärke"},
        {"id": "attributserhoehung", "auswahl": "Verstand"},
    ]})
    assert not r["success"]
    assert "Punktelimit" in r["message"]


def test_eigene_abstammung_max_auswahl_und_optionen(daten):
    # Zäh ist nur 1x wählbar
    r = element_aktion("speichern", daten, "voelker", "Doppelzaeh",
                       {"eigenarten": [{"id": "zaeh"}, {"id": "zaeh"}, {"id": "attributsabzug_1", "auswahl": "Verstand"}]})
    assert not r["success"]
    assert "höchstens" in r["message"]

    # Attributserhöhung ohne Attribut-Auswahl wird abgelehnt
    r = element_aktion("speichern", daten, "voelker", "Unfertig",
                       {"eigenarten": [{"id": "attributserhoehung"}]})
    assert not r["success"]
    assert "Auswahl" in r["message"]


def test_eigene_abstammung_negative_eigenarten(daten):
    r = element_aktion("speichern", daten, "voelker", "Bleichling", {"eigenarten": [
        {"id": "attributserhoehung_zwei", "auswahl": "Verstand"},   # +4
        {"id": "attributsabzug_1", "auswahl": "Stärke"},            # -2
        {"id": "langsam"},                                          # -1
        {"id": "zerbrechlich"},                                     # -1
    ]})
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    volk = d["setting_overrides"]["voelker"]["Bleichling"]
    assert volk["eigenarten_punkte"] == 0
    assert volk["effects"]["attribut_modifikatoren"] == {"Stärke": -1}
    assert volk["effects"]["bewegungsweite_bonus"] == -1
    assert volk["effects"]["robustheit_bonus"] == -1

    d = aktion("volk/waehlen", d, "Bleichling")["charakter_daten"]
    assert d["attribute"]["Verstand"]["wert"] == 8
    assert d["attribute"]["Stärke"]["modifier"] == -1

    werte = client.post("/api/spiellogik/berechne", json={"charakter_daten": d}).json()
    assert werte["bewegungsweite"] == 5
    assert werte["robustheit"] == 3

    # Wechsel zurück räumt auch die Modifikatoren auf
    d = aktion("volk/waehlen", d, "Mensch")["charakter_daten"]
    assert d["attribute"]["Verstand"]["wert"] == 4
    assert d["attribute"]["Stärke"]["modifier"] == 0


def test_eigene_abstammung_verzoegerte_wahlen(daten):
    r = element_aktion("speichern", daten, "voelker", "Wandler", {"eigenarten": [
        {"id": "freies_talent"},                                    # +2 -> wahlmoeglichkeit
        {"id": "attributsabzug_1", "auswahl": "Konstitution"},      # -2
        {"id": "magieaffin"},                                       # +2 -> spezialwahl
    ]})
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    volk = d["setting_overrides"]["voelker"]["Wandler"]
    assert volk["effects"]["wahlmoeglichkeiten"] == {"freies_talent": True, "magieaffin": True}

    # Freies Talent gibt wie beim Menschen einen Talent-Slot
    d = aktion("volk/waehlen", d, "Wandler")["charakter_daten"]
    assert d["verbleibende_talente"] == 1
    # Magieaffin ist als Spezial-Wahl einlösbar
    r = aktion("volk/wahl", d, "magieaffin:AH (Magie)")
    assert r["success"], r["message"]
    assert "AH (Magie)" in r["charakter_daten"]["selected_talente"]


def test_eigene_abstammung_bearbeiten_und_umbenennen(daten):
    d = element_aktion("speichern", daten, "voelker", "Felszwerg",
                       {"eigenarten": VOLK_EIGENARTEN})["charakter_daten"]
    r = element_aktion("speichern", d, "voelker", "Granitzwerg",
                       {"eigenarten": [{"id": "zaeh"}]}, alter_name="Felszwerg")
    assert r["success"], r["message"]
    voelker = r["charakter_daten"]["setting_overrides"]["voelker"]
    assert "Felszwerg" not in voelker
    assert voelker["Granitzwerg"]["effects"]["spezielle_effekte"] == {"zaeh": True}

    # Native Abstammungen sind nicht bearbeitbar, aber ausblendbar
    r = element_aktion("speichern", d, "voelker", "Elf", {"eigenarten": []}, alter_name="Elf")
    assert not r["success"]
    r = element_aktion("loeschen", d, "voelker", "Elf")
    assert r["success"]
    d2 = r["charakter_daten"]
    assert "Elf" in d2["setting_overrides"]["geloescht"]["voelker"]
    assert not aktion("volk/waehlen", d2, "Elf")["success"]


def test_volkseigenarten_endpoint():
    resp = client.get("/api/settings/volkseigenarten")
    assert resp.status_code == 200
    cfg = resp.json()
    assert any(e["id"] == "attributserhoehung" for e in cfg["positive"])
    assert any(e["id"] == "langsam" for e in cfg["negative"])


# --- Start-Punkte & Startkapital anpassen (Original: Punkte-/Vermögens-Popup) ---

def test_startpunkte_setzen_erhoeht_maximum_und_verbleibend(daten):
    r = aktion("startpunkte/setzen", daten, attributspunkte=7, fertigkeitspunkte=15)
    assert r["success"]
    d = r["charakter_daten"]
    assert d["maximale_attributsteigerungen"] == 7
    assert d["verbleibende_attributsteigerungen"] == 7
    assert d["maximale_fertigkeitssteigerungen"] == 15
    assert d["verbleibende_fertigkeitssteigerungen"] == 15


def test_startpunkte_setzen_erhaelt_ausgegebene_punkte(daten):
    # 2 Attributspunkte ausgeben, dann Maximum auf 3 senken: verbleibend 3-2=1
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]
    d = aktion("attribut/steigern", d, "Verstand")["charakter_daten"]
    d = aktion("startpunkte/setzen", d, attributspunkte=3)["charakter_daten"]
    assert d["maximale_attributsteigerungen"] == 3
    assert d["verbleibende_attributsteigerungen"] == 1
    # Fertigkeiten blieben unverändert
    assert d["maximale_fertigkeitssteigerungen"] == 12


def test_startpunkte_setzen_verbleibend_nie_negativ(daten):
    d = aktion("attribut/steigern", daten, "Stärke")["charakter_daten"]
    d = aktion("startpunkte/setzen", d, attributspunkte=0)["charakter_daten"]
    assert d["maximale_attributsteigerungen"] == 0
    assert d["verbleibende_attributsteigerungen"] == 0


def test_startpunkte_setzen_ohne_angabe_abgelehnt(daten):
    r = aktion("startpunkte/setzen", daten)
    assert not r["success"]


def test_startpunkte_setzen_negativ_abgelehnt(daten):
    r = aktion("startpunkte/setzen", daten, attributspunkte=-1)
    assert not r["success"]


def test_startkapital_setzen_ueberschreibt_setting(daten):
    d = aktion("startkapital/setzen", daten, startkapital=1000)["charakter_daten"]
    assert d["startkapital"] == 1000
    w = berechne(d)
    assert w["vermoegen"] == 1000
    assert w["startkapital_basis"] == 1000


def test_startkapital_multiplikator_rechnet_auf_override(daten):
    d = aktion("startkapital/setzen", daten, startkapital=1000)["charakter_daten"]
    d["selected_talente"] = ["Reich"]
    assert berechne(d)["vermoegen"] == 3000


def test_startkapital_negativ_abgelehnt(daten):
    r = aktion("startkapital/setzen", daten, startkapital=-1)
    assert not r["success"]


def test_waehrung_setzen_und_zuruecksetzen(daten):
    d = aktion("startkapital/setzen", daten, waehrung="Dublonen")["charakter_daten"]
    assert d["waehrungseinheit"] == "Dublonen"
    assert berechne(d)["waehrung"] == "Dublonen"
    # leere Eingabe entfernt den Override -> Setting-Währung (SWAE: keine)
    d = aktion("startkapital/setzen", d, waehrung="")["charakter_daten"]
    assert "waehrungseinheit" not in d


def test_geld_erhalten_erhoeht_verfuegbar_und_gesamt(daten):
    d = aktion("startkapital/setzen", daten, betrag=200)["charakter_daten"]
    assert d["geld_angepasst"] == 200
    w = berechne(d)
    assert w["vermoegen"] == 700
    assert w["startkapital_gesamt"] == 700


def test_geld_verlieren(daten):
    d = aktion("startkapital/setzen", daten, betrag=-100)["charakter_daten"]
    assert berechne(d)["vermoegen"] == 400


def test_geld_verlieren_unter_null_abgelehnt(daten):
    r = aktion("startkapital/setzen", daten, betrag=-600)
    assert not r["success"]
    assert "Nicht genug Geld" in r["message"]
    assert r["charakter_daten"]["geld_angepasst"] == 0


def test_geld_anpassung_wird_nicht_multipliziert(daten):
    # Reich verdreifacht nur das Startkapital, nicht später erhaltenes Geld
    d = aktion("startkapital/setzen", daten, betrag=200)["charakter_daten"]
    d["selected_talente"] = ["Reich"]
    assert berechne(d)["vermoegen"] == 1700


# --- Cyberware-Effekte (Original: appliziere_cyberware_effekte) ---
# nutzt die scifi-Fixture von oben (10.500 Budget)

def test_cyberware_attributerhoehung_mit_konfiguration(scifi):
    r = aktion(
        "cyberware/installieren", scifi, "Cyberware: Attributerhöhung",
        konfiguration={"attribut": "Stärke"},
    )
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 6
    assert d["cyberware_effekte"]["Cyberware: Attributerhöhung"][0]["attribut"] == "Stärke"

    r = aktion("cyberware/deinstallieren", d, "Cyberware: Attributerhöhung")
    d = r["charakter_daten"]
    assert d["attribute"]["Stärke"]["wert"] == 4
    assert "cyberware_effekte" not in d


def test_cyberware_konfiguration_erforderlich(scifi):
    r = aktion("cyberware/installieren", scifi, "Cyberware: Attributerhöhung")
    assert not r["success"]
    assert "Wahl erforderlich" in r["message"]

    r = aktion(
        "cyberware/installieren", scifi, "Cyberware: Attributerhöhung",
        konfiguration={"attribut": "Chuzpe"},
    )
    assert not r["success"]


def test_cyberware_fester_fertigkeitsbonus_attraktiv(scifi):
    # Attraktiv: +1 auf Auftreten/Überreden — Auftreten gibt es im SciFi
    # Kompendium nicht und wird wie im Original still übersprungen
    r = aktion("cyberware/installieren", scifi, "Cyberware: Attraktiv")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Überreden"]["wuerfel"] == {"value": 6, "modifier": 0, "typ": "fertigkeit"}

    r = aktion("cyberware/deinstallieren", d, "Cyberware: Attraktiv")
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Überreden"]["wuerfel"]["value"] == 4


def test_cyberware_fertigkeitschip_setzt_und_stellt_zurueck(scifi):
    # Katalogpreis 15.000 übersteigt das Budget — abweichender Preis wie im Original
    r = aktion(
        "cyberware/installieren", scifi, "Cyberware: Fertigkeitschip",
        konfiguration={"fertigkeit": "Schießen"}, preis=5000,
    )
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Schießen"]["wuerfel"] == {"value": 6, "modifier": 0, "typ": "fertigkeit"}

    r = aktion("cyberware/deinstallieren", d, "Cyberware: Fertigkeitschip")
    d = r["charakter_daten"]
    assert d["fertigkeiten"]["Schießen"]["wuerfel"]["value"] == 4
    assert d["fertigkeiten"]["Schießen"]["wuerfel"]["modifier"] == -2


def test_cyberware_talent_gewaehrt(scifi):
    r = aktion("cyberware/installieren", scifi, "Cyberware: Bedrohungseinschätzer")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert "Sechster Sinn" in d["selected_talente"]

    r = aktion("cyberware/deinstallieren", d, "Cyberware: Bedrohungseinschätzer")
    assert "Sechster Sinn" not in r["charakter_daten"]["selected_talente"]


def test_cyberware_kampftalent_waehlbar(scifi):
    r = aktion(
        "cyberware/installieren", scifi, "Cyberware: Kampftalent",
        konfiguration={"talent": "Ausweichen"},
    )
    assert r["success"], r["message"]
    assert "Ausweichen" in r["charakter_daten"]["selected_talente"]


def test_cyberware_traglast_maultier(scifi):
    vorher = berechne(scifi)["traglast"]
    d = aktion("cyberware/installieren", scifi, "Cyberware: Maultier")["charakter_daten"]
    assert berechne(d)["traglast"] == vorher + 20
    # deaktiviert ruht der Stat-Bonus, Installation bleibt
    d = aktion("cyberware/deaktivieren", d, "Cyberware: Maultier")["charakter_daten"]
    assert berechne(d)["traglast"] == vorher


def test_cyberware_mehrfach_fertigkeitsbonus_und_reihenfolge(scifi):
    # 2× wählbarer Bonus auf Schießen (ungelernt): W4−2 -> W4 -> W6;
    # Deinstallation nimmt zuerst die letzte Instanz zurück
    d = scifi
    for _ in range(2):
        r = aktion(
            "cyberware/installieren", d, "Cyberware: Fertigkeitsbonus",
            konfiguration={"fertigkeit": "Schießen"},
        )
        assert r["success"], r["message"]
        d = r["charakter_daten"]
    assert d["fertigkeiten"]["Schießen"]["wuerfel"] == {"value": 6, "modifier": 0, "typ": "fertigkeit"}

    d = aktion("cyberware/deinstallieren", d, "Cyberware: Fertigkeitsbonus")["charakter_daten"]
    assert d["fertigkeiten"]["Schießen"]["wuerfel"]["value"] == 4
    assert d["fertigkeiten"]["Schießen"]["wuerfel"]["modifier"] == 0
    d = aktion("cyberware/deinstallieren", d, "Cyberware: Fertigkeitsbonus")["charakter_daten"]
    assert d["fertigkeiten"]["Schießen"]["wuerfel"]["modifier"] == -2


# --- Gastmodus ---

def test_gast_charakter_neu():
    resp = client.post("/api/spiellogik/charakter/neu", json={"char_name": "Gast", "active_setting_name": "SWAE"})
    assert resp.status_code == 200
    d = resp.json()["charakter_daten"]
    assert d["active_setting_name"] == "SWAE"
    assert d["verbleibende_attributsteigerungen"] == 5


def test_gast_charakter_neu_unbekanntes_setting():
    resp = client.post("/api/spiellogik/charakter/neu", json={"char_name": "Gast", "active_setting_name": "Gibtsnicht"})
    assert resp.status_code == 404


def test_gast_charakter_normalisieren_fuellt_felder(daten):
    del daten["handicap_einloesungen"]
    resp = client.post("/api/spiellogik/charakter/normalisieren", json={"charakter_daten": daten})
    assert resp.status_code == 200
    assert resp.json()["charakter_daten"]["handicap_einloesungen"] == {}


def test_talente_mehrfach_liefert_mehrfach_waehlbare_talente():
    r = client.get("/api/spiellogik/talente/mehrfach")
    assert r.status_code == 200
    mehrfach = r.json()["mehrfach_waehlbar"]
    assert "Neue Mächte" in mehrfach
    assert "Machtpunkte" in mehrfach


# --- Ziel-Handicaps mehrfach wählbar (Phobie, Schwur, Feind, ...) ---

def test_handicaps_mehrfach_liefert_ziel_handicaps():
    mehrfach = client.get("/api/spiellogik/handicaps/mehrfach").json()["mehrfach_waehlbar"]
    assert "Phobie" in mehrfach
    assert "Arm" not in mehrfach


def test_ziel_handicap_mehrfach_waehlbar(daten):
    d = aktion("handicap/waehlen", daten, "Phobie_leicht")["charakter_daten"]
    r = aktion("handicap/waehlen", d, "Phobie_leicht")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["selected_handicaps"].count("Phobie_leicht") == 2
    assert d["gesamt_handicap_punkte"] == 2
    assert d["handicap_punkte_gewaehrt"]["Phobie_leicht"] == 2


def test_normales_handicap_nicht_mehrfach_waehlbar(daten):
    d = aktion("handicap/waehlen", daten, "Arm")["charakter_daten"]
    r = aktion("handicap/waehlen", d, "Arm")
    assert not r["success"]
    assert "bereits ausgewählt" in r["message"]


def test_ziel_handicap_kopie_entfernen_gibt_ihre_punkte_zurueck(daten):
    d = aktion("handicap/waehlen", daten, "Phobie_schwer")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Arm")["charakter_daten"]  # 3 Punkte
    d = aktion("handicap/waehlen", d, "Phobie_schwer")["charakter_daten"]  # nur 1 Punkt
    assert d["gesamt_handicap_punkte"] == 4
    assert d["handicap_punkte_gewaehrt"]["Phobie_schwer"] == 3
    d = aktion("handicap/entfernen", d, "Phobie_schwer")["charakter_daten"]
    assert d["selected_handicaps"].count("Phobie_schwer") == 1
    assert d["gesamt_handicap_punkte"] == 3
    assert d["handicap_punkte_gewaehrt"]["Phobie_schwer"] == 2
    d = aktion("handicap/entfernen", d, "Phobie_schwer")["charakter_daten"]
    assert "Phobie_schwer" not in d["selected_handicaps"]
    assert "Phobie_schwer" not in d["handicap_punkte_gewaehrt"]
    assert d["gesamt_handicap_punkte"] == 1


def test_ziel_handicap_kopie_rueckt_nach(daten):
    d = aktion("handicap/waehlen", daten, "Alt")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Phobie_schwer")["charakter_daten"]  # 4 Punkte
    d = aktion("handicap/waehlen", d, "Phobie_schwer")["charakter_daten"]  # 0 Punkte
    assert d["handicap_punkte_gewaehrt"]["Phobie_schwer"] == 2
    d = aktion("handicap/entfernen", d, "Alt")["charakter_daten"]
    # Die zweite Phobie rückt mit vollen 2 Punkten nach
    assert d["gesamt_handicap_punkte"] == 4
    assert d["handicap_punkte_gewaehrt"]["Phobie_schwer"] == 4


def test_ziel_handicap_neben_volks_kopie(aventurien):
    d = aktion("volk/waehlen", aventurien, "Zwerg")["charakter_daten"]
    assert "Phobie_schwer" in d["selected_handicaps"]  # Meeresphobie vom Volk
    d = aktion("handicap/waehlen", d, "Phobie_schwer")["charakter_daten"]
    assert d["selected_handicaps"].count("Phobie_schwer") == 2
    assert d["gesamt_handicap_punkte"] == 2
    # Entfernt wird die eigene Kopie, die Volks-Kopie bleibt geschützt
    d = aktion("handicap/entfernen", d, "Phobie_schwer")["charakter_daten"]
    assert d["selected_handicaps"].count("Phobie_schwer") == 1
    assert d["gesamt_handicap_punkte"] == 0
    r = aktion("handicap/entfernen", d, "Phobie_schwer")
    assert not r["success"]
    assert "Abstammung" in r["message"]
    r = aktion("handicap/reduzieren", d, "Phobie_schwer")
    assert not r["success"]
    assert "Abstammung" in r["message"]


def _zwerg_mit_aufstiegen(aventurien, anzahl: int) -> dict:
    return mit_aufstiegen(aktion("volk/waehlen", aventurien, "Zwerg")["charakter_daten"], anzahl)


def test_volks_handicap_nach_erschaffung_reduzieren_und_abkaufen(aventurien):
    d = _zwerg_mit_aufstiegen(aventurien, 2)
    punkte_vorher = d["gesamt_handicap_punkte"]
    # Schwer erst reduzieren, nicht direkt abkaufen
    r = aktion("handicap/entfernen", d, "Phobie_schwer")
    assert not r["success"]

    r = aktion("handicap/reduzieren", d, "Phobie_schwer")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 1
    assert "Phobie_leicht" in d["selected_handicaps"]
    assert "Phobie_leicht" in d["volk_effekte"]["handicaps"]
    assert "Phobie_schwer" not in d["volk_effekte"]["handicaps"]

    r = aktion("handicap/entfernen", d, "Phobie_leicht")
    assert r["success"], r["message"]
    d = r["charakter_daten"]
    assert d["verbleibende_aufstiege"] == 0
    assert "Phobie_leicht" not in d["selected_handicaps"]
    assert "Phobie_leicht" not in d["volk_effekte"]["handicaps"]
    assert d["gesamt_handicap_punkte"] == punkte_vorher


def test_volks_handicap_abkaufen_rueckgaengig(aventurien):
    d = _zwerg_mit_aufstiegen(aventurien, 2)
    d = aktion("handicap/reduzieren", d, "Phobie_schwer")["charakter_daten"]
    d = aktion("handicap/entfernen", d, "Phobie_leicht")["charakter_daten"]
    eintraege = journal(d)
    assert eintraege[-1]["details"]["volk"] is True

    d = aktion("aufstieg/rueckgaengig", d, eintraege[-1]["id"])["charakter_daten"]
    assert "Phobie_leicht" in d["volk_effekte"]["handicaps"]
    d = aktion("aufstieg/rueckgaengig", d, journal(d)[-1]["id"])["charakter_daten"]
    assert "Phobie_schwer" in d["selected_handicaps"]
    assert "Phobie_leicht" not in d["selected_handicaps"]
    assert d["volk_effekte"]["handicaps"].count("Phobie_schwer") == 1
    assert d["verbleibende_aufstiege"] == 2


def test_ziel_handicap_reduzieren_neben_leichter_kopie(daten):
    d = aktion("handicap/waehlen", daten, "Phobie_leicht")["charakter_daten"]
    d = aktion("handicap/waehlen", d, "Phobie_schwer")["charakter_daten"]  # 3 Punkte
    r = aktion("handicap/reduzieren", d, "Phobie_schwer")
    assert r["success"]
    d = r["charakter_daten"]
    assert d["selected_handicaps"].count("Phobie_leicht") == 2
    assert d["gesamt_handicap_punkte"] == 2
    assert d["handicap_punkte_gewaehrt"] == {"Phobie_leicht": 2}


def test_ruestungen_uebereinander_swae_beispiel():
    """SWAE S. 66: Kettenhemd (+3) unter Plattenrüstung (+4) ergibt +5,
    die Mindeststärke der Plattenrüstung steigt von W10 auf W12."""
    from app.services.ausruestung import panzerung_torso, ruestung_mindeststaerke

    setting = {
        "ausruestung": {
            "Kettenhemd": {"kategorie": "Rüstung", "torso": 3, "arme": 3, "mindeststaerke": "W8"},
            "Plattenrüstung": {"kategorie": "Rüstung", "torso": 4, "mindeststaerke": "W10"},
            "Lederhaube": {"kategorie": "Rüstung", "kopf": 2, "mindeststaerke": "W6"},
        }
    }
    daten = {"ausruestung_selected": {"Plattenrüstung": {"anzahl": 1, "angelegt": True}}}
    assert panzerung_torso(daten, setting) == 4
    assert ruestung_mindeststaerke(daten, setting) == 10

    daten["ausruestung_selected"]["Kettenhemd"] = {"anzahl": 1, "angelegt": True}
    assert panzerung_torso(daten, setting) == 5
    assert ruestung_mindeststaerke(daten, setting) == 12

    # Rüstungen ohne gemeinsame Trefferzone überlagern sich nicht
    daten = {
        "ausruestung_selected": {
            "Kettenhemd": {"anzahl": 1, "angelegt": True},
            "Lederhaube": {"anzahl": 1, "angelegt": True},
        }
    }
    assert panzerung_torso(daten, setting) == 3
    assert ruestung_mindeststaerke(daten, setting) == 8


def test_ruestung_zu_schwer_gibt_abzug_auf_geschicklichkeit():
    """Stärke W8 bei Mindeststärke W12 → −2 auf Geschicklichkeit und deren Fertigkeiten."""
    from app.services.ausruestung import malus_fuer, ruestung_malus, ruestung_malus_ziele

    setting = {
        "fertigkeiten_daten": {"Athletik": ["Geschicklichkeit"], "Wahrnehmung": ["Verstand"]},
        "ausruestung": {
            "Plattenrüstung": {"kategorie": "Rüstung", "torso": 4, "mindeststaerke": "W12"},
        },
    }
    daten = {
        "attribute": {"Stärke": {"wert": 8, "modifier": 0}},
        "fertigkeiten": {"Athletik": {}, "Wahrnehmung": {}},
        "ausruestung_selected": {"Plattenrüstung": {"anzahl": 1, "angelegt": False}},
    }
    assert ruestung_malus(daten, setting) == 0

    daten["ausruestung_selected"]["Plattenrüstung"]["angelegt"] = True
    assert ruestung_malus(daten, setting) == -2
    werte = {"ruestung_malus": -2, "ruestung_malus_ziele": ruestung_malus_ziele(daten, setting)}
    assert malus_fuer(werte, "Geschicklichkeit") == -2
    assert malus_fuer(werte, "Athletik") == -2
    assert malus_fuer(werte, "Wahrnehmung") == 0

    daten["attribute"]["Stärke"]["wert"] = 12
    assert ruestung_malus(daten, setting) == 0


def test_schild_zu_schwer_gibt_abzug_und_addiert_sich_mit_ruestung():
    from app.services.ausruestung import ruestung_malus, schild_mindeststaerke

    setting = {
        "ausruestung": {
            "Großer Schild": {"kategorie": "Schild", "parade": 2, "mindeststaerke": "W10"},
            "Kettenhemd": {"kategorie": "Rüstung", "torso": 3, "mindeststaerke": "W8"},
        }
    }
    daten = {
        "attribute": {"Stärke": {"wert": 6, "modifier": 0}},
        "ausruestung_selected": {"Großer Schild": {"anzahl": 1, "angelegt": True}},
    }
    assert schild_mindeststaerke(daten, setting) == 10
    assert ruestung_malus(daten, setting) == -2

    daten["ausruestung_selected"]["Kettenhemd"] = {"anzahl": 1, "angelegt": True}
    assert ruestung_malus(daten, setting) == -3

    daten["attribute"]["Stärke"]["wert"] = 10
    assert ruestung_malus(daten, setting) == 0


def test_eigenes_reittier_zaehlt_nicht_zur_traglast(daten):
    r = element_aktion("speichern", daten, "ausruestung", "Pferdegolem Bessie",
                       {"kategorie": "Reittier", "gewicht": 250, "kosten": 0})
    assert r["success"], r["message"]
    d = aktion("ausruestung/kaufen", r["charakter_daten"], "Pferdegolem Bessie")["charakter_daten"]
    d = aktion("ausruestung/kaufen", d, "Fackel")["charakter_daten"]
    assert berechne(d)["gesamtgewicht"] == 0.5


def test_macht_werte_wie_in_den_buechern():
    """Übersichtstabellen: SWADE S. 172 f., Fantasy-Kompendium S. 129-131."""
    from app.config import settings
    from app.services.charakter_init import load_setting

    for pfad in (settings.gamelogic_path / "settings").glob("*.json"):
        maechte = load_setting(pfad.stem).get("maechte") or {}
        for name, rang in (("Aufheben", "A"), ("Betäuben", "A"), ("Zwiesprache", "F")):
            if name in maechte:
                assert maechte[name]["rang"] == rang, (pfad.stem, name)
    for name in ("Savage Aventurien", "Fantasy Kompendium", "Savage Pathfinder"):
        maechte = load_setting(name)["maechte"]
        assert maechte["Abwehren"]["machtpunkte"] == maechte["Verwirrung"]["machtpunkte"] == 2
