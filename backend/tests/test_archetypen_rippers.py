"""Archetypen von Rippers: regelkonform und auf dem Stand des Settings.

Schlägt test_datei_entspricht_bauplan nach einer Setting-Änderung fehl, genügt meist
    python scripts/generiere_archetypen_rippers.py --apply
"""

import json

import pytest

from app.services.archetypen import ARCHETYPEN_DIR, lade_daten
from app.services.charakter_init import ergaenze_fehlende_eigenschaften, load_setting
from scripts.generiere_archetypen_rippers import BAUPLAENE, SETTING, baue_archetyp, pfad_fuer


def test_jede_datei_hat_einen_bauplan():
    dateien = {
        p for p in ARCHETYPEN_DIR.glob("*.json")
        if json.loads(p.read_text(encoding="utf-8")).get("active_setting_name") == SETTING
    }
    assert dateien == {pfad_fuer(k) for k in BAUPLAENE}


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
    setting = load_setting(SETTING)
    assert set(daten["fertigkeiten"]) == set(setting["fertigkeiten_daten"])


@pytest.mark.parametrize("kennung", BAUPLAENE)
def test_fraktion_passt(kennung):
    plan = BAUPLAENE[kennung]
    daten, _ = baue_archetyp(kennung)
    talente = load_setting(SETTING)["talente"]
    for name in daten["selected_talente"]:
        for v in talente[name]["voraussetzungen"]:
            if isinstance(v, str) and v.startswith("Fraktion ("):
                assert v == f"Fraktion ({plan['fraktion']})", name
    sprachen = daten["profil_daten"]["Sprachen"].split(", ")
    assert "Englisch" in sprachen
    if "Linguist" not in daten["selected_talente"]:
        assert len(sprachen) <= daten["attribute"]["Verstand"]["wert"] // 2
    if plan["fraktion"] == "Orden des Heiligen Georg":
        assert "Latein" in sprachen
        assert "Rippertech" not in daten["selected_talente"]
