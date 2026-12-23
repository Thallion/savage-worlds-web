import copy
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Body, HTTPException, Response

from app.schemas.charakter import CharakterCreate

from app.schemas.spiellogik import (
    CharakterbogenRequest,
    SettingElementRequest,
    SpiellogikRequest,
    SpiellogikResponse,
)
from app.services.charakter_init import (
    START_ATTRIBUTSTEIGERUNGEN,
    START_FERTIGKEITSSTEIGERUNGEN,
    entpacke_charakter_export,
    ergaenze_fehlende_eigenschaften,
    initialisiere_charakter_daten,
    load_config,
    load_setting,
)
from app.services.handicap_effekte import wende_handicap_punkte_effekte_an
from app.services.macht_auspraegungen import entferne_auspraegungen, setze_auspraegungen
from app.services.kompatibilitaet import handicap_konflikt, talent_konflikt
from app.services.aufstiege import (
    AUFSTIEG_KOSTEN_ATTRIBUT,
    AUFSTIEG_KOSTEN_FERTIGKEIT,
    AUFSTIEG_KOSTEN_HANDICAP,
    AUFSTIEG_KOSTEN_TALENT,
    charakter_rang,
    kauf_rang,
    rang_erlaubt,
)
from app.services.talent_effekte import (
    entferne_talent_effekte,
    geschenkte_maechte,
    ist_auto_element,
    wende_talent_effekte_an,
)
from app.services.talent_wahlen import (
    auswahl_erschoepft,
    entferne_letzte_talent_wahl,
    entferne_macht_aus_wahlen,
    fehlendes_element,
    machtliste,
    setze_talent_wahl,
)
from app.services.talent_voraussetzungen import (
    RANG_NAMEN,
    einmal_pro_rang_regel,
    gebundene_machtpunkte,
    macht_kapazitaet,
    pruefe_voraussetzungen,
    talent_kopie_raenge,
)
from app.services.ausruestung import (
    gesamtgewicht,
    kaufe_ausruestung,
    panzerung_torso,
    ruestung_malus,
    ruestung_malus_ziele,
    ruestung_mindeststaerke,
    schild_mindeststaerke,
    schild_parade,
    angelegte_waffen_parade,
    setze_angelegt,
    startkapital_basis,
    traegt_ruestung,
    traglast_kg,
    verfuegbares_geld,
    verkaufe_ausruestung,
)
from app.services import cyberware, rippers, superkraefte
from app.services.charakterbogen import generiere_charakterbogen
from app.services import charakterbild
from app.services.charakterbogen_pdf import generiere_charakterbogen_pdf
from app.services.setting_elemente import (
    loesche_element,
    speichere_element,
    wende_setting_overrides_an,
)
from app.services.kampfprofil import generiere_kampfprofil
from app.services.statblock import generiere_statblock
from app.services.steigerungs_journal import (
    abhaengigkeits_konflikte,
    aktualisiere_raenge,
    eintrag_aufstiegskosten,
    entferne_journal_eintrag,
    finde_eintrag,
    journal_eintraege,
    journal_eintrag,
    journal_eintrag_entfernen,
    letzter_eintrag_index,
    wuerfel_anzeige,
)
from app.services.natuerliche_waffen import synchronisiere as synchronisiere_natuerliche_waffen
from app.services.volk_effekte import wende_volk_an, wende_volk_wahl_an
from app.services.volk_wahlen import wende_volk_spezialwahl_an

router = APIRouter(prefix="/api/spiellogik", tags=["spiellogik"])


def _load_setting(setting_name: str, daten: dict | None = None) -> dict:
    """Lädt das Setting; mit daten werden die Charakter-Overrides angewendet."""
    try:
        setting = load_setting(setting_name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Setting '{setting_name}' nicht gefunden")
    if daten is not None:
        setting = wende_setting_overrides_an(setting, daten)
    return setting


# --- Gastmodus: Charaktere ohne Konto (im Browser gespeichert) ---
# Beide Endpunkte sind zustandslos wie die übrige Spiellogik; sie ersetzen
# für Gäste POST /api/charaktere bzw. das Lazy-Init beim Laden/Import.


@router.post("/charakter/neu")
def charakter_neu(data: CharakterCreate):
    try:
        daten = initialisiere_charakter_daten(data.char_name, data.active_setting_name)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404, detail=f"Setting '{data.active_setting_name}' nicht gefunden"
        )
    return {"charakter_daten": daten}


@router.post("/charakter/normalisieren")
def charakter_normalisieren(charakter_daten: dict[str, Any] = Body(...)):
    """Füllt fehlende Felder nach (Alt-Exporte, ältere Browser-Stände) und
    entpackt Voll-Exporte mit DB-Wrapper — wie /api/charaktere/import."""
    if not isinstance(charakter_daten, dict) or not charakter_daten:
        raise HTTPException(status_code=422, detail="Kein gültiges Charakter-JSON")
    daten, _ = ergaenze_fehlende_eigenschaften(entpacke_charakter_export(charakter_daten))
    return {"charakter_daten": daten}


def _setting_oder_none(daten: dict) -> dict | None:
    """Setting des Charakters, None wenn es nicht (mehr) geladen werden kann."""
    try:
        return _load_setting(daten.get("active_setting_name", "SWAE"), daten)
    except HTTPException:
        return None


@router.post("/attribut/steigern", response_model=SpiellogikResponse)
def attribut_steigern(req: SpiellogikRequest):
    daten = req.charakter_daten
    attr_name = req.element_name
    if not attr_name or attr_name not in daten.get("attribute", {}):
        return SpiellogikResponse(success=False, message=f"Attribut '{attr_name}' nicht gefunden")

    # Nach der Erschaffung zahlt eine Attributssteigerung 1 Aufstieg
    abgeschlossen = daten.get("char_gen_completed", False)
    if abgeschlossen:
        if daten.get("verbleibende_aufstiege", 0) < AUFSTIEG_KOSTEN_ATTRIBUT:
            return SpiellogikResponse(
                success=False,
                message="Kein Aufstieg verfügbar (Attribut kostet 1 Aufstieg)",
                charakter_daten=daten,
            )
    elif daten.get("verbleibende_attributsteigerungen", 0) <= 0:
        return SpiellogikResponse(
            success=False,
            message="Keine Attributsteigerungen mehr verfügbar",
            charakter_daten=daten,
        )

    attr = daten["attribute"][attr_name]
    wert = attr.get("wert", 4)
    modifier = attr.get("modifier", 0)

    if wert == 12 and modifier >= 2:
        return SpiellogikResponse(
            success=False,
            message=f"{attr_name} ist bereits auf dem Maximum (W12+2)",
            charakter_daten=daten,
        )

    if wert == 12:
        attr["modifier"] = modifier + 1
    elif wert == 4 and modifier == -2:
        attr["modifier"] = 0
    else:
        attr["wert"] = wert + 2

    if abgeschlossen:
        daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) - AUFSTIEG_KOSTEN_ATTRIBUT
        journal_eintrag(
            daten,
            "attribut_steigerung",
            {
                "name": attr_name,
                "von": wuerfel_anzeige(wert, modifier),
                "nach": wuerfel_anzeige(attr.get("wert", 4), attr.get("modifier", 0)),
                "kosten": AUFSTIEG_KOSTEN_ATTRIBUT,
                "kosten_typ": "Aufstieg",
            },
        )
    else:
        daten["verbleibende_attributsteigerungen"] = daten.get("verbleibende_attributsteigerungen", 0) - 1
    daten["attribute"][attr_name] = attr
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/attribut/senken", response_model=SpiellogikResponse)
def attribut_senken(req: SpiellogikRequest):
    daten = req.charakter_daten
    attr_name = req.element_name
    if not attr_name or attr_name not in daten.get("attribute", {}):
        return SpiellogikResponse(success=False, message=f"Attribut '{attr_name}' nicht gefunden")

    # Nach der Erschaffung: Rücknahme der letzten bezahlten Steigerung
    if daten.get("char_gen_completed"):
        return _senken_per_journal(daten, "attribut_steigerung", attr_name, req.ignoriere_pruefungen)

    attr = daten["attribute"][attr_name]
    wert = attr.get("wert", 4)
    modifier = attr.get("modifier", 0)
    max_steig = daten.get("maximale_attributsteigerungen", 5)
    verbleibend = daten.get("verbleibende_attributsteigerungen", 0)

    if wert <= 4 and modifier <= 0:
        return SpiellogikResponse(
            success=False,
            message=f"{attr_name} kann nicht weiter gesenkt werden",
            charakter_daten=daten,
        )

    if verbleibend >= max_steig:
        return SpiellogikResponse(
            success=False,
            message="Keine Steigerungen zum Rückgängigmachen",
            charakter_daten=daten,
        )

    if wert == 12 and modifier > 0:
        attr["modifier"] = modifier - 1
    elif wert > 4:
        attr["wert"] = wert - 2
    else:
        return SpiellogikResponse(success=False, message="Minimum erreicht", charakter_daten=daten)

    daten["verbleibende_attributsteigerungen"] = verbleibend + 1
    daten["attribute"][attr_name] = attr
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/fertigkeit/steigern", response_model=SpiellogikResponse)
def fertigkeit_steigern(req: SpiellogikRequest):
    daten = req.charakter_daten
    fert_name = req.element_name
    if not fert_name or fert_name not in daten.get("fertigkeiten", {}):
        return SpiellogikResponse(success=False, message=f"Fertigkeit '{fert_name}' nicht gefunden")

    fert = daten["fertigkeiten"][fert_name]
    wuerfel = fert.get("wuerfel", {"value": 4, "modifier": -2})
    wert = wuerfel.get("value", 4)
    modifier = wuerfel.get("modifier", -2)

    attr_name = fert.get("attribut", "")
    attr_wert = daten.get("attribute", {}).get(attr_name, {}).get("wert", 4)

    # Steigerung ÜBER das verknüpfte Attribut kostet das Doppelte —
    # maßgeblich ist der neue Wert, also wert >= attr_wert vor der Steigerung.
    # Der erste Kauf (ungelernt -> W4) kostet immer einfach.
    doppelt = modifier != -2 and wert >= attr_wert

    abgeschlossen = daten.get("char_gen_completed", False)
    basis = AUFSTIEG_KOSTEN_FERTIGKEIT if abgeschlossen else 1
    kosten = basis * 2 if doppelt else basis

    if doppelt and not req.ignoriere_pruefungen:
        einheit = "Aufstiege" if abgeschlossen else "Punkte"
        return SpiellogikResponse(
            success=False,
            message=f"{fert_name} liegt über dem verknüpften Attribut ({attr_name} W{attr_wert}) "
            f"— die Steigerung kostet das Doppelte ({kosten:g} {einheit})",
            bestaetigung_moeglich=True,
            charakter_daten=daten,
        )

    if abgeschlossen:
        verbleibend = daten.get("verbleibende_aufstiege", 0)
        if verbleibend < kosten:
            return SpiellogikResponse(
                success=False,
                message=f"Nicht genug Aufstiege ({kosten:g} benötigt, {verbleibend:g} verfügbar)",
                charakter_daten=daten,
            )
    else:
        verbleibend = daten.get("verbleibende_fertigkeitssteigerungen", 0)
        if verbleibend < kosten:
            return SpiellogikResponse(
                success=False,
                message=f"Nicht genug Punkte ({kosten:g} benötigt, {verbleibend} verfügbar)",
                charakter_daten=daten,
            )

    if modifier == -2:
        wuerfel["modifier"] = 0
    elif wert == 12 and modifier < 2:
        wuerfel["modifier"] = modifier + 1
    elif wert < 12:
        wuerfel["value"] = wert + 2
    else:
        return SpiellogikResponse(success=False, message="Maximum erreicht", charakter_daten=daten)

    fert["wuerfel"] = wuerfel
    fert["ausgewaehlt"] = True
    daten["fertigkeiten"][fert_name] = fert
    if abgeschlossen:
        daten["verbleibende_aufstiege"] = verbleibend - kosten
        journal_eintrag(
            daten,
            "fertigkeit_steigerung",
            {
                "name": fert_name,
                "von": wuerfel_anzeige(wert, modifier),
                "nach": wuerfel_anzeige(wuerfel.get("value", 4), wuerfel.get("modifier", 0)),
                "kosten": kosten,
                "kosten_typ": "Aufstieg",
            },
        )
    else:
        daten["verbleibende_fertigkeitssteigerungen"] = verbleibend - kosten
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/fertigkeit/senken", response_model=SpiellogikResponse)
def fertigkeit_senken(req: SpiellogikRequest):
    daten = req.charakter_daten
    fert_name = req.element_name
    if not fert_name or fert_name not in daten.get("fertigkeiten", {}):
        return SpiellogikResponse(success=False, message=f"Fertigkeit '{fert_name}' nicht gefunden")

    if daten.get("char_gen_completed"):
        return _senken_per_journal(daten, "fertigkeit_steigerung", fert_name, req.ignoriere_pruefungen)

    fert = daten["fertigkeiten"][fert_name]
    wuerfel = fert.get("wuerfel", {"value": 4, "modifier": 0})
    wert = wuerfel.get("value", 4)
    modifier = wuerfel.get("modifier", 0)
    grundfertigkeit = fert.get("grundfertigkeit", False)

    min_modifier = 0 if grundfertigkeit else -2
    if wert <= 4 and modifier <= min_modifier:
        return SpiellogikResponse(
            success=False,
            message=f"{fert_name} kann nicht weiter gesenkt werden",
            charakter_daten=daten,
        )

    attr_name = fert.get("attribut", "")
    attr_wert = daten.get("attribute", {}).get(attr_name, {}).get("wert", 4)
    basis = 1
    refund = basis * 2 if wert > attr_wert else basis

    if wert == 12 and modifier > 0:
        wuerfel["modifier"] = modifier - 1
    elif wert > 4:
        wuerfel["value"] = wert - 2
    elif wert == 4 and modifier == 0 and not grundfertigkeit:
        wuerfel["modifier"] = -2
        refund = basis
    else:
        return SpiellogikResponse(success=False, message="Minimum erreicht", charakter_daten=daten)

    fert["wuerfel"] = wuerfel
    if wuerfel["value"] == 4 and wuerfel["modifier"] == -2:
        fert["ausgewaehlt"] = False
    daten["fertigkeiten"][fert_name] = fert
    daten["verbleibende_fertigkeitssteigerungen"] = daten.get("verbleibende_fertigkeitssteigerungen", 0) + refund
    return SpiellogikResponse(success=True, charakter_daten=daten)


