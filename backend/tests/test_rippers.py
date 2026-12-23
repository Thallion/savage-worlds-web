"""Rippers: Startgeld in Pfund, Stabilität, Status, Rippertech, gesperrte Gegenstände."""

import pytest

from app.api import spiellogik as sl
from app.schemas.spiellogik import SpiellogikRequest
from app.services import ausruestung
from app.services.charakter_init import initialisiere_charakter_daten, load_setting
from app.services.statblock import generiere_statblock


def tu(aktion, daten, element=None, **felder):
    antwort = aktion(SpiellogikRequest(charakter_daten=daten, element_name=element, **felder))
    assert antwort.success, antwort.message
    return antwort.charakter_daten


def berechne(daten):
    return sl.berechne_abgeleitete_werte(SpiellogikRequest(charakter_daten=daten))


@pytest.fixture
def setting():
    return load_setting("Rippers")


@pytest.fixture
def ripper():
    daten = initialisiere_charakter_daten("Test", "Rippers")
    daten = tu(sl.volk_waehlen, daten, "Mensch")
    daten["verbleibende_talente"] = 5
    return daten


def test_startgeld_in_pfund(ripper, setting):
    assert ausruestung.startkapital_basis(setting, ripper) == 5
    assert berechne(ripper)["waehrung"] == "£"


def test_adelig_bringt_reich_und_status(ripper):
    assert berechne(ripper)["zusatzwerte"]["Status"] == "2 (Arbeiterklasse)"
    daten = tu(sl.talent_waehlen, ripper, "Adelig")
    assert "Reich" in daten["selected_talente"]
    assert berechne(daten)["zusatzwerte"]["Status"] == "4 (Oberklasse)"
    daten = tu(sl.talent_entfernen, daten, "Adelig")
    assert "Reich" not in daten["selected_talente"]
    assert berechne(daten)["zusatzwerte"]["Status"].startswith("2")


def test_status_voraussetzung(ripper):
    ripper["fertigkeiten"]["Überreden"]["wuerfel"]["value"] = 6
    ripper.update(char_gen_completed=True, aufstiege_gesamt=5, verbleibende_aufstiege=1)
    anfrage = SpiellogikRequest(charakter_daten=ripper, element_name="Verteidiger der Fraktion")
    antwort = sl.talent_waehlen(anfrage)
    assert not antwort.success and "Status 3+" in antwort.message


def test_implantat_kostet_stabilitaet(ripper, setting):
    ohne = berechne(ripper)
    assert ohne["zusatzwerte"]["Stabilität"] == "4"
    assert ausruestung.kaufe_ausruestung(ripper, setting, "Dämonenhaut")[0]
    mit = berechne(ripper)
    assert mit["zusatzwerte"]["Stabilität"] == "3 (ohne Rippertech 4)"
    assert mit["robustheit"] == ohne["robustheit"] + 2
    assert ripper.get("ausruestung_ausgegeben", 0) == 0
    assert "Stabilität: 3" in generiere_statblock(ripper, setting, mit)


def test_freies_kampftalent(ripper):
    ripper["verbleibende_talente"] = 1
    daten = tu(sl.talent_waehlen, ripper, "Herausragendes Individuum")
    assert daten["verbleibende_talente"] == 1
    daten = tu(sl.talent_entfernen, daten, "Herausragendes Individuum")
    assert daten["verbleibende_talente"] == 1


def test_modernes_ist_gesperrt(ripper, setting):
    gesperrt = [n for n, a in setting["ausruestung"].items() if a["aktiv"] is False]
    assert gesperrt
    assert not ausruestung.kaufe_ausruestung(ripper, setting, gesperrt[0])[0]


def test_andere_settings_ohne_zusatzwerte():
    assert "zusatzwerte" not in berechne(initialisiere_charakter_daten("Test", "SWAE"))


def test_verweise_im_setting(setting):
    for name, t in setting["talente"].items():
        assert t["rang"] in "AFVHL", name
        assert set(t.get("auto_handicaps") or []) <= set(setting["handicaps"]), name
        assert set(t.get("auto_talente") or []) <= set(setting["talente"]), name
    assert all(m["rang"] in tuple("AFVHL") for m in setting["maechte"].values())
