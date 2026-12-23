"""Archetypen von Hellfrost: regelkonform und auf dem Stand des Settings.

Schlägt test_datei_entspricht_bauplan nach einer Setting-Änderung fehl, genügt meist
    python scripts/generiere_archetypen_hellfrost.py --apply
"""

import json

import pytest

from app.services.archetypen import ARCHETYPEN_DIR, lade_daten
from app.services.charakter_init import ergaenze_fehlende_eigenschaften, load_setting
from app.services.talent_wahlen import machtliste
from scripts.generiere_archetypen_hellfrost import BAUPLAENE, SETTING, baue_archetyp, pfad_fuer

MUTTERSPRACHE = {
    "Engro": "Engrosi", "Frostzwerg": "Zwergisch", "Herdelf": "Herdelfisch", "Taigaelf": "Taigaelfisch",
    "Mensch_Anari": "Anari", "Mensch_Saxa": "Saxa", "Mensch_Finnar": "Finnari", "Mensch_Tuomi": "Tuomi",
}


def test_jede_datei_hat_einen_bauplan():
    dateien = {
        p for p in ARCHETYPEN_DIR.glob("*.json")
        if json.loads(p.read_text(encoding="utf-8")).get("active_setting_name") == SETTING
    }
    assert dateien == {pfad_fuer(k) for k in BAUPLAENE}


def test_alle_voelker_und_magieformen_kommen_vor():
    setting = load_setting(SETTING)
    assert {p["volk"] for p in BAUPLAENE.values()} == {n for n, v in setting["voelker"].items() if v.get("aktiv", True)}
    ahs = {n for n, t in setting["talente"].items() if n.startswith("AH (") and t["aktiv"]}
    assert ahs == {t for p in BAUPLAENE.values() for t in p["talente"] if t.startswith("AH (")}


@pytest.mark.parametrize("kennung", BAUPLAENE)
def test_datei_entspricht_bauplan(kennung):
    # baue_archetyp bricht bei jedem Regelverstoß ab
    erwartet, _ = baue_archetyp(kennung)
    assert json.loads(pfad_fuer(kennung).read_text(encoding="utf-8")) == erwartet


@pytest.mark.parametrize("kennung", BAUPLAENE)
def test_braucht_keine_migration(kennung):
    daten = lade_daten(pfad_fuer(kennung).stem)
    assert ergaenze_fehlende_eigenschaften(daten)[1] is False
    assert daten == json.loads(pfad_fuer(kennung).read_text(encoding="utf-8"))
    assert set(daten["fertigkeiten"]) == set(load_setting(SETTING)["fertigkeiten_daten"])


@pytest.mark.parametrize("kennung", BAUPLAENE)
def test_sprachen_und_zauberliste(kennung):
    daten, _ = baue_archetyp(kennung)
    sprachen = daten["profil_daten"]["Sprachen"].split(", ")
    wuerfel = daten["attribute"]["Verstand"]["wert"]
    assert "Handelssprache" in sprachen
    assert sprachen[0] == MUTTERSPRACHE.get(BAUPLAENE[kennung]["volk"], sprachen[0])
    assert len(sprachen) <= (wuerfel if "Linguist (Hellfrost)" in daten["selected_talente"] else wuerfel // 2)
    erlaubt, _, offen = machtliste(daten, load_setting(SETTING)["talente"])
    assert not offen
    if erlaubt is not None:
        geschenkt = set(daten["volk_effekte"].get("maechte") or []) | {"Tierfreund"}
        assert set(daten["selected_maechte"]) - geschenkt <= erlaubt