def _fertigkeit_investierte_punkte(wuerfel: dict, attr_wert: int, basis: float) -> float:
    """Summe der in eine (Nicht-Grund-)Fertigkeit investierten Punkte, ermittelt
    durch Simulation der Senken-Schritte bis zum ungelernten Grundzustand (W4-2).
    Spiegelt die Kostenregel aus /fertigkeit/senken (Steigerung über dem
    verknüpften Attribut zählt doppelt; der erste Kauf ungelernt→W4 einfach)."""
    value = wuerfel.get("value", 4)
    modifier = wuerfel.get("modifier", -2)
    total = 0.0
    for _ in range(20):  # Schutz gegen Endlosschleifen bei kaputten Daten
        if value <= 4 and modifier <= -2:
            break
        if value == 12 and modifier > 0:
            total += basis * 2 if value > attr_wert else basis
            modifier -= 1
        elif value > 4:
            total += basis * 2 if value > attr_wert else basis
            value -= 2
        elif value == 4 and modifier == 0:
            total += basis  # ungelernt -> W4 kostet immer einfach
            modifier = -2
        else:
            break
    return total


@router.post("/fertigkeit/hinzufuegen", response_model=SpiellogikResponse)
def fertigkeit_hinzufuegen(req: SpiellogikRequest):
    """Eigene Fertigkeit anlegen (Original: add_fertigkeit) — z. B. eine
    Spezialisierung oder Homebrew-Fertigkeit, die nicht im Setting steht. Sie
    startet ungelernt (W4-2) und ist an ein Attribut gebunden."""
    daten = req.charakter_daten
    name = (req.element_name or "").strip()
    if not name:
        return SpiellogikResponse(success=False, message="Bitte einen Fertigkeitsnamen angeben")

    fertigkeiten = daten.setdefault("fertigkeiten", {})
    if name in fertigkeiten:
        return SpiellogikResponse(
            success=False, message=f"Fertigkeit '{name}' existiert bereits", charakter_daten=daten
        )

    attribut = (req.attribut or "").strip()
    if attribut not in daten.get("attribute", {}):
        return SpiellogikResponse(
            success=False,
            message="Bitte ein gültiges verknüpftes Attribut wählen",
            charakter_daten=daten,
        )

    fertigkeiten[name] = {
        "fertigkeit_name": name,
        "grundfertigkeit": False,
        "ausgewaehlt": False,
        "aktiv": True,
        "wuerfel": {"value": 4, "modifier": -2, "typ": "fertigkeit"},
        "attribut": attribut,
        "custom": True,
    }
    return SpiellogikResponse(
        success=True, message=f"Fertigkeit '{name}' hinzugefügt", charakter_daten=daten
    )


@router.post("/fertigkeit/entfernen", response_model=SpiellogikResponse)
def fertigkeit_entfernen(req: SpiellogikRequest):
    """Eigene Fertigkeit entfernen (Original: remove_fertigkeit). Nur selbst
    angelegte Fertigkeiten sind entfernbar; Setting-Fertigkeiten sind geschützt.
    Bereits investierte Punkte werden in den passenden Topf erstattet."""
    daten = req.charakter_daten
    name = req.element_name
    fert = daten.get("fertigkeiten", {}).get(name) if name else None
    if not fert:
        return SpiellogikResponse(success=False, message=f"Fertigkeit '{name}' nicht gefunden")
    if not fert.get("custom"):
        return SpiellogikResponse(
            success=False,
            message=f"'{name}' ist eine Setting-Fertigkeit und kann nicht entfernt werden",
            charakter_daten=daten,
        )

    attr_name = fert.get("attribut", "")
    attr_wert = daten.get("attribute", {}).get(attr_name, {}).get("wert", 4)
    abgeschlossen = daten.get("char_gen_completed", False)
    basis = AUFSTIEG_KOSTEN_FERTIGKEIT if abgeschlossen else 1
    if abgeschlossen:
        # Erschaffungs-Punkte werden nicht in Aufstiege umgewandelt — nur
        # die laut Journal mit Aufstiegen bezahlten Stufen gehen zurück
        refund = sum(
            eintrag_aufstiegskosten(e)
            for e in journal_eintraege(daten)
            if e.get("type") == "fertigkeit_steigerung" and (e.get("details") or {}).get("name") == name
        )
    else:
        refund = _fertigkeit_investierte_punkte(fert.get("wuerfel", {}), attr_wert, basis)

    del daten["fertigkeiten"][name]
    if abgeschlossen:
        journal_eintrag_entfernen(daten, "fertigkeit_steigerung", name, alle=True)
    if refund:
        if abgeschlossen:
            daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) + refund
        else:
            daten["verbleibende_fertigkeitssteigerungen"] = (
                daten.get("verbleibende_fertigkeitssteigerungen", 0) + refund
            )
    return SpiellogikResponse(
        success=True, message=f"Fertigkeit '{name}' entfernt", charakter_daten=daten
    )


MAX_HANDICAP_PUNKTE = 4


def _handicap_punkte_voll(stufe: str) -> int:
    return 1 if stufe == "leicht" else 2


def _ist_handicap_mehrfach(handicap_name: str, handicap_data: dict) -> bool:
    """Ziel-Handicaps wie Phobie, Schwur oder Feind dürfen mehrfach gewählt
    werden (jede Kopie mit eigenem Ziel) — Liste in handicap_config.json."""
    erlaubt = load_config("handicap_config.json").get("mehrfach_waehlbare_handicaps", [])
    return handicap_data.get("name", handicap_name) in erlaubt or handicap_name in erlaubt


def _eigene_handicap_kopien(daten: dict, handicap_name: str) -> int:
    """Selbst gewählte Kopien; Volks- und Talent-Kopien geben keine Punkte."""
    anzahl = daten.get("selected_handicaps", []).count(handicap_name)
    if handicap_name in daten.get("volk_effekte", {}).get("handicaps", []):
        anzahl -= 1
    if ist_auto_element(daten, "handicaps", handicap_name):
        anzahl -= 1
    return max(0, anzahl)


def _ist_volks_kopie(daten: dict, handicap_name: str, eigene_kopie: bool) -> bool:
    """Trifft die Aktion die Abstammungs-Kopie (eigene Kopien gehen vor)?"""
    return not eigene_kopie and handicap_name in daten.get("volk_effekte", {}).get("handicaps", [])


def _handicap_punkte_gewaehrt(daten: dict, handicap_name: str, stufe: str) -> int:
    """Punkte, die eine (die zuletzt gewählte) Kopie gutgeschrieben bekommen hat.

    handicap_punkte_gewaehrt hält die Summe über alle eigenen Kopien; die
    zuletzt gewählte hat davon am wenigsten erhalten. Bestandscharaktere ohne
    Eintrag haben immer die vollen Punkte erhalten."""
    voll = _handicap_punkte_voll(stufe)
    kopien = max(1, _eigene_handicap_kopien(daten, handicap_name))
    summe = daten.get("handicap_punkte_gewaehrt", {}).get(handicap_name, kopien * voll)
    return summe - min(summe, (kopien - 1) * voll)


def _handicap_punkte_abbuchen(daten: dict, handicap_name: str, punkte: int) -> None:
    """Zieht die Punkte einer entfernten Kopie ab (nach selected.remove)."""
    gewaehrt_map = daten.get("handicap_punkte_gewaehrt", {})
    if handicap_name not in gewaehrt_map:
        return
    if _eigene_handicap_kopien(daten, handicap_name) == 0:
        gewaehrt_map.pop(handicap_name)
    else:
        gewaehrt_map[handicap_name] = max(0, gewaehrt_map[handicap_name] - punkte)


def _handicap_punkte_nachruecken(daten: dict, setting: dict) -> None:
    """Füllt frei gewordenes Budget mit Handicaps auf, die über dem Maximum
    gewählt wurden (in Auswahlreihenfolge)."""
    gewaehrt_map = daten.get("handicap_punkte_gewaehrt", {})
    handicaps = setting.get("handicaps", {})
    for name in dict.fromkeys(daten.get("selected_handicaps", [])):
        frei = MAX_HANDICAP_PUNKTE - daten.get("gesamt_handicap_punkte", 0)
        if frei <= 0:
            return
        if name not in gewaehrt_map:
            continue
        stufe = handicaps.get(name, {}).get("stufe", "leicht").lower()
        voll = _handicap_punkte_voll(stufe) * _eigene_handicap_kopien(daten, name)
        nachschlag = min(voll - gewaehrt_map[name], frei)
        if nachschlag <= 0:
            continue
        gewaehrt_map[name] += nachschlag
        daten["gesamt_handicap_punkte"] = daten.get("gesamt_handicap_punkte", 0) + nachschlag
        daten["verbleibende_handicap_punkte"] = daten.get("verbleibende_handicap_punkte", 0) + nachschlag


