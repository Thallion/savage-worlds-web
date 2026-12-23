"""Kampfprofil für den Kampfsimulator (Frontend: src/kampf).

Liefert die kampfrelevanten Werte eines Charakters in kompakter Form:

    {
        "name": "Amiri",
        "attribute": {"Stärke": "W10", ...},
        "fertigkeiten": {"Kämpfen": "W8", ...},       # nur gelernte
        "parade": 6,
        "robustheit": 7,                              # ohne Panzerung
        "panzerung": 1,
        "bennys": 3,
        "waffen": [{"name": ..., "fertigkeit": ..., "schaden": ..., "pb": ...,
                    "mindeststaerke": ..., "reichweite": ..., "parade": ...}],
        "talente": [...],                             # inkl. Abstammungs-Talente
        "handicaps": [...],                           # "Name" bzw. "Name (schwer)"
        "groesse": 0,
    }

Parade, Robustheit, Panzerung und Bennys stammen aus /spiellogik/berechne,
damit Talent-, Handicap-, Volks- und Cyberware-Boni identisch zum
Charakterbogen einfließen. Die Robustheit wird ohne Panzerung geliefert,
weil der Simulator Panzerbrechend (PB) gegen die Panzerung verrechnet.
"""

import re

from app.services.ausruestung import angelegte_waffen_parade, malus_fuer, waffen_parade
from app.services.statblock import _basisname
from app.services.volk_effekte import gewaehltes_volk
from app.services.volk_wahlen import arkane_fertigkeit_aus_ah

UNGELERNT_MODIFIKATOR = -2
WAFFEN_KATEGORIE = "Waffe"
WAFFENTYP_FERNKAMPF = "Fernkampf"
FERTIGKEIT_NAHKAMPF = "Kämpfen"
FERTIGKEIT_FERNKAMPF = "Schießen"


def _wuerfel(wert: int, modifier: int = 0) -> str:
    if modifier:
        return f"W{wert}{modifier:+d}"
    return f"W{wert}"


def _zahl(wert) -> int:
    """Wandelt Katalogangaben wie "2", 2 oder "-" in eine Ganzzahl."""
    try:
        return int(str(wert).replace("–", "-").replace("−", "-"))
    except (TypeError, ValueError):
        return 0


def _seiten(wuerfel) -> int:
    """Seitenzahl aus einer Angabe wie "W8"; 0 bei "-" oder fehlender Angabe."""
    text = str(wuerfel or "").strip().upper().lstrip("WD")
    return _zahl(text.split("+")[0].split("-")[0]) if text else 0


def _attribute(daten: dict, werte: dict) -> dict[str, str]:
    return {
        name: _wuerfel(attr.get("wert", 4), attr.get("modifier", 0) + malus_fuer(werte, name))
        for name, attr in daten.get("attribute", {}).items()
    }


def _fertigkeiten(daten: dict, werte: dict) -> dict[str, str]:
    gelernt = {}
    for name, fert in daten.get("fertigkeiten", {}).items():
        wuerfel = fert.get("wuerfel", {})
        if wuerfel.get("modifier", 0) == UNGELERNT_MODIFIKATOR:
            continue
        gelernt[name] = _wuerfel(
            wuerfel.get("value", 4), wuerfel.get("modifier", 0) + malus_fuer(werte, name)
        )
    return gelernt


_STUFE = re.compile(r"(?:_|\()\s*(leicht|schwer)")


def _mit_stufe(eintrag: str) -> str:
    """Handicap normalisiert, die Stufe bleibt erhalten: "Dünnhäutig_schwer"
    und "Dünnhäutig (schwer: ...)" werden zu "Dünnhäutig (schwer)" — der
    Simulator wertet bei einigen Handicaps die Stufe aus."""
    name = _basisname(eintrag)
    treffer = _STUFE.search(eintrag)
    return f"{name} ({treffer.group(1)})" if name and treffer else name


def _handicap(eintrag: str, setting_handicaps: dict) -> str:
    """Setting-Handicaps mit Anzeigenamen und Stufe aus dem Katalog:
    "Behindernde_Rüstung_schwer" wird zu "Behindernde Rüstung (schwer)"."""
    handicap = setting_handicaps.get(eintrag)
    if not handicap:
        return _mit_stufe(eintrag)
    name = _basisname(handicap.get("name") or eintrag)
    treffer = _STUFE.search(eintrag)
    stufe = treffer.group(1) if treffer else str(handicap.get("stufe") or "").lower()
    return f"{name} ({stufe})" if stufe in ("leicht", "schwer") else name


