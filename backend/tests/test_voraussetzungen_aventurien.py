"""Voraussetzungen in Savage Aventurien: Tradition, eigene arkane Fertigkeit,
Volk, Vorstufen – und dass jede Angabe im Setting überhaupt geprüft wird."""

import pytest

from app.services.charakter_init import initialisiere_charakter_daten, load_setting
from app.services.talent_voraussetzungen import _als_text, _handicap_basis, _pruefe, pruefe_voraussetzungen

SETTING = load_setting("Savage Aventurien")
TALENTE = SETTING["talente"]


def fehlend(talent, talente=(), volk=None, setting=SETTING, **felder):
    d = initialisiere_charakter_daten("Test", setting["name"] if setting is SETTING else "Savage Pathfinder")
    for eigenschaft in (*d["attribute"].values(), *(f["wuerfel"] for f in d["fertigkeiten"].values())):
        eigenschaft.update({"wert": 12, "value": 12, "modifier": 0})
    d["selected_talente"] = list(talente)
    if volk:
        d["voelker_selected"] = {volk: {}}
    d.update(felder)
    return pruefe_voraussetzungen(
        setting["talente"][talent], d, setting["talente"], setting["handicaps"], setting["voelker"]
    )


# Bewusst nur Text: weder Volksmerkmale noch Kultur/Gesinnung stehen in den Daten
NUR_TEXT = {
    "Volk-Eigenschaft: sprinter",
    "Volk-Eigenschaft: dunkelsicht oder Volk-Eigenschaft: nachtsicht",
    "Kultur: Gjalsker",
    "eine böse Gesinnung",
    "WC",
}


def test_jede_voraussetzung_wird_geprueft():
    d = initialisiere_charakter_daten("Test", "Savage Aventurien")
    eigenschaften = set(d["attribute"]) | set(d["fertigkeiten"]) | {"STÄ", "GES", "KON", "VER", "WIL", "Arkane Fertigkeit"}
    handicaps = {_handicap_basis(h) for h in SETTING["handicaps"]}
    import re

    for name, talent in TALENTE.items():
        assert talent["rang"] in "AFVHL" or name == "Selbstlos", name
        for v in map(_als_text, talent["voraussetzungen"]):
            if v in NUR_TEXT:
                continue
            assert _pruefe(v, d, TALENTE, handicaps, SETTING["voelker"]) is not None, f"{name}: {v}"
            for eigenschaft in re.findall(r"(?:^|oder |, )([^,]+?) W\d+", v):
                for teil in eigenschaft.split(" oder "):
                    assert teil in eigenschaften, f"{name}: {v}"
            for ah in re.findall(r"^AH \((?!beliebig|jeder|Wunder: beliebig)(.+)\)$", v):
                kirche = "Wunder: " if ah.startswith("Wunder: ") else ""
                for teil in ah.removeprefix("Wunder: ").split(", "):
                    assert f"AH ({kirche}{teil})" in TALENTE, f"{name}: {v}"


@pytest.mark.parametrize(
    "talent,ah,erlaubt",
    [
        ("Magische Handlung", "AH (Hexe)", True),
        ("Magische Handlung", "AH (Magier)", False),
        ("Tiergestalt", "AH (Geode)", True),
        ("Tiergestalt", "AH (Hexe)", False),
        ("Knochenkeule", "AH (Schamane)", True),
        ("Epische Meisterschaft", "AH (Hexe)", True),
        ("Zauberspeicher", "AH (Scharlatan)", True),
        ("Zauberspeicher", "AH (Hexe)", False),
        ("Mirakel", "AH (Wunder: Tsa)", True),
        ("Mirakel", "AH (Magier)", False),
        ("Niederstrecken des Unheiligen", "AH (Wunder: Rondra)", True),
        ("Niederstrecken des Unheiligen", "AH (Wunder: Tsa)", False),
        ("Stillzauberer", "AH (Magier)", True),
        ("Stillzauberer", "AH (Barde)", False),
        ("Flugsalbe", "AH (Hexe)", True),
        ("Flugsalbe", "AH (Magier)", False),
        ("Predigt", "AH (Wunder: Boron)", True),
        ("Predigt", "AH (Magier)", False),
        ("Exorzist", "AH (Magier)", True),
    ],
)
def test_tradition(talent, ah, erlaubt):
    assert (fehlend(talent, [ah]) == []) is erlaubt


def test_verbesserter_zauberspeicher():
    assert fehlend("Verbesserter Zauberspeicher", ["AH (Magier)"])
    assert not fehlend("Verbesserter Zauberspeicher", ["AH (Magier)", "Zauberspeicher"])


def test_volk():
    assert not fehlend("AH (Fey)", volk="Halbelf")
    assert fehlend("AH (Fey)", volk="Zwerg")
    assert fehlend("AH (Geode)")
    assert not fehlend("Zertrümmern", volk="Halbork")
    assert not fehlend("Unter dem Riesen", selected_handicaps=["Größe -1"])
    assert fehlend("Unter dem Riesen")


def test_oder_mit_ah_und_talent():
    vorher = ["Anführer", "AH (Wunder: Rondra)"]
    assert not fehlend("Schlachtherold", vorher)
    assert not fehlend("Schlachtherold", ["Anführer", "Kavalier"])
    assert fehlend("Schlachtherold", ["Anführer"])


def test_mindestens_zwei_zaehlt_nur_dazugekaufte():
    auto = ["AH (Magier)", "Zauberbücher"]
    effekte = {"AH (Magier)": [{"talente": auto[1:]}]}
    assert fehlend("Gut vorbereitet", auto, talent_effekte=effekte)
    assert not fehlend("Gut vorbereitet", [*auto, "Zauberspeicher", "Kraftlinienmagie"], talent_effekte=effekte)


def test_verpflichtung_nur_schwer():
    assert fehlend("Ritter", selected_handicaps=["Verpflichtung_leicht"])
    assert not fehlend("Ritter", selected_handicaps=["Verpflichtung_schwer"])


def test_pathfinder_blutlinie_gilt_als_zauberer():
    pf = load_setting("Savage Pathfinder")
    name = next(n for n, t in pf["talente"].items() if "AH (Zauberer)" in t["voraussetzungen"])
    assert "AH (Zauberer)" not in fehlend(name, ["AH (Zauberer) Drachenblutlinie"], setting=pf)
    assert "AH (Zauberer)" in fehlend(name, ["AH (Barde)"], setting=pf)


@pytest.mark.parametrize("ah,erlaubt", [("AH (Priester)", True), ("AH (Wunder)", True), ("AH (Magie)", False)])
def test_oberbegriff_wunder_in_rippers(ah, erlaubt):
    rippers = load_setting("Rippers")
    offen = fehlend("Heiliger/Unheiliger Krieger", [ah], setting=rippers)
    assert ("AH (Wunder)" not in offen) is erlaubt