@router.post("/handicap/waehlen", response_model=SpiellogikResponse)
def handicap_waehlen(req: SpiellogikRequest):
    daten = req.charakter_daten
    handicap_name = req.element_name
    setting_name = daten.get("active_setting_name", "SWAE")

    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    handicap_data = setting.get("handicaps", {}).get(handicap_name)
    if not handicap_data:
        return SpiellogikResponse(success=False, message=f"Handicap '{handicap_name}' nicht gefunden")

    selected = daten.get("selected_handicaps", [])
    if handicap_name in selected and not _ist_handicap_mehrfach(handicap_name, handicap_data):
        return SpiellogikResponse(success=False, message=f"'{handicap_name}' bereits ausgewählt")

    konflikt = handicap_konflikt(handicap_name, daten)
    if konflikt:
        return SpiellogikResponse(success=False, message=konflikt)

    stufe = handicap_data.get("stufe", "leicht").lower()
    punkte = _handicap_punkte_voll(stufe)
    gesamt = daten.get("gesamt_handicap_punkte", 0)
    # Über dem Maximum bleibt das Handicap wählbar, bringt aber keine (bzw.
    # nur die restlichen) Punkte
    gewaehrt = min(punkte, max(0, MAX_HANDICAP_PUNKTE - gesamt))

    # Weitere Kopie eines Ziel-Handicaps: Punkte auf die bisherigen aufsummieren
    bisher = _eigene_handicap_kopien(daten, handicap_name)
    gewaehrt_map = daten.setdefault("handicap_punkte_gewaehrt", {})
    gewaehrt_map[handicap_name] = gewaehrt_map.get(handicap_name, bisher * punkte) + gewaehrt
    selected.append(handicap_name)
    daten["selected_handicaps"] = selected
    daten["gesamt_handicap_punkte"] = gesamt + gewaehrt
    daten["verbleibende_handicap_punkte"] = daten.get("verbleibende_handicap_punkte", 0) + gewaehrt
    # Spezialeffekte wie "Alt" (+5 Fertigkeitspunkte) oder "Jung" (weniger Steigerungen)
    wende_handicap_punkte_effekte_an(daten, handicap_name, stufe)
    journal_eintrag(
        daten, "handicap_hinzugefuegt", {"name": handicap_name, "stufe": stufe, "punkte": gewaehrt}
    )
    message = ""
    if gewaehrt < punkte:
        message = (
            f"Maximale Handicap-Punkte ({MAX_HANDICAP_PUNKTE}) erreicht — "
            f"'{handicap_name}' bringt {'keine' if gewaehrt == 0 else 'nur ' + str(gewaehrt)} "
            f"{'Punkte' if gewaehrt != 1 else 'Punkt'}"
        )
    return SpiellogikResponse(success=True, message=message, charakter_daten=daten)


@router.post("/handicap/entfernen", response_model=SpiellogikResponse)
def handicap_entfernen(req: SpiellogikRequest):
    daten = req.charakter_daten
    handicap_name = req.element_name
    selected = daten.get("selected_handicaps", [])

    if handicap_name not in selected:
        return SpiellogikResponse(success=False, message=f"'{handicap_name}' ist nicht ausgewählt")

    # Bei Mehrfachauswahl wird zuerst die selbst gewählte Kopie entfernt;
    # Volks- und Talent-Kopien bleiben geschützt
    eigene_kopie = _eigene_handicap_kopien(daten, handicap_name) > 0
    volks_kopie = _ist_volks_kopie(daten, handicap_name, eigene_kopie)

    # Abstammungs-Handicaps lassen sich nur nach der Erschaffung per Aufstieg abkaufen
    if volks_kopie and not daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False,
            message=f"'{handicap_name}' stammt von der Abstammung und kann erst nach der "
            "Erschaffung per Aufstieg abgekauft werden",
        )

    if not eigene_kopie and ist_auto_element(daten, "handicaps", handicap_name):
        return SpiellogikResponse(
            success=False,
            message=f"'{handicap_name}' wurde automatisch durch ein Talent gewährt "
            "und kann nur mit diesem entfernt werden",
        )

    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    handicap_data = setting.get("handicaps", {}).get(handicap_name, {})
    stufe = handicap_data.get("stufe", "leicht").lower()
    punkte = _handicap_punkte_gewaehrt(daten, handicap_name, stufe)

    # Nach der Erschaffung wird ein Handicap per Aufstieg ganz abgekauft
    # (SWADE-Aufstiegsoption). Die Erschaffungs-Punkte-Buchhaltung bleibt dabei
    # eingefroren; ein schweres Handicap muss zuvor auf leicht reduziert werden.
    if daten.get("char_gen_completed"):
        if stufe == "schwer":
            return SpiellogikResponse(
                success=False,
                message="Schweres Handicap erst auf 'leicht' reduzieren, bevor es ganz abgekauft werden kann",
                charakter_daten=daten,
            )
        if daten.get("verbleibende_aufstiege", 0) < AUFSTIEG_KOSTEN_HANDICAP:
            return SpiellogikResponse(
                success=False,
                message="Kein Aufstieg verfügbar (Handicap abkaufen kostet 1 Aufstieg)",
                charakter_daten=daten,
            )
        daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) - AUFSTIEG_KOSTEN_HANDICAP
        selected.remove(handicap_name)
        daten["selected_handicaps"] = selected
        details = {
            "name": handicap_name,
            "punkte": punkte,
            "kosten": AUFSTIEG_KOSTEN_HANDICAP,
            "kosten_typ": "Aufstieg",
        }
        if volks_kopie:
            # Volks-Kopien haben keine Punkte gebracht
            daten["volk_effekte"]["handicaps"].remove(handicap_name)
            details.update(punkte=0, volk=True)
        else:
            _handicap_punkte_abbuchen(daten, handicap_name, punkte)
        journal_eintrag(daten, "handicap_entfernt", details)
        return SpiellogikResponse(success=True, charakter_daten=daten)

    if daten.get("verbleibende_handicap_punkte", 0) < punkte:
        return SpiellogikResponse(
            success=False,
            message="Handicap-Punkte bereits ausgegeben — zuerst Einlösungen rückgängig machen",
            charakter_daten=daten,
        )

    selected.remove(handicap_name)
    daten["selected_handicaps"] = selected
    _handicap_punkte_abbuchen(daten, handicap_name, punkte)
    daten["gesamt_handicap_punkte"] = max(0, daten.get("gesamt_handicap_punkte", 0) - punkte)
    daten["verbleibende_handicap_punkte"] = daten.get("verbleibende_handicap_punkte", 0) - punkte
    wende_handicap_punkte_effekte_an(daten, handicap_name, stufe, vorzeichen=-1)
    _handicap_punkte_nachruecken(daten, setting)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/handicap/reduzieren", response_model=SpiellogikResponse)
def handicap_reduzieren(req: SpiellogikRequest):
    """Reduziert ein schweres Handicap auf sein leichtes Gegenstück.

    Während der Erschaffung sinkt das Handicap-Punkte-Budget um 1 (schwer 2 →
    leicht 1); nach der Erschaffung kostet die Reduzierung 1 Aufstieg (SWADE).
    Original: reduziere_handicap (handicap_funktionen.py).
    """
    daten = req.charakter_daten
    handicap_name = req.element_name
    selected = daten.get("selected_handicaps", [])

    if handicap_name not in selected:
        return SpiellogikResponse(success=False, message=f"'{handicap_name}' ist nicht ausgewählt")

    eigene_kopie = _eigene_handicap_kopien(daten, handicap_name) > 0
    volks_kopie = _ist_volks_kopie(daten, handicap_name, eigene_kopie)

    if volks_kopie and not daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False,
            message=f"'{handicap_name}' stammt von der Abstammung und kann erst nach der "
            "Erschaffung per Aufstieg reduziert werden",
        )

    if not eigene_kopie and ist_auto_element(daten, "handicaps", handicap_name):
        return SpiellogikResponse(
            success=False,
            message=f"'{handicap_name}' wurde automatisch durch ein Talent gewährt "
            "und kann nicht reduziert werden",
        )

    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    handicaps = setting.get("handicaps", {})
    handicap_data = handicaps.get(handicap_name, {})
    if handicap_data.get("stufe", "leicht").lower() != "schwer":
        return SpiellogikResponse(
            success=False,
            message=f"'{handicap_name}' ist nicht schwer und kann nicht reduziert werden",
        )

    # Leichtes Gegenstück mit gleichem Anzeigenamen suchen (Original-Logik)
    basis_name = handicap_data.get("name", handicap_name)
    leicht_key = next(
        (
            key
            for key, hd in handicaps.items()
            if hd.get("name") == basis_name and str(hd.get("stufe", "")).lower() == "leicht"
        ),
        None,
    )
    if leicht_key is None:
        return SpiellogikResponse(
            success=False,
            message=f"Kein leichtes Gegenstück für '{basis_name}' vorhanden — "
            "das Handicap kann nur ganz abgekauft (entfernt) werden",
        )
    if leicht_key in selected and not _ist_handicap_mehrfach(leicht_key, handicaps[leicht_key]):
        return SpiellogikResponse(
            success=False,
            message=f"'{basis_name}' ist bereits als leichtes Handicap ausgewählt",
        )

    abgeschlossen = daten.get("char_gen_completed", False)
    if abgeschlossen:
        if daten.get("verbleibende_aufstiege", 0) < AUFSTIEG_KOSTEN_HANDICAP:
            return SpiellogikResponse(
                success=False,
                message="Kein Aufstieg verfügbar (Handicap reduzieren kostet 1 Aufstieg)",
                charakter_daten=daten,
            )
        daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) - AUFSTIEG_KOSTEN_HANDICAP
    else:
        # Differenz schwer (2) → leicht (1) bzw. der tatsächlich gewährten
        # Punkte, falls das Handicap über dem Maximum gewählt wurde; das
        # Budget muss noch frei sein
        gewaehrt_alt = _handicap_punkte_gewaehrt(daten, handicap_name, "schwer")
        gewaehrt_neu = min(1, gewaehrt_alt)
        differenz = gewaehrt_alt - gewaehrt_neu
        if daten.get("verbleibende_handicap_punkte", 0) < differenz:
            return SpiellogikResponse(
                success=False,
                message="Handicap-Punkte bereits ausgegeben — zuerst Einlösungen rückgängig machen",
                charakter_daten=daten,
            )
        daten["gesamt_handicap_punkte"] = max(0, daten.get("gesamt_handicap_punkte", 0) - differenz)
        daten["verbleibende_handicap_punkte"] = daten.get("verbleibende_handicap_punkte", 0) - differenz
        # Spezial-Punkteeffekte umstellen (schwer zurücknehmen, leicht anwenden)
        wende_handicap_punkte_effekte_an(daten, handicap_name, "schwer", vorzeichen=-1)
        wende_handicap_punkte_effekte_an(daten, leicht_key, "leicht")
        gewaehrt_map = daten.setdefault("handicap_punkte_gewaehrt", {})
        leicht_bisher = gewaehrt_map.get(leicht_key, _eigene_handicap_kopien(daten, leicht_key))
        gewaehrt_map[leicht_key] = leicht_bisher + gewaehrt_neu

    selected.remove(handicap_name)
    selected.append(leicht_key)
    daten["selected_handicaps"] = selected
    if not abgeschlossen:
        _handicap_punkte_abbuchen(daten, handicap_name, gewaehrt_alt)
    if not abgeschlossen:
        _handicap_punkte_nachruecken(daten, setting)
    details = {
        "name": handicap_name,
        "leicht": leicht_key,
        "kosten": AUFSTIEG_KOSTEN_HANDICAP,
        "kosten_typ": "Aufstieg",
    }
    if volks_kopie:
        # Die leichte Stufe bleibt Abstammungs-Handicap (fällt beim Volk-Wechsel weg)
        volk_handicaps = daten["volk_effekte"]["handicaps"]
        volk_handicaps[volk_handicaps.index(handicap_name)] = leicht_key
        details["volk"] = True
    journal_eintrag(daten, "handicap_reduziert", details)
    return SpiellogikResponse(success=True, charakter_daten=daten)


HANDICAP_EINLOESE_KOSTEN = {"attribut": 2, "fertigkeit": 1, "talent": 2, "startgeld": 1}