def _merkmale(daten: dict, setting: dict, feld: str) -> list[str]:
    """Gewählte Talente bzw. Handicaps plus die der Abstammung, normalisiert."""
    katalog = setting.get(feld, {})
    if feld == "talente":
        # Setting-Talente behalten ihren vollen Namen ("AH (Geode)");
        # nur Freitext-Einträge werden auf den Basisnamen gekürzt
        namen = [e if e in katalog else _basisname(e) for e in daten.get("selected_talente", [])]
        normalisiere = _basisname
    else:
        namen = [_handicap(e, katalog) for e in daten.get("selected_handicaps", [])]
        normalisiere = _mit_stufe
    # Die Freitext-Liste des Volks nur ergänzen, wenn seine Effekte nicht
    # schon als Auto-Talente/-Handicaps in der Auswahl stehen
    _, volk_data = gewaehltes_volk(daten, setting)
    if volk_data and not (daten.get("volk_effekte") or {}).get(feld):
        bekannt = {_basisname(n) for n in namen}
        namen += [
            normalisiere(e) for e in volk_data.get(feld) or [] if _basisname(e) not in bekannt
        ]
    return list(dict.fromkeys(n for n in namen if n))


def _waffen(daten: dict, setting: dict) -> list[dict]:
    katalog = setting.get("ausruestung", {})
    waffen = []
    for name, eintrag in sorted(daten.get("ausruestung_selected", {}).items()):
        if eintrag.get("anzahl", 0) <= 0:
            continue
        item = katalog.get(name) or {}
        if item.get("kategorie") != WAFFEN_KATEGORIE:
            continue
        eigenschaften = item.get("eigenschaften") or {}
        schaden = str(eigenschaften.get("Schaden") or "").strip()
        if not schaden or schaden == "-":
            continue
        fernkampf = item.get("typ") == WAFFENTYP_FERNKAMPF
        waffen.append(
            {
                "name": name,
                "fertigkeit": FERTIGKEIT_FERNKAMPF if fernkampf else FERTIGKEIT_NAHKAMPF,
                "schaden": schaden,
                "pb": _zahl(eigenschaften.get("PB")),
                "mindeststaerke": _seiten(item.get("mindeststaerke")),
                "reichweite": str(eigenschaften.get("Reichweite") or "") if fernkampf else "",
                # Gilt nur, solange die Waffe geführt wird — der Simulator
                # rechnet ihn auf die Parade an
                "parade": waffen_parade(item),
                "angelegt": bool(eintrag.get("angelegt")),
            }
        )
    return waffen


def _arkane_fertigkeit(daten: dict, setting: dict) -> str:
    """Fertigkeitsname des Arkanen Hintergrunds, z. B. "Zaubern".

    Der Klammerzusatz aus der AH-Beschreibung ("Zaubern (Verstand)") wird
    entfernt, damit der Name zum Fertigkeitsschlüssel des Charakters passt.
    """
    talente = setting.get("talente", {})
    for eintrag in daten.get("selected_talente", []):
        if not eintrag.startswith("AH"):
            continue
        # Der Klammerzusatz gehört bei AH-Talenten zum Namen ("AH (Magie)"),
        # deshalb hier nicht über _basisname kürzen.
        talent = talente.get(eintrag) or talente.get(_basisname(eintrag)) or {}
        fertigkeit = arkane_fertigkeit_aus_ah(talent)
        if fertigkeit:
            # "Zaubern (Verstand)" -> "Zaubern"
            return _basisname(fertigkeit)
    return ""


def _macht_kosten(daten: dict, setting: dict) -> dict[str, int]:
    katalog = setting.get("maechte") or {}
    kosten = {
        _basisname(m): (katalog.get(m) or {}).get("machtpunkte") for m in daten.get("selected_maechte", [])
    }
    return {name: mp for name, mp in kosten.items() if isinstance(mp, int)}


def generiere_kampfprofil(daten: dict, setting: dict, werte: dict) -> dict:
    """werte: das Ergebnis von /spiellogik/berechne für dieselben daten."""
    panzerung = werte.get("panzerung", 0)
    # Der Simulator rechnet den Bonus der jeweils geführten Waffe selbst an —
    # hier daher die Parade ohne angelegte Waffen
    waffen_bonus = angelegte_waffen_parade(daten, setting)
    return {
        "name": daten.get("profil_daten", {}).get("Name") or "Unbenannter Charakter",
        "attribute": _attribute(daten, werte),
        "fertigkeiten": _fertigkeiten(daten, werte),
        "parade": werte.get("parade", 2) - waffen_bonus,
        "robustheit": werte.get("robustheit", 4) - panzerung,
        "panzerung": panzerung,
        "bennys": werte.get("bennys", 3),
        "groesse": werte.get("groesse", 0),
        "waffen": _waffen(daten, setting),
        "talente": _merkmale(daten, setting, "talente"),
        "handicaps": _merkmale(daten, setting, "handicaps"),
        # Mächte: der Simulator wertet nur die in kampf/maechte.ts
        # hinterlegten Namen aus, liefert aber alle gewählten mit.
        "arkane_fertigkeit": _arkane_fertigkeit(daten, setting),
        "machtpunkte": werte.get("machtpunkte", 0),
        "maechte": [_basisname(m) for m in daten.get("selected_maechte", [])],
        # Grundkosten unterscheiden sich je Setting (Abwehren: SWADE 3, FK 2 MP)
        "macht_kosten": _macht_kosten(daten, setting),
    }
