"""Hellfrost: Zauberlisten je Tradition, Schutzgötter, Runen, geschenkte Mächte, Startgeld."""

import pytest

from app.api import spiellogik as sl
from app.schemas.spiellogik import SpiellogikRequest
from app.services import ausruestung
from app.services.charakter_init import (
    ergaenze_fehlende_eigenschaften,
    initialisiere_charakter_daten,
    load_setting,
)


def frage(aktion, daten, element=None, **felder):
    return aktion(SpiellogikRequest(charakter_daten=daten, element_name=element, **felder))


def tu(aktion, daten, element=None, **felder):
    antwort = frage(aktion, daten, element, **felder)
    assert antwort.success, antwort.message
    return antwort.charakter_daten


def berechne(daten):
    return sl.berechne_abgeleitete_werte(SpiellogikRequest(charakter_daten=daten))


@pytest.fixture
def setting():
    return load_setting("Hellfrost")


def held(volk="Mensch_Anari"):
    daten = tu(sl.volk_waehlen, initialisiere_charakter_daten("Test", "Hellfrost"), volk)
    daten["verbleibende_talente"] = 5
    return daten


def priester(gott):
    daten = tu(sl.talent_waehlen, held(), "AH (Wunder)")
    return tu(sl.talent_wahl, daten, "AH (Wunder)", wahlen=[[gott]])


def test_startgeld_in_goldscilden(setting):
    daten = held()
    assert ausruestung.startkapital_basis(setting, daten) == 500
    assert berechne(daten)["waehrung"] == "gs"


def test_zauberlisten_nennen_nur_bekannte_aktive_maechte(setting):
    for name, talent in setting["talente"].items():
        optionen = (talent.get("wahl") or {}).get("optionen", {}).values()
        for quelle in (talent, *optionen):
            for macht in [*quelle.get("machtliste", []), *quelle.get("ohne_rang", [])]:
                assert setting["maechte"][macht].get("aktiv", True), (name, macht)
            if "machtliste" in quelle:
                assert set(quelle.get("ohne_rang", [])) <= set(quelle["machtliste"]), name


def test_wunder_verlangt_erst_den_schutzgott():
    daten = tu(sl.talent_waehlen, held(), "AH (Wunder)")
    assert {"Beziehungen"} <= set(daten["selected_talente"])
    assert "Befehle_leicht" in daten["selected_handicaps"]
    antwort = frage(sl.macht_waehlen, daten, "Heilung")
    assert not antwort.success and "Schutzgott" in antwort.message


def test_gott_begrenzt_die_maechte():
    daten = priester("Eira")
    assert "Heilung" in berechne(daten)["machtliste"]
    tu(sl.macht_waehlen, daten, "Heilung")
    antwort = frage(sl.macht_waehlen, daten, "Geschoss")
    assert not antwort.success and "Zauberliste" in antwort.message


def test_charakteristische_macht_ohne_rang():
    # Fliegen ist Veteran, aber Thunors charakteristische Macht
    tu(sl.macht_waehlen, priester("Thunor"), "Fliegen")
    assert not frage(sl.macht_waehlen, priester("Thunor"), "Wirbelwind").success


def test_juenger_nur_fuer_den_eigenen_gott():
    for gott, erfuellt in (("Scaetha", True), ("Eira", False)):
        daten = priester(gott)
        daten.update(char_gen_completed=True, aufstiege_gesamt=5, verbleibende_aufstiege=1)
        antwort = frage(sl.talent_waehlen, daten, "Jünger Scaethas")
        assert ("Schutzgott" in antwort.message) is not erfuellt, antwort.message


def test_rune_schenkt_ihre_zauber_ungeachtet_des_rangs():
    daten = tu(sl.talent_waehlen, held("Frostzwerg"), "AH (Runenmagie)")
    daten = tu(sl.talent_wahl, daten, "AH (Runenmagie)", wahlen=[["Rune der Schneide"]])
    assert berechne(daten)["verbleibende_maechte"] == 3
    daten = tu(sl.macht_waehlen, daten, "Kriegslied")  # Rang F
    assert berechne(daten)["verbleibende_maechte"] == 2


def test_frostblut_maechte_belegen_keinen_platz():
    daten = held("Frostblut")
    assert {"Schutz", "Waffe verbessern"} <= set(daten["selected_maechte"])
    daten = tu(sl.talent_waehlen, daten, "AH (Hrimmagie)")
    assert berechne(daten)["verbleibende_maechte"] == 2
    daten = tu(sl.macht_waehlen, tu(sl.macht_waehlen, daten, "Geschoss"), "Verstricken")
    assert berechne(daten)["verbleibende_maechte"] == 0


def test_ohne_zauberliste_bleibt_alles_wie_bisher():
    assert "machtliste" not in berechne(initialisiere_charakter_daten("Test", "SWAE"))


def test_runemagie_heisst_jetzt_runenmagie():
    daten = held("Frostzwerg")
    daten["fertigkeiten"]["Runemagie"] = daten["fertigkeiten"].pop("Runenmagie")
    daten["fertigkeiten"]["Runemagie"]["wuerfel"].update(value=8, modifier=0)
    daten["steigerungs_journal"] = {"entries": [{"type": "fertigkeit_steigerung", "details": {"name": "Runemagie"}}]}
    neu, geaendert = ergaenze_fehlende_eigenschaften(daten)
    assert geaendert and "Runemagie" not in neu["fertigkeiten"]
    assert neu["fertigkeiten"]["Runenmagie"]["wuerfel"]["value"] == 8
    assert neu["steigerungs_journal"]["entries"][0]["details"]["name"] == "Runenmagie"


def test_keine_machtpunkte(setting):
    assert not any(m.get("machtpunkte") for m in setting["maechte"].values())