@router.post("/handicap-punkte/einloesen", response_model=SpiellogikResponse)
def handicap_punkte_einloesen(req: SpiellogikRequest):
    daten = req.charakter_daten
    option = req.element_name or ""
    kosten = HANDICAP_EINLOESE_KOSTEN.get(option)
    if kosten is None:
        return SpiellogikResponse(
            success=False,
            message=f"Unbekannte Einlöse-Option '{option}' (gültig: attribut, fertigkeit, talent, startgeld)",
        )

    verbleibend = daten.get("verbleibende_handicap_punkte", 0)
    if verbleibend < kosten:
        return SpiellogikResponse(
            success=False,
            message=f"Nicht genug Handicap-Punkte ({kosten} benötigt, {verbleibend} verfügbar)",
            charakter_daten=daten,
        )

    daten["verbleibende_handicap_punkte"] = verbleibend - kosten
    if option == "talent":
        daten["verbleibende_talente"] = daten.get("verbleibende_talente", 0) + 1
    elif option == "startgeld":
        # 1 Punkt → zusätzliches Geld in Höhe des Startkapitals (SWAE)
        daten["startgeld_bonus_punkte"] = daten.get("startgeld_bonus_punkte", 0) + 1
    else:
        feld = "attributsteigerungen" if option == "attribut" else "fertigkeitssteigerungen"
        daten[f"verbleibende_{feld}"] = daten.get(f"verbleibende_{feld}", 0) + 1
        daten[f"maximale_{feld}"] = daten.get(f"maximale_{feld}", 0) + 1
    einloesungen = daten.setdefault("handicap_einloesungen", {})
    einloesungen[option] = einloesungen.get(option, 0) + 1
    return SpiellogikResponse(success=True, charakter_daten=daten)


def _einloesungen_anzahl(daten: dict, option: str) -> int:
    """Wie oft die Option eingelöst wurde. Bestandscharaktere ohne Zähler:
    beim Startgeld ist startgeld_bonus_punkte selbst der Zähler, bei
    Attribut/Fertigkeit lässt sich die Einlösung nicht rekonstruieren
    (maximale_* ändern auch Völker und die Startpunkte-Anpassung)."""
    einloesungen = daten.get("handicap_einloesungen") or {}
    if option in einloesungen:
        return einloesungen.get(option, 0)
    if option == "startgeld":
        return daten.get("startgeld_bonus_punkte", 0)
    return 0


@router.post("/handicap-punkte/zuruecknehmen", response_model=SpiellogikResponse)
def handicap_punkte_zuruecknehmen(req: SpiellogikRequest):
    """Gegenstück zu /handicap-punkte/einloesen: gibt eine noch nicht
    ausgegebene Einlösung zurück und erstattet die Handicap-Punkte."""
    daten = req.charakter_daten
    option = req.element_name or ""
    kosten = HANDICAP_EINLOESE_KOSTEN.get(option)
    if kosten is None or option == "talent":
        return SpiellogikResponse(
            success=False,
            message=f"Unbekannte Einlöse-Option '{option}' (gültig: attribut, fertigkeit, startgeld)",
        )

    anzahl = _einloesungen_anzahl(daten, option)
    if anzahl <= 0:
        return SpiellogikResponse(
            success=False,
            message="Für diese Option wurden keine Handicap-Punkte eingelöst",
            charakter_daten=daten,
        )

    if option == "startgeld":
        try:
            setting = load_setting(daten.get("active_setting_name", "SWAE"))
        except FileNotFoundError:
            setting = {}
        basis = startkapital_basis(setting, daten)
        verfuegbar, _ = verfuegbares_geld(daten, setting)
        if verfuegbar < basis:
            return SpiellogikResponse(
                success=False,
                message="Das eingelöste Startkapital ist bereits ausgegeben — zuerst Ausrüstung verkaufen",
                charakter_daten=daten,
            )
        daten["startgeld_bonus_punkte"] = daten.get("startgeld_bonus_punkte", 0) - 1
    else:
        feld = "attributsteigerungen" if option == "attribut" else "fertigkeitssteigerungen"
        if daten.get(f"verbleibende_{feld}", 0) < 1:
            bezeichnung = "Attributssteigerung" if option == "attribut" else "Fertigkeitspunkt"
            return SpiellogikResponse(
                success=False,
                message=f"Der eingelöste {bezeichnung} ist bereits ausgegeben — zuerst senken",
                charakter_daten=daten,
            )
        daten[f"verbleibende_{feld}"] = daten[f"verbleibende_{feld}"] - 1
        daten[f"maximale_{feld}"] = max(0, daten.get(f"maximale_{feld}", 0) - 1)

    daten["verbleibende_handicap_punkte"] = daten.get("verbleibende_handicap_punkte", 0) + kosten
    einloesungen = daten.setdefault("handicap_einloesungen", {})
    einloesungen[option] = anzahl - 1
    return SpiellogikResponse(success=True, charakter_daten=daten)


def _ist_pathfinder_setting(daten: dict) -> bool:
    return "pathfinder" in daten.get("active_setting_name", "").lower()


# SWPF-Grundregelwerk: "Alle Charaktere erhalten ein kostenloses Klassentalent
# (oder auf Wunsch ein Hintergrund- oder Expertentalent)."
PATHFINDER_KOSTENLOSE_KATEGORIEN = {"Klasse", "Hintergrund", "Experte"}


def _pathfinder_kostenlos_moeglich(daten: dict, talent_data: dict) -> bool:
    """Savage Pathfinder: bei der Erschaffung ist ein Klassen-, Hintergrund-
    oder Expertentalent kostenlos (Original: ist_pathfinder_kostenloses_talent /
    hat_bereits_kostenloses_pathfinder_talent)."""
    if daten.get("char_gen_completed") or not _ist_pathfinder_setting(daten):
        return False
    if talent_data.get("kategorie") not in PATHFINDER_KOSTENLOSE_KATEGORIEN:
        return False
    maximum = load_config("talent_config.json").get("kosten", {}).get("pathfinder_max_kostenlose", 1)
    return daten.get("pathfinder_kostenlose_talente_gewaehlt", 0) < maximum


def _talent_aufstiegskosten(daten: dict, talent_data: dict) -> float:
    """Aufstiege, die die Wahl dieses Talents kostet — gleiche Reihenfolge der
    Zahlungsquellen wie in talent_waehlen (kostenlos, freier Slot, Aufstieg)."""
    if not daten.get("char_gen_completed") or talent_data.get("kostenlos"):
        return 0
    if daten.get("verbleibende_talente", 0) > 0:
        return 0
    return AUFSTIEG_KOSTEN_TALENT


def _ist_talent_duplizierbar(talent_name: str, talent_data: dict) -> bool:
    """Mehrfachauswahl wie im Original: erlaubt (z. B. "Neue Mächte",
    "Machtpunkte", "Anhänger"), außer das Talent steht in der Sperrliste
    nicht_duplizierbare_talente der talent_config.json oder das Setting
    schließt es mit "mehrfach": false aus."""
    if talent_data.get("mehrfach") is False:
        return False
    gesperrt = load_config("talent_config.json").get("nicht_duplizierbare_talente", [])
    return talent_name not in gesperrt and talent_data.get("name", talent_name) not in gesperrt


@router.post("/talent/waehlen", response_model=SpiellogikResponse)
def talent_waehlen(req: SpiellogikRequest):
    daten = req.charakter_daten
    talent_name = req.element_name
    selected = daten.get("selected_talente", [])

    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
        setting_talente = setting.get("talente", {})
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    talent_data = setting_talente.get(talent_name)
    if not talent_data:
        return SpiellogikResponse(success=False, message=f"Talent '{talent_name}' nicht gefunden")
    if talent_data.get("aktiv") is False:
        return SpiellogikResponse(success=False, message=f"'{talent_name}' gibt es in diesem Setting nicht")

    if talent_name in selected and not _ist_talent_duplizierbar(talent_name, talent_data):
        return SpiellogikResponse(
            success=False, message=f"'{talent_name}' kann nicht mehrfach ausgewählt werden"
        )
    if auswahl_erschoepft(daten, talent_name, talent_data):
        return SpiellogikResponse(
            success=False, message=f"'{talent_name}': Es gibt für dich keine weitere Auswahl mehr"
        )

    # Rang des Kaufs: wird das Talent mit einem Aufstieg bezahlt, zählt der
    # Rang nach der Bezahlung (der 4. Aufstieg ist schon Fortgeschritten)
    aufstieg_kosten = _talent_aufstiegskosten(daten, talent_data)
    aktueller_rang = kauf_rang(daten, aufstieg_kosten)

    # Einmal pro Rang (z. B. "Machtpunkte"), ab Legendär beliebig oft
    if einmal_pro_rang_regel(talent_name) is not None and not req.ignoriere_pruefungen:
        if aktueller_rang != "Legendär" and aktueller_rang in talent_kopie_raenge(daten, talent_name):
            return SpiellogikResponse(
                success=False,
                message=f"'{talent_name}' wurde im Rang {aktueller_rang} bereits gewählt — "
                "nur einmal pro Rang (ab Legendär beliebig oft)",
                bestaetigung_moeglich=True,
            )

    # Rang-Gate gegen den Rang des Kaufs (bei der Erschaffung Anfänger);
    # wie im Original per Bestätigung überspringbar
    rang = talent_data.get("rang", "A")
    if not rang_erlaubt(rang, daten, aufstieg_kosten) and not req.ignoriere_pruefungen:
        return SpiellogikResponse(
            success=False,
            message=f"'{talent_name}' erfordert Rang {RANG_NAMEN.get(rang, rang)} — "
            f"der Charakter ist {aktueller_rang}",
            bestaetigung_moeglich=True,
        )

    fehlend = pruefe_voraussetzungen(talent_data, daten, setting_talente, setting.get("handicaps"), setting.get("voelker"))
    if fehlend and not req.ignoriere_pruefungen:
        return SpiellogikResponse(
            success=False,
            message=f"Voraussetzungen nicht erfüllt: {', '.join(fehlend)}",
            bestaetigung_moeglich=True,
        )

    # Verbotene Kombinationen (z. B. Reich + Arm) sind nicht überspringbar
    konflikt = talent_konflikt(talent_name, daten)
    if konflikt:
        return SpiellogikResponse(success=False, message=konflikt)

    # Bezahlung wie im Original: erst das kostenlose Pathfinder-Klassen-Talent,
    # dann freie Slots (Volks-Talent, eingelöste Punkte); während der
    # Erschaffung sonst 2 Handicap-Punkte, danach 1 Aufstieg
    talent_kosten = HANDICAP_EINLOESE_KOSTEN["talent"]
    abgeschlossen = daten.get("char_gen_completed", False)
    erfolgsmeldung = ""
    if talent_data.get("kostenlos"):
        zahlungsquelle = "kostenlos"
    elif _pathfinder_kostenlos_moeglich(daten, talent_data):
        zahlungsquelle = "pathfinder_kostenlos"
        daten["pathfinder_kostenlose_talente_gewaehlt"] = (
            daten.get("pathfinder_kostenlose_talente_gewaehlt", 0) + 1
        )
        erfolgsmeldung = f"'{talent_name}' als kostenloses Talent gewählt (Savage Pathfinder)"
    elif daten.get("verbleibende_talente", 0) > 0:
        zahlungsquelle = "slot"
        daten["verbleibende_talente"] = daten["verbleibende_talente"] - 1
    elif not abgeschlossen and daten.get("verbleibende_handicap_punkte", 0) >= talent_kosten:
        zahlungsquelle = "handicap_punkte"
        daten["verbleibende_handicap_punkte"] = daten["verbleibende_handicap_punkte"] - talent_kosten
    elif abgeschlossen and daten.get("verbleibende_aufstiege", 0) >= AUFSTIEG_KOSTEN_TALENT:
        zahlungsquelle = "aufstieg"
        daten["verbleibende_aufstiege"] = daten["verbleibende_aufstiege"] - AUFSTIEG_KOSTEN_TALENT
    elif abgeschlossen:
        return SpiellogikResponse(
            success=False,
            message="Kein Aufstieg verfügbar (Talent kostet 1 Aufstieg)",
            charakter_daten=daten,
        )
    else:
        return SpiellogikResponse(
            success=False,
            message=f"Kein Talent-Slot und keine {talent_kosten} Handicap-Punkte verfügbar — "
            "Handicaps wählen (max. 4 Punkte) oder ein Volk mit freiem Talent",
            charakter_daten=daten,
        )

    selected.append(talent_name)
    daten["selected_talente"] = selected
    # Zahlungsquelle je Kopie (Altbestand: einzelner String statt Liste)
    zahlungen = daten.setdefault("talent_zahlungen", {})
    bisherige = zahlungen.get(talent_name)
    bisherige = [bisherige] if isinstance(bisherige, str) else list(bisherige or [])
    zahlungen[talent_name] = bisherige + [zahlungsquelle]
    # Auto-Handicaps/-Talente/-Mächte und Attribut-Effekte (z. B. Berserker)
    wende_talent_effekte_an(daten, talent_name, talent_data)
    # Talente wie Kampfkünstler oder Wilde Klauen verleihen bzw. verbessern
    # natürliche Waffen im Inventar
    synchronisiere_natuerliche_waffen(daten, _setting_oder_none(daten))
    journal_details = {"name": talent_name}
    if zahlungsquelle == "aufstieg":
        journal_details["kosten"] = AUFSTIEG_KOSTEN_TALENT
        journal_details["kosten_typ"] = "Aufstieg"
    journal_eintrag(daten, "talent_hinzugefuegt", journal_details)
    return SpiellogikResponse(success=True, message=erfolgsmeldung, charakter_daten=daten)


