"""50 Fathoms: Elemente der Magier, Natürliche Begabung der Kraken, gesperrte Einträge."""

import pytest

from app.api import spiellogik as sl
from app.schemas.spiellogik import SpiellogikRequest
from app.services.charakter_init import initialisiere_charakter_daten, load_setting

AH = "AH (Elementarmagie)"
MP = "natuerliche_begabung:+10 Machtpunkte (mit Arkanem Hintergrund)"
TALENTE = "natuerliche_begabung:Zwei freie Talente (ohne Arkanen Hintergrund)"


def tu(aktion, daten, element=None, **felder):
    return aktion(SpiellogikRequest(charakter_daten=daten, element_name=element, **felder))


def berechne(daten):
    return sl.berechne_abgeleitete_werte(SpiellogikRequest(charakter_daten=daten))


@pytest.fixture
def krake():
    daten = initialisiere_charakter_daten("Test", "50 Fathoms")
    daten = tu(sl.volk_waehlen, daten, "Kraken").charakter_daten
    daten["attribute"]["Verstand"]["wert"] = 8
    return daten


def ok(antwort):
    assert antwort.success, antwort.message
    return antwort.charakter_daten


def test_macht_nur_im_eigenen_element(krake):
    krake["verbleibende_talente"] = 1
    daten = ok(tu(sl.talent_waehlen, krake, AH))
    # ohne Element ist noch keine Macht frei
    assert not tu(sl.macht_waehlen, daten, "Zephir").success
    daten = ok(tu(sl.talent_wahl, daten, AH, wahlen=[["Luft"]]))
    daten = ok(tu(sl.macht_waehlen, daten, "Zephir"))
    antwort = tu(sl.macht_waehlen, daten, "Heilung")
    assert not antwort.success and antwort.bestaetigung_moeglich and "Wasser" in antwort.message


def test_natuerliche_begabung_wechselt_sauber(krake):
    daten = ok(tu(sl.volk_wahl, krake, TALENTE))
    assert daten["verbleibende_talente"] == 2
    daten = ok(tu(sl.volk_wahl, daten, MP))
    assert daten["verbleibende_talente"] == 0
    assert berechne(daten)["machtpunkte"] == 0  # erst mit Arkanem Hintergrund
    daten["verbleibende_talente"] = 1
    daten = ok(tu(sl.talent_waehlen, daten, AH))
    assert berechne(daten)["machtpunkte"] == 20
    daten = ok(tu(sl.volk_waehlen, daten, "Mensch"))
    assert berechne(daten)["machtpunkte"] == 10


def test_gesperrtes_ist_nicht_waehlbar(krake):
    krake["verbleibende_talente"] = 2
    assert not tu(sl.talent_waehlen, krake, "Arkane Resistenz", ignoriere_pruefungen=True).success
    assert "Arkane Resistenz" not in sl.talente_verfuegbar(SpiellogikRequest(charakter_daten=krake))["verfuegbar"]
    daten = tu(sl.talent_waehlen, krake, AH).charakter_daten
    assert not tu(sl.macht_waehlen, daten, "Unsichtbarkeit", ignoriere_pruefungen=True).success


@pytest.mark.parametrize("volk, panzerung", [("Scurillian", 4), ("Grael", 2)])
def test_natuerliche_panzerung_zaehlt(volk, panzerung):
    daten = tu(sl.volk_waehlen, initialisiere_charakter_daten("Test", "50 Fathoms"), volk).charakter_daten
    assert berechne(daten)["panzerung"] == panzerung


def test_scurillian_hat_scheren():
    daten = tu(sl.volk_waehlen, initialisiere_charakter_daten("Test", "50 Fathoms"), "Scurillian").charakter_daten
    assert "Klauen (Stä+W6)" in daten["ausruestung_selected"]


def test_jede_waehlbare_macht_hat_ein_element():
    for name, macht in load_setting("50 Fathoms")["maechte"].items():
        assert bool(macht.get("elemente")) == macht["aktiv"], name
