"""Archetypen von Savage Aventurien: regelkonform und auf dem Stand des Settings.

Schlägt test_datei_entspricht_bauplan nach einer Setting-Änderung fehl, genügt meist
    python scripts/generiere_archetypen_aventurien.py --apply
"""

import json

import pytest

from app.services.archetypen import ARCHETYPEN_DIR, lade_daten
from app.services.charakter_init import ergaenze_fehlende_eigenschaften, load_setting
from scripts.generiere_archetypen_aventurien import BAUPLAENE, SETTING, baue_archetyp, pfad_fuer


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