def _kivy_import_zahlungsquelle(daten: dict, talent_name: str) -> str:
    """Zahlungsquelle für Talente ohne Zahlungsjournal (Kivy-Importe).

    Wie das Original beim Abwählen: ein Klassen-, Hintergrund- oder
    Expertentalent gibt zuerst das kostenlose Pathfinder-Talent frei, sonst
    wird ein Slot erstattet."""
    if _ist_pathfinder_setting(daten) and daten.get("pathfinder_kostenlose_talente_gewaehlt", 0) > 0:
        try:
            setting = _load_setting(daten.get("active_setting_name", "SWAE"), daten)
        except HTTPException:
            return "slot"
        talent_data = setting.get("talente", {}).get(talent_name) or {}
        if talent_data.get("kategorie") in PATHFINDER_KOSTENLOSE_KATEGORIEN:
            return "pathfinder_kostenlos"
    return "slot"


@router.post("/talent/entfernen", response_model=SpiellogikResponse)
def talent_entfernen(req: SpiellogikRequest):
    return _entfernen_geprueft(req, "talent_hinzugefuegt", _talent_entfernen)


def _talent_entfernen(req: SpiellogikRequest) -> SpiellogikResponse:
    daten = req.charakter_daten
    talent_name = req.element_name
    selected = daten.get("selected_talente", [])

    if talent_name not in selected:
        return SpiellogikResponse(success=False, message=f"'{talent_name}' ist nicht ausgewählt")

    # Volk-/Auto-Kopien sind einzeln — bei Mehrfachauswahl wird zuerst die
    # dazugekaufte Kopie entfernt, nur die letzte ist geschützt
    letzte_kopie = selected.count(talent_name) == 1

    if letzte_kopie and talent_name in daten.get("volk_effekte", {}).get("talente", []):
        return SpiellogikResponse(
            success=False,
            message=f"'{talent_name}' stammt vom gewählten Volk und kann nicht entfernt werden",
        )

    if letzte_kopie and ist_auto_element(daten, "talente", talent_name):
        return SpiellogikResponse(
            success=False,
            message=f"'{talent_name}' wurde automatisch durch ein anderes Talent gewährt "
            "und kann nur mit diesem entfernt werden",
        )

    entferne_letzte_talent_wahl(daten, talent_name)
    selected.remove(talent_name)
    daten["selected_talente"] = selected
    # Erstattung an die zuletzt genutzte Zahlungsquelle (Altbestand: String)
    zahlungen = daten.setdefault("talent_zahlungen", {})
    quellen = zahlungen.get(talent_name)
    quellen = [quellen] if isinstance(quellen, str) else list(quellen or [])
    quelle = quellen.pop() if quellen else _kivy_import_zahlungsquelle(daten, talent_name)
    if quellen:
        zahlungen[talent_name] = quellen
    else:
        zahlungen.pop(talent_name, None)
    if quelle == "kostenlos":
        pass
    elif quelle == "pathfinder_kostenlos":
        # Original: Zähler freigeben, keine Slot-/Punkte-Erstattung
        daten["pathfinder_kostenlose_talente_gewaehlt"] = max(
            0, daten.get("pathfinder_kostenlose_talente_gewaehlt", 0) - 1
        )
    elif quelle == "handicap_punkte":
        daten["verbleibende_handicap_punkte"] = (
            daten.get("verbleibende_handicap_punkte", 0) + HANDICAP_EINLOESE_KOSTEN["talent"]
        )
    elif quelle == "aufstieg":
        daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) + AUFSTIEG_KOSTEN_TALENT
    else:
        daten["verbleibende_talente"] = daten.get("verbleibende_talente", 0) + 1
    entferne_talent_effekte(daten, talent_name)
    synchronisiere_natuerliche_waffen(daten, _setting_oder_none(daten))
    if daten.get("char_gen_completed"):
        journal_eintrag_entfernen(daten, "talent_hinzugefuegt", talent_name)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/talent/wahl", response_model=SpiellogikResponse)
def talent_wahl(req: SpiellogikRequest):
    """Legt die Auswahl eines Talents fest (z. B. die drei Bevorzugten Mächte).

    Jederzeit änderbar; ersetzt die Wahl aller Kopien vollständig."""
    daten = req.charakter_daten
    setting = _setting_oder_none(daten) or {}
    fehler, ueberspringbar = setze_talent_wahl(
        daten, req.element_name or "", setting, req.wahlen or [], req.ignoriere_pruefungen
    )
    if fehler:
        return SpiellogikResponse(success=False, message=fehler, bestaetigung_moeglich=ueberspringbar)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/macht/waehlen", response_model=SpiellogikResponse)
def macht_waehlen(req: SpiellogikRequest):
    daten = req.charakter_daten
    macht_name = req.element_name
    selected = daten.get("selected_maechte", [])

    if macht_name in selected:
        return SpiellogikResponse(success=False, message=f"'{macht_name}' bereits ausgewählt")

    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    macht_data = setting.get("maechte", {}).get(macht_name)
    if not macht_data:
        return SpiellogikResponse(success=False, message=f"Macht '{macht_name}' nicht gefunden")
    if macht_data.get("aktiv") is False:
        return SpiellogikResponse(success=False, message=f"'{macht_name}' gibt es in diesem Setting nicht")

    erlaubt, ohne_rang, offene_wahl = machtliste(daten, setting.get("talente", {}))
    rang = macht_data.get("rang", "A")
    if macht_name not in ohne_rang and not rang_erlaubt(rang, daten) and not req.ignoriere_pruefungen:
        return SpiellogikResponse(
            success=False,
            message=f"'{macht_name}' erfordert Rang {RANG_NAMEN.get(rang, rang)} — "
            f"der Charakter ist {charakter_rang(daten)}",
            bestaetigung_moeglich=True,
        )

    slots, _ = macht_kapazitaet(daten, setting.get("talente", {}))
    if slots == 0:
        return SpiellogikResponse(
            success=False,
            message="Kein arkaner Hintergrund — zuerst ein AH-Talent wählen",
        )
    geschenkt = geschenkte_maechte(daten, setting.get("talente", {}))
    if sum(m not in geschenkt for m in selected) >= slots:
        return SpiellogikResponse(
            success=False,
            message=f"Alle Mächte-Slots belegt ({slots}) — z. B. Talent 'Neue Mächte' wählen",
            charakter_daten=daten,
        )

    elemente = fehlendes_element(daten, macht_data, setting.get("talente", {}))
    if elemente and not req.ignoriere_pruefungen:
        return SpiellogikResponse(
            success=False,
            message=f"'{macht_name}' gehört zum Element {' oder '.join(elemente)} — "
            "wähle erst dein Element beim Talent",
            bestaetigung_moeglich=True,
        )

    if erlaubt is not None and macht_name not in erlaubt and not req.ignoriere_pruefungen:
        grund = f"wähle erst '{offene_wahl}' beim Talent" if offene_wahl else "die Macht steht nicht auf deiner Zauberliste"
        return SpiellogikResponse(
            success=False,
            message=f"'{macht_name}' kannst du nicht lernen — {grund}",
            bestaetigung_moeglich=True,
        )

    selected.append(macht_name)
    daten["selected_maechte"] = selected
    journal_eintrag(daten, "macht_hinzugefuegt", {"name": macht_name})
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/macht/entfernen", response_model=SpiellogikResponse)
def macht_entfernen(req: SpiellogikRequest):
    return _entfernen_geprueft(req, "macht_hinzugefuegt", _macht_entfernen)


def _macht_entfernen(req: SpiellogikRequest) -> SpiellogikResponse:
    daten = req.charakter_daten
    macht_name = req.element_name
    selected = daten.get("selected_maechte", [])

    if macht_name not in selected:
        return SpiellogikResponse(success=False, message=f"'{macht_name}' ist nicht ausgewählt")

    if ist_auto_element(daten, "maechte", macht_name):
        return SpiellogikResponse(
            success=False,
            message=f"'{macht_name}' wurde automatisch durch ein Talent gewährt "
            "und kann nur mit diesem entfernt werden",
        )

    selected.remove(macht_name)
    daten["selected_maechte"] = selected
    entferne_auspraegungen(daten, macht_name)
    entferne_macht_aus_wahlen(daten, macht_name)
    if daten.get("char_gen_completed"):
        journal_eintrag_entfernen(daten, "macht_hinzugefuegt", macht_name)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/macht/auspraegungen", response_model=SpiellogikResponse)
def macht_auspraegungen(req: SpiellogikRequest):
    """Legt fest, welche Ausprägungen (z. B. DSA-Zauber) eine gewählte Macht hat.

    Jederzeit änderbar; ersetzt die bisherige Auswahl vollständig."""
    daten = req.charakter_daten
    macht_name = req.element_name
    if macht_name not in daten.get("selected_maechte", []):
        return SpiellogikResponse(success=False, message=f"'{macht_name}' ist nicht ausgewählt")

    setting = _setting_oder_none(daten)
    macht = ((setting or {}).get("maechte") or {}).get(macht_name)
    if not macht:
        return SpiellogikResponse(success=False, message=f"Macht '{macht_name}' nicht gefunden")

    setze_auspraegungen(daten, macht, macht_name, req.auswahl or [], req.eigene)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/erschaffung/abschliessen", response_model=SpiellogikResponse)
def erschaffung_abschliessen(req: SpiellogikRequest):
    daten = req.charakter_daten
    if daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False, message="Erschaffung ist bereits abgeschlossen", charakter_daten=daten
        )
    # Original: nur ein Hinweis, das Abschließen bleibt möglich
    hinweis = ""
    if _ist_pathfinder_setting(daten) and not daten.get("pathfinder_kostenlose_talente_gewaehlt", 0):
        hinweis = (
            " — Hinweis: das kostenlose Klassen-Talent (oder Hintergrund-/Expertentalent, "
            "Savage Pathfinder) wurde nicht gewählt"
        )
    daten["char_gen_completed"] = True
    return SpiellogikResponse(
        success=True,
        message="Erschaffung abgeschlossen — weitere Steigerungen kosten Aufstiege" + hinweis,
        charakter_daten=daten,
    )


@router.post("/erschaffung/oeffnen", response_model=SpiellogikResponse)
def erschaffung_oeffnen(req: SpiellogikRequest):
    daten = req.charakter_daten
    if not daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False, message="Erschaffung ist noch nicht abgeschlossen", charakter_daten=daten
        )
    daten["char_gen_completed"] = False
    return SpiellogikResponse(success=True, charakter_daten=daten)


def _setze_startpunkte(daten: dict, feld: str, standard: int, wert: int) -> None:
    """Setzt das Maximum und rechnet die Differenz wie im Original auf die
    verbleibenden Punkte an (nie unter 0), sodass bereits ausgegebene Punkte
    erhalten bleiben."""
    alt = daten.get(f"maximale_{feld}", standard)
    daten[f"maximale_{feld}"] = wert
    daten[f"verbleibende_{feld}"] = max(0, daten.get(f"verbleibende_{feld}", alt) + wert - alt)


@router.post("/startpunkte/setzen", response_model=SpiellogikResponse)
def startpunkte_setzen(req: SpiellogikRequest):
    """Passt die Start-Attributs-/Fertigkeitspunkte an (Original: Punkte-Popup
    der Charakterverwaltung). Nicht gesetzte Felder bleiben unverändert."""
    daten = req.charakter_daten
    if req.attributspunkte is None and req.fertigkeitspunkte is None:
        return SpiellogikResponse(
            success=False, message="Keine Punkte angegeben", charakter_daten=daten
        )
    if (req.attributspunkte or 0) < 0 or (req.fertigkeitspunkte or 0) < 0:
        return SpiellogikResponse(
            success=False, message="Punkte dürfen nicht negativ sein", charakter_daten=daten
        )
    if req.attributspunkte is not None:
        _setze_startpunkte(
            daten, "attributsteigerungen", START_ATTRIBUTSTEIGERUNGEN, req.attributspunkte
        )
    if req.fertigkeitspunkte is not None:
        _setze_startpunkte(
            daten, "fertigkeitssteigerungen", START_FERTIGKEITSSTEIGERUNGEN, req.fertigkeitspunkte
        )
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/startkapital/setzen", response_model=SpiellogikResponse)
def startkapital_setzen(req: SpiellogikRequest):
    """Passt Startkapital, Währung und Geld an (Original: Vermögens-Popup).
    Das Startkapital überschreibt das Setting-Startgeld; Multiplikatoren (Arm,
    Reich) und eingelöste Handicap-Punkte rechnen weiter darauf auf. betrag
    ist im Spiel erhaltenes (+) oder verlorenes (−) Geld."""
    daten = req.charakter_daten
    if req.startkapital is not None:
        if req.startkapital < 0:
            return SpiellogikResponse(
                success=False, message="Startkapital darf nicht negativ sein", charakter_daten=daten
            )
        daten["startkapital"] = req.startkapital
    if req.waehrung is not None:
        # leere Eingabe = zurück zur Setting-Währung
        if req.waehrung.strip():
            daten["waehrungseinheit"] = req.waehrung.strip()
        else:
            daten.pop("waehrungseinheit", None)
    if req.betrag:
        daten["geld_angepasst"] = daten.get("geld_angepasst", 0) + req.betrag
        # Verlieren nur bis 0 — wie beim Kaufen ("Nicht genug Geld")
        if req.betrag < 0:
            setting = _load_setting(daten.get("active_setting_name", ""), daten)
            verfuegbar, _ = verfuegbares_geld(daten, setting)
            if verfuegbar < 0:
                daten["geld_angepasst"] -= req.betrag
                return SpiellogikResponse(
                    success=False,
                    message=f"Nicht genug Geld ({-req.betrag:g} verlieren, "
                    f"{verfuegbar - req.betrag:g} verfügbar)",
                    charakter_daten=daten,
                )
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/aufstieg/hinzufuegen", response_model=SpiellogikResponse)
def aufstieg_hinzufuegen(req: SpiellogikRequest):
    daten = req.charakter_daten
    if not daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False,
            message="Aufstiege gibt es erst nach Abschluss der Erschaffung",
            charakter_daten=daten,
        )
    daten["aufstiege_gesamt"] = daten.get("aufstiege_gesamt", 0) + 1
    daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) + 1
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/aufstieg/entfernen", response_model=SpiellogikResponse)
def aufstieg_entfernen(req: SpiellogikRequest):
    daten = req.charakter_daten
    if daten.get("aufstiege_gesamt", 0) <= 0:
        return SpiellogikResponse(success=False, message="Keine Aufstiege vorhanden", charakter_daten=daten)
    if daten.get("verbleibende_aufstiege", 0) < 1:
        return SpiellogikResponse(
            success=False,
            message="Aufstieg bereits ausgegeben — zuerst Steigerungen zurücknehmen",
            charakter_daten=daten,
        )
    daten["aufstiege_gesamt"] = daten["aufstiege_gesamt"] - 1
    daten["verbleibende_aufstiege"] = daten["verbleibende_aufstiege"] - 1
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/aufstieg/rueckgaengig", response_model=SpiellogikResponse)
def aufstieg_rueckgaengig(req: SpiellogikRequest):
    """Nimmt einen beliebigen Eintrag des Steigerungs-Journals zurück
    (element_name = Eintrags-ID, Alt-Einträge ohne ID: "#<index>").

    Bricht die Rücknahme Voraussetzungen oder Rang späterer Talente/Mächte,
    wird abgelehnt — per Bestätigung (ignoriere_pruefungen) überspringbar."""
    daten = req.charakter_daten
    if not daten.get("char_gen_completed"):
        return SpiellogikResponse(
            success=False,
            message="Aufstiege lassen sich erst nach Abschluss der Erschaffung zurücknehmen",
            charakter_daten=daten,
        )
    index = finde_eintrag(daten, req.element_name)
    if index is None:
        return SpiellogikResponse(
            success=False, message="Journal-Eintrag nicht gefunden", charakter_daten=daten
        )
    return _journal_eintrag_zuruecknehmen(daten, index, req.ignoriere_pruefungen)


def _senken_per_journal(daten: dict, entry_type: str, name: str, ignoriere: bool) -> SpiellogikResponse:
    """Minus-Button nach der Erschaffung: nimmt die letzte mit Aufstiegen
    bezahlte Steigerung zurück. Werte aus der Erschaffung bleiben."""
    index = letzter_eintrag_index(daten, entry_type, name)
    if index is None:
        return SpiellogikResponse(
            success=False,
            message=f"{name}: keine mit Aufstiegen bezahlte Steigerung — "
            "Werte aus der Erschaffung lassen sich nur bei geöffneter Erschaffung senken",
            charakter_daten=daten,
        )
    return _journal_eintrag_zuruecknehmen(daten, index, ignoriere)


def _entfernen_geprueft(req: SpiellogikRequest, entry_type: str, entfernen) -> SpiellogikResponse:
    """Talent/Macht abwählen. Nach der Erschaffung läuft ein im Journal
    geführter Kauf über die Journal-Rücknahme; sonst wird zumindest geprüft,
    ob spätere Talente/Mächte davon abhängen."""
    daten = req.charakter_daten
    if not daten.get("char_gen_completed"):
        return entfernen(req)
    index = letzter_eintrag_index(daten, entry_type, req.element_name or "")
    if index is not None:
        return _journal_eintrag_zuruecknehmen(daten, index, req.ignoriere_pruefungen)
    vorher = copy.deepcopy(daten)
    ergebnis = entfernen(req)
    if not ergebnis.success:
        return ergebnis
    return _pruefe_abhaengigkeiten(vorher, ergebnis.charakter_daten, req.ignoriere_pruefungen) or ergebnis


def _pruefe_abhaengigkeiten(vorher: dict, nachher: dict, ignoriere: bool) -> SpiellogikResponse | None:
    """Ablehnung (mit unverändertem Charakter), wenn die Änderung spätere
    Talente oder Mächte ungültig macht; sonst None."""
    if ignoriere:
        return None
    setting = _setting_oder_none(nachher)
    if setting is None:
        return None
    konflikte = abhaengigkeits_konflikte(vorher, nachher, setting)
    if not konflikte:
        return None
    return SpiellogikResponse(
        success=False,
        message="Das verletzt Voraussetzungen späterer Aufstiege: "
        f"{'; '.join(konflikte)} — diese zuerst rückgängig machen",
        bestaetigung_moeglich=True,
        charakter_daten=vorher,
    )


def _wuerfel_senken(wert: int, modifier: int, minimum_modifier: int) -> tuple[int, int] | None:
    if wert == 12 and modifier > 0:
        return wert, modifier - 1
    if wert > 4:
        return wert - 2, modifier
    if wert == 4 and modifier > minimum_modifier:
        return 4, minimum_modifier
    return None


def _journal_eintrag_zuruecknehmen(daten: dict, index: int, ignoriere: bool) -> SpiellogikResponse:
    vorher = copy.deepcopy(daten)
    entries = list(journal_eintraege(daten))
    eintrag = entries[index]
    typ = eintrag.get("type")
    details = eintrag.get("details") or {}
    name = details.get("name") or ""
    erstattung = eintrag_aufstiegskosten(eintrag)

    def fehler(message: str) -> SpiellogikResponse:
        return SpiellogikResponse(success=False, message=message, charakter_daten=vorher)

    if typ == "attribut_steigerung":
        attr = daten.get("attribute", {}).get(name)
        neu = attr and _wuerfel_senken(attr.get("wert", 4), attr.get("modifier", 0), 0)
        if not neu:
            return fehler(f"{name} kann nicht weiter gesenkt werden")
        attr["wert"], attr["modifier"] = neu
    elif typ == "fertigkeit_steigerung":
        fert = daten.get("fertigkeiten", {}).get(name)
        if not fert:
            return fehler(f"Fertigkeit '{name}' nicht gefunden")
        wuerfel = fert.setdefault("wuerfel", {"value": 4, "modifier": -2})
        minimum = 0 if fert.get("grundfertigkeit") else -2
        neu = _wuerfel_senken(wuerfel.get("value", 4), wuerfel.get("modifier", 0), minimum)
        if not neu:
            return fehler(f"{name} kann nicht weiter gesenkt werden")
        wuerfel["value"], wuerfel["modifier"] = neu
        if neu == (4, -2):
            fert["ausgewaehlt"] = False
    elif typ in ("talent_hinzugefuegt", "macht_hinzugefuegt"):
        entfernen = _talent_entfernen if typ == "talent_hinzugefuegt" else _macht_entfernen
        ergebnis = entfernen(SpiellogikRequest(charakter_daten=daten, element_name=name))
        if not ergebnis.success:
            return fehler(ergebnis.message)
        # Der Request arbeitet auf einer Kopie des Dicts
        daten = ergebnis.charakter_daten
        # Die Erstattung (Aufstieg, Slot, ...) erledigt das Abwählen selbst
        erstattung = 0
    elif typ == "handicap_hinzugefuegt":
        # Rücknahme wie ein Abwählen während der Erschaffung (Punkte zurück,
        # kein Aufstieg fällig)
        daten["char_gen_completed"] = False
        ergebnis = handicap_entfernen(SpiellogikRequest(charakter_daten=daten, element_name=name))
        if not ergebnis.success:
            return fehler(ergebnis.message)
        daten = ergebnis.charakter_daten
        daten["char_gen_completed"] = True
    elif typ == "handicap_entfernt":
        konflikt = handicap_konflikt(name, daten)
        if konflikt:
            return fehler(konflikt)
        daten.setdefault("selected_handicaps", []).append(name)
        if details.get("volk"):
            daten.setdefault("volk_effekte", {}).setdefault("handicaps", []).append(name)
        gewaehrt_map = daten.get("handicap_punkte_gewaehrt", {})
        if name in gewaehrt_map and details.get("punkte") is not None and not details.get("volk"):
            gewaehrt_map[name] += details["punkte"]
    elif typ == "handicap_reduziert":
        leicht = details.get("leicht") or _leichtes_gegenstueck(daten, name)
        selected = daten.get("selected_handicaps", [])
        if not leicht or leicht not in selected:
            return fehler(f"Leichte Stufe von '{name}' ist nicht mehr ausgewählt")
        selected.reverse()
        selected.remove(leicht)
        selected.reverse()
        selected.append(name)
        volk_handicaps = daten.get("volk_effekte", {}).get("handicaps", [])
        if details.get("volk") and leicht in volk_handicaps:
            volk_handicaps[volk_handicaps.index(leicht)] = name
    else:
        return fehler("Dieser Eintrag kann nicht rückgängig gemacht werden")

    daten["verbleibende_aufstiege"] = daten.get("verbleibende_aufstiege", 0) + erstattung
    daten.setdefault("steigerungs_journal", {})["entries"] = entferne_journal_eintrag(entries, index)
    aktualisiere_raenge(daten, index)

    abgelehnt = _pruefe_abhaengigkeiten(vorher, daten, ignoriere)
    if abgelehnt:
        return abgelehnt
    return SpiellogikResponse(success=True, charakter_daten=daten)


def _leichtes_gegenstueck(daten: dict, handicap_name: str) -> str | None:
    """Alt-Einträge ohne gespeichertes Gegenstück: wie /handicap/reduzieren suchen."""
    setting = _setting_oder_none(daten) or {}
    handicaps = setting.get("handicaps", {})
    basis_name = handicaps.get(handicap_name, {}).get("name", handicap_name)
    return next(
        (
            key
            for key, hd in handicaps.items()
            if hd.get("name") == basis_name and str(hd.get("stufe", "")).lower() == "leicht"
        ),
        None,
    )


@router.post("/setting/wechseln", response_model=SpiellogikResponse)
def setting_wechseln(req: SpiellogikRequest):
    daten = req.charakter_daten
    neues_setting = req.element_name or ""

    if neues_setting == daten.get("active_setting_name"):
        return SpiellogikResponse(
            success=False,
            message=f"Setting '{neues_setting}' ist bereits aktiv",
            charakter_daten=daten,
        )

    char_name = daten.get("profil_daten", {}).get("Name", "")
    try:
        neu = initialisiere_charakter_daten(char_name, neues_setting)
    except FileNotFoundError:
        return SpiellogikResponse(success=False, message=f"Setting '{neues_setting}' nicht gefunden")

    # Profil bleibt erhalten, alles Settingspezifische (Attribute, Fertigkeiten,
    # Selektionen, Punkte) wird neu aufgebaut
    neu["profil_daten"] = daten.get("profil_daten", neu["profil_daten"])
    return SpiellogikResponse(
        success=True,
        message=f"Setting gewechselt zu '{neues_setting}' — Eigenschaften und Auswahl wurden zurückgesetzt",
        charakter_daten=neu,
    )


@router.post("/volk/waehlen", response_model=SpiellogikResponse)
def volk_waehlen(req: SpiellogikRequest):
    daten = req.charakter_daten
    volk_name = req.element_name
    setting_name = daten.get("active_setting_name", "SWAE")

    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")

    volk_data = setting.get("voelker", {}).get(volk_name)
    if not volk_data:
        return SpiellogikResponse(success=False, message=f"Volk '{volk_name}' nicht gefunden")

    daten = wende_volk_an(daten, volk_name, volk_data, setting)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/volk/wahl", response_model=SpiellogikResponse)
def volk_wahl(req: SpiellogikRequest):
    """Löst eine Wahlmöglichkeit des gewählten Volkes ein.

    Kern-Wahl (z. B. Halbelf: freies Talent ODER Attribut): element_name ist
    "talent", "fertigkeitspunkte" oder ein Attributname. Spezial-Wahlen
    (heimlich, magieaffin, attribut_schwaeche, ...) nutzen das Format
    "wahl_id:auswahl", z. B. "heimlich:Diebeskunst" oder
    "magieaffin:AH (Magie)"."""
    daten = req.charakter_daten
    element = req.element_name or ""
    wahl_id, sep, auswahl = element.partition(":")
    if sep:
        setting_name = daten.get("active_setting_name", "SWAE")
        try:
            setting = _load_setting(setting_name, daten)
        except HTTPException:
            return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")
        ok, message = wende_volk_spezialwahl_an(daten, setting, wahl_id.strip(), auswahl.strip())
    else:
        ok, message = wende_volk_wahl_an(daten, element)
    if not ok:
        return SpiellogikResponse(success=False, message=message, charakter_daten=daten)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/ausruestung/kaufen", response_model=SpiellogikResponse)
def ausruestung_kaufen(req: SpiellogikRequest):
    daten = req.charakter_daten
    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")
    ok, message = kaufe_ausruestung(daten, setting, req.element_name or "", req.menge, req.preis)
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


@router.post("/ausruestung/verkaufen", response_model=SpiellogikResponse)
def ausruestung_verkaufen(req: SpiellogikRequest):
    daten = req.charakter_daten
    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")
    ok, message = verkaufe_ausruestung(daten, setting, req.element_name or "", req.menge, req.preis)
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


@router.post("/ausruestung/anlegen", response_model=SpiellogikResponse)
def ausruestung_anlegen(req: SpiellogikRequest):
    return _ausruestung_angelegt(req, True)


@router.post("/ausruestung/ablegen", response_model=SpiellogikResponse)
def ausruestung_ablegen(req: SpiellogikRequest):
    return _ausruestung_angelegt(req, False)


def _ausruestung_angelegt(req: SpiellogikRequest, angelegt: bool) -> SpiellogikResponse:
    daten = req.charakter_daten
    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")
    ok, message = setze_angelegt(daten, setting, req.element_name or "", angelegt)
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


def _mit_setting(req: SpiellogikRequest, aktion) -> SpiellogikResponse:
    """Führt aktion(daten, setting, element) aus; lädt vorher das Setting."""
    daten = req.charakter_daten
    setting_name = daten.get("active_setting_name", "SWAE")
    try:
        setting = _load_setting(setting_name, daten)
    except HTTPException:
        return SpiellogikResponse(success=False, message=f"Setting '{setting_name}' nicht gefunden")
    ok, message = aktion(daten, setting, req.element_name or "")
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


@router.post("/cyberware/installieren", response_model=SpiellogikResponse)
def cyberware_installieren(req: SpiellogikRequest):
    def aktion(daten, setting, element):
        geld, _ = verfuegbares_geld(daten, setting)
        return cyberware.installiere(daten, setting, element, geld, req.preis, req.konfiguration)

    return _mit_setting(req, aktion)


@router.post("/cyberware/deinstallieren", response_model=SpiellogikResponse)
def cyberware_deinstallieren(req: SpiellogikRequest):
    return _mit_setting(req, lambda d, s, e: cyberware.deinstalliere(d, s, e, req.preis))


@router.post("/cyberware/aktivieren", response_model=SpiellogikResponse)
def cyberware_aktivieren(req: SpiellogikRequest):
    daten = req.charakter_daten
    ok, message = cyberware.setze_aktiv(daten, req.element_name or "", True)
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


@router.post("/cyberware/deaktivieren", response_model=SpiellogikResponse)
def cyberware_deaktivieren(req: SpiellogikRequest):
    daten = req.charakter_daten
    ok, message = cyberware.setze_aktiv(daten, req.element_name or "", False)
    return SpiellogikResponse(success=ok, message=message, charakter_daten=daten)


@router.post("/cyberware/nebenwirkung", response_model=SpiellogikResponse)
def cyberware_nebenwirkung(req: SpiellogikRequest):
    return _mit_setting(req, lambda d, s, e: cyberware.wuerfle_nebenwirkung(d, s))


@router.post("/cyberware/nebenwirkung-entfernen", response_model=SpiellogikResponse)
def cyberware_nebenwirkung_entfernen(req: SpiellogikRequest):
    daten = req.charakter_daten
    liste = daten.get("cyberware_nebenwirkungen", [])
    try:
        index = int(req.element_name or "")
        liste.pop(index)
    except (ValueError, IndexError):
        return SpiellogikResponse(success=False, message="Ungültiger Nebenwirkungs-Index", charakter_daten=daten)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/superkraft/stufe", response_model=SpiellogikResponse)
def superkraft_stufe(req: SpiellogikRequest):
    return _mit_setting(req, lambda d, s, e: superkraefte.setze_machtstufe(d, s, e))


@router.post("/superkraft/waehlen", response_model=SpiellogikResponse)
def superkraft_waehlen(req: SpiellogikRequest):
    return _mit_setting(req, lambda d, s, e: superkraefte.waehle_kraft(d, s, e))


@router.post("/superkraft/entfernen", response_model=SpiellogikResponse)
def superkraft_entfernen(req: SpiellogikRequest):
    return _mit_setting(req, lambda d, s, e: superkraefte.entferne_kraft(d, e))


@router.post("/superkraft/punkte", response_model=SpiellogikResponse)
def superkraft_punkte(req: SpiellogikRequest):
    """element_name: "Kraftname:Punkte", z. B. "Fliegen:8"."""

    def aktion(daten, setting, element):
        name, sep, punkte = element.rpartition(":")
        if not sep or not punkte.lstrip("-").isdigit():
            return False, 'Format: "Kraftname:Punkte"'
        return superkraefte.setze_punkte(daten, setting, name.strip(), int(punkte))

    return _mit_setting(req, aktion)


@router.post("/superkraft/modifikator", response_model=SpiellogikResponse)
def superkraft_modifikator(req: SpiellogikRequest):
    """element_name: "Kraftname:Modifikator" — wählt ab oder an (Toggle)."""

    def aktion(daten, setting, element):
        name, sep, mod = element.partition(":")
        if not sep or not mod.strip():
            return False, 'Format: "Kraftname:Modifikator"'
        return superkraefte.toggle_modifikator(daten, setting, name.strip(), mod.strip())

    return _mit_setting(req, aktion)


_BERECHNE_STATS = ("parade", "robustheit", "bewegungsweite", "groesse", "bennys", "traglast_kg", "panzerung")


def _sammle_effekt_boni(daten: dict, setting: dict) -> dict:
    """Summiert Boni aus Talenten, Handicaps (abgeleitete_effekte.json) und Volk."""
    cfg = load_config("abgeleitete_effekte.json")
    boni = {stat: 0 for stat in _BERECHNE_STATS}

    # Talente: additiv; innerhalb einer nicht_kumulativ_gruppe zählt nur das Maximum
    gruppen: dict[str, dict[str, int]] = {}
    for talent in daten.get("selected_talente", []):
        effekt = cfg.get("talente", {}).get(talent)
        if not effekt:
            continue
        effekt = dict(effekt)
        gruppe = effekt.pop("nicht_kumulativ_gruppe", None)
        bedingung = effekt.pop("bedingung", None)
        if bedingung == "keine_getragene_ruestung" and traegt_ruestung(daten, setting):
            continue
        ziel = gruppen.setdefault(gruppe, {}) if gruppe else None
        for stat, wert in effekt.items():
            if stat not in boni:
                continue
            if ziel is not None:
                ziel[stat] = max(ziel.get(stat, 0), wert)
            else:
                boni[stat] += wert
    for gruppe_boni in gruppen.values():
        for stat, wert in gruppe_boni.items():
            boni[stat] += wert

    # Handicaps: Lookup über Stufe aus dem Setting (oder alle_stufen)
    setting_handicaps = setting.get("handicaps", {})
    setting_name = daten.get("active_setting_name", "")
    for handicap in daten.get("selected_handicaps", []):
        # Setting-Namen tragen die Stufe teils als Suffix ("Langsam_leicht"),
        # die Effekt-Config führt den Basisnamen mit Stufen-Keys
        basis, stufe = handicap, None
        if handicap.endswith(("_leicht", "_schwer")):
            basis, stufe = handicap[:-7], handicap[-6:]
        stufen_effekte = cfg.get("handicaps", {}).get(basis)
        if not stufen_effekte:
            continue
        if stufe is None:
            stufe = setting_handicaps.get(handicap, {}).get("stufe", "leicht").lower()
        # Gleichnamige Handicaps bedeuten je nach Setting Verschiedenes
        stufen_effekte = (stufen_effekte.get("pro_setting") or {}).get(setting_name) or stufen_effekte
        effekt = stufen_effekte.get(stufe) or stufen_effekte.get("alle_stufen") or {}
        for stat, wert in effekt.items():
            if stat in boni:
                boni[stat] += wert

    # Volk: Boni stehen strukturiert im effects-Objekt des gewählten Volkes.
    # Alt-Format aus der Kivy-App speichert {volk_name: bool} statt Volk-Daten.
    for volk_data in daten.get("voelker_selected", {}).values():
        if not isinstance(volk_data, dict):
            continue
        effekte = volk_data.get("effects") or {}
        boni["bewegungsweite"] += effekte.get("bewegungsweite_bonus", 0)
        boni["robustheit"] += effekte.get("robustheit_bonus", 0)
        boni["groesse"] += effekte.get("groesse_modifikator", 0)
        boni["parade"] += effekte.get("parade_bonus", 0)
        boni["panzerung"] += effekte.get("panzerung_bonus", 0)

    for stat, wert in rippers.rippertech_boni(daten, setting).items():
        boni[stat] += wert

    return boni


@router.post("/berechne")
def berechne_abgeleitete_werte(req: SpiellogikRequest):
    daten = req.charakter_daten

    try:
        setting = load_setting(daten.get("active_setting_name", ""))
    except FileNotFoundError:
        setting = {}
    setting = wende_setting_overrides_an(setting, daten)

    kon_wert = daten.get("attribute", {}).get("Konstitution", {}).get("wert", 4)
    kaempfen = daten.get("fertigkeiten", {}).get("Kämpfen", {})
    kaempfen_wuerfel = kaempfen.get("wuerfel", {"value": 4, "modifier": -2})
    kaempfen_ungelernt = kaempfen_wuerfel.get("modifier", 0) == -2
    kaempfen_wert = 0 if kaempfen_ungelernt else kaempfen_wuerfel.get("value", 4)

    boni = _sammle_effekt_boni(daten, setting)
    macht_slots, machtpunkte = macht_kapazitaet(daten, setting.get("talente", {}))
    # Volks-Mächte (Eigenart "Macht" einer eigenen Abstammung) belegen eigene Slots
    macht_slots += len(geschenkte_maechte(daten, setting.get("talente", {})))

    cyber_aktiv = cyberware.ist_cyberware_setting(daten.get("active_setting_name", ""))
    cyber_boni = (
        cyberware.stat_boni(daten, setting)
        if cyber_aktiv
        else {"robustheit": 0, "bewegungsweite": 0, "groesse": 0, "panzerung": 0, "traglast_kg": 0}
    )

    groesse = boni["groesse"] + cyber_boni["groesse"]
    malus = ruestung_malus(daten, setting)
    panzerung = panzerung_torso(daten, setting) + cyber_boni["panzerung"] + boni["panzerung"]
    parade = (
        2
        + (kaempfen_wert // 2)
        + boni["parade"]
        + schild_parade(daten, setting)
        + angelegte_waffen_parade(daten, setting)
    )
    # Größe und Torso-Panzerung fließen nach SWAE in die Robustheit ein
    robustheit = 2 + (kon_wert // 2) + boni["robustheit"] + cyber_boni["robustheit"] + groesse + panzerung
    bewegungsweite = 6 + boni["bewegungsweite"] + cyber_boni["bewegungsweite"]
    bennys = 3 + boni["bennys"]
    geld_verfuegbar, geld_gesamt = verfuegbares_geld(daten, setting)
    # Währung: Charakter-Override, sonst Setting (nicht jedes Setting pflegt sie)
    setting_waehrung = setting.get("waehrung")
    waehrung = daten.get("waehrungseinheit") or (
        setting_waehrung if isinstance(setting_waehrung, str) else ""
    )

    extra: dict = {}
    if cyber_aktiv:
        aktuell = cyberware.stress_aktuell(daten, setting)
        limit = cyberware.stresslimit(daten, setting)
        extra["cyberware"] = {
            "stress": aktuell,
            "stresslimit": limit,
            "stress_maximum": cyberware.stress_maximum(daten, setting),
            "ueber_limit": max(0, aktuell - limit),
        }
    if superkraefte.ist_superkraefte_setting(setting):
        budget = superkraefte.skp_budget(daten, setting)
        ausgegeben = superkraefte.skp_ausgegeben(daten)
        extra["superkraefte"] = {
            "stufe": daten.get("superkraft_stufe", superkraefte.STANDARD_STUFE),
            "budget": budget,
            "ausgegeben": ausgegeben,
            "verbleibend": budget - ausgegeben,
            "kraftobergrenze": superkraefte.kraftobergrenze(daten, setting),
            "talent_gewaehlt": superkraefte.hat_superkraefte_talent(daten),
        }

    zusatzwerte = rippers.zusatzwerte(daten, setting)
    if zusatzwerte:
        extra["zusatzwerte"] = zusatzwerte
    erlaubt, _, _ = machtliste(daten, setting.get("talente", {}))
    if erlaubt is not None:
        extra["machtliste"] = sorted(erlaubt)

    return {
        **extra,
        "parade": parade,
        "robustheit": robustheit,
        "bewegungsweite": bewegungsweite,
        "groesse": groesse,
        "bennys": bennys,
        "panzerung": panzerung,
        "ruestung_mindeststaerke": ruestung_mindeststaerke(daten, setting),
        "schild_mindeststaerke": schild_mindeststaerke(daten, setting),
        "ruestung_malus": malus,
        "ruestung_malus_ziele": ruestung_malus_ziele(daten, setting) if malus else [],
        "vermoegen": geld_verfuegbar,
        "startkapital_gesamt": geld_gesamt,
        "startkapital_basis": startkapital_basis(setting, daten),
        "waehrung": waehrung,
        "traglast": traglast_kg(daten, boni["traglast_kg"] + cyber_boni["traglast_kg"]),
        "gesamtgewicht": gesamtgewicht(daten, setting),
        "machtpunkte": machtpunkte,
        "gebundene_machtpunkte": gebundene_machtpunkte(daten, setting.get("talente", {})),
        "verbleibende_maechte": max(0, macht_slots - len(daten.get("selected_maechte", []))),
        "verbleibende_attributsteigerungen": daten.get("verbleibende_attributsteigerungen", 5),
        "verbleibende_fertigkeitssteigerungen": daten.get("verbleibende_fertigkeitssteigerungen", 12),
        "verbleibende_handicap_punkte": daten.get("verbleibende_handicap_punkte", 0),
        "verbleibende_talente": daten.get("verbleibende_talente", 0),
        "verbleibende_aufstiege": daten.get("verbleibende_aufstiege", 0),
        "aufstiege_gesamt": daten.get("aufstiege_gesamt", 0),
        "rang": charakter_rang(daten),
    }


@router.post("/statblock")
def statblock(req: SpiellogikRequest):
    """Kompakter Text-Statblock des Charakters (SWADE-Stil, wie im Original)."""
    daten = req.charakter_daten
    try:
        setting = load_setting(daten.get("active_setting_name", ""))
    except FileNotFoundError:
        setting = {}
    setting = wende_setting_overrides_an(setting, daten)
    werte = berechne_abgeleitete_werte(req)
    return {"statblock": generiere_statblock(daten, setting, werte)}


@router.post("/kampfprofil")
def kampfprofil(req: SpiellogikRequest):
    """Kampfrelevante Werte für den Kampfsimulator (Parade, Robustheit, Waffen, ...)."""
    daten = req.charakter_daten
    try:
        setting = load_setting(daten.get("active_setting_name", ""))
    except FileNotFoundError:
        setting = {}
    setting = wende_setting_overrides_an(setting, daten)
    werte = berechne_abgeleitete_werte(req)
    return generiere_kampfprofil(daten, setting, werte)


@router.post("/charakterbogen")
def charakterbogen(req: CharakterbogenRequest):
    """Kompletter Charakterbogen als HTML-Dokument (wie im Original)."""
    daten = req.charakter_daten
    try:
        setting = load_setting(daten.get("active_setting_name", ""))
    except FileNotFoundError:
        setting = {}
    setting = wende_setting_overrides_an(setting, daten)
    werte = berechne_abgeleitete_werte(req)
    bild = charakterbild.lade(req.bild_id, "gross")
    return {"html": generiere_charakterbogen(daten, setting, werte, req.printer_friendly, bild)}


@router.post("/charakterbogen/pdf")
def charakterbogen_pdf(req: CharakterbogenRequest):
    """Kompletter Charakterbogen als PDF-Dokument (DIN A4, reportlab)."""
    daten = req.charakter_daten
    try:
        setting = load_setting(daten.get("active_setting_name", ""))
    except FileNotFoundError:
        setting = {}
    setting = wende_setting_overrides_an(setting, daten)
    werte = berechne_abgeleitete_werte(req)
    bild = charakterbild.lade(req.bild_id, "gross")
    pdf = generiere_charakterbogen_pdf(daten, setting, werte, req.printer_friendly, bild)

    name = daten.get("profil_daten", {}).get("Name") or "charakter"
    dateiname = f"{name}.pdf"
    ascii_name = dateiname.encode("ascii", "ignore").decode("ascii") or "charakter.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"{ascii_name}\"; "
                f"filename*=UTF-8''{quote(dateiname)}"
            )
        },
    )


@router.post("/talente/verfuegbar")
def talente_verfuegbar(req: SpiellogikRequest):
    """Namen aller Talente, deren Rang und Voraussetzungen der Charakter
    aktuell erfüllt (Original: Filter "Nur verfügbare Talente")."""
    daten = req.charakter_daten
    setting = _load_setting(daten.get("active_setting_name", "SWAE"), daten)
    setting_talente = setting.get("talente", {})
    verfuegbar = [
        name
        for name, talent in setting_talente.items()
        if talent.get("aktiv") is not False
        and rang_erlaubt(talent.get("rang", "A"), daten, _talent_aufstiegskosten(daten, talent))
        and not pruefe_voraussetzungen(talent, daten, setting_talente, setting.get("handicaps"), setting.get("voelker"))
    ]
    return {"verfuegbar": verfuegbar}


@router.get("/talente/mehrfach")
def talente_mehrfach():
    """Talente, die laut Regeln ausdrücklich mehrfach gewählt werden dürfen
    (z. B. "Neue Mächte", "Machtpunkte") — die UI bietet dafür "+"/"−" an."""
    return {"mehrfach_waehlbar": load_config("talent_config.json").get("mehrfach_waehlbare_talente", [])}


@router.get("/handicaps/mehrfach")
def handicaps_mehrfach():
    """Ziel-Handicaps (Phobie, Schwur, Feind, ...), die mehrfach gewählt werden
    dürfen — Basisnamen, gelten für leichte und schwere Variante."""
    return {
        "mehrfach_waehlbar": load_config("handicap_config.json").get("mehrfach_waehlbare_handicaps", [])
    }


@router.post("/element/speichern", response_model=SpiellogikResponse)
def element_speichern(req: SettingElementRequest):
    """Legt ein Setting-Element an oder bearbeitet es (Original: Element-Popups).

    Die Änderung landet in charakter_daten["setting_overrides"] und gilt nur
    für diesen Charakter."""
    daten = req.charakter_daten
    setting = _load_setting(daten.get("active_setting_name", "SWAE"))
    ok, meldung = speichere_element(
        daten, setting, req.element_typ, req.element_name or "", req.element_daten or {}, req.alter_name
    )
    if not ok:
        return SpiellogikResponse(success=False, message=meldung)
    return SpiellogikResponse(success=True, charakter_daten=daten)


@router.post("/element/loeschen", response_model=SpiellogikResponse)
def element_loeschen(req: SettingElementRequest):
    """Entfernt ein Setting-Element für diesen Charakter (native Elemente
    werden über die geloescht-Liste ausgeblendet, eigene ganz entfernt)."""
    daten = req.charakter_daten
    setting = _load_setting(daten.get("active_setting_name", "SWAE"))
    ok, meldung = loesche_element(daten, setting, req.element_typ, req.element_name or "")
    if not ok:
        return SpiellogikResponse(success=False, message=meldung)
    return SpiellogikResponse(success=True, charakter_daten=daten)
