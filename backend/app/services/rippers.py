"""Stabilität und Status (Rippers Resurrected, Spielerhandbuch S. 37 und 39).

Beide Werte gibt es nur in Settings mit der Settingregel "stabilität" bzw.
"status_system". Rippertech steht als Ausrüstung im Setting; ihr Preis an
Stabilität ist das Feld "stabilitaet", ihre festen Boni stehen in "effekte":

    "Dämonenhaut": {"kategorie": "Rippertech", "stabilitaet": -1, "effekte": {"panzerung": 2}}
"""

STATUS_STUFEN = ("Unterklasse", "Arbeiterklasse", "Mittelklasse", "Oberklasse", "Elite")
_STATUS_START = 2
# Adelig bringt Reich als Talent mit und kommt so auf insgesamt +2
_STATUS_TALENTE = ("Adelig", "Reich", "Stinkreich", "Ruhm")
_STATUS_HANDICAPS = ("Arm", "Enterbt")


def status_wert(daten: dict) -> int:
    talente = daten.get("selected_talente") or []
    handicaps = daten.get("selected_handicaps") or []
    wert = _STATUS_START + sum(t in talente for t in _STATUS_TALENTE) - sum(h in handicaps for h in _STATUS_HANDICAPS)
    return min(len(STATUS_STUFEN), max(1, wert))


def _implantate(daten: dict, setting: dict):
    katalog = setting.get("ausruestung") or {}
    for name, eintrag in (daten.get("ausruestung_selected") or {}).items():
        item = katalog.get(name) or {}
        if item.get("stabilitaet") and eintrag.get("anzahl", 0) > 0:
            yield item, eintrag["anzahl"]


def stabilitaet_maximum(daten: dict) -> int:
    """Ohne Rippertech: 2 + halbe Willenskraft, je Punkt über W12 noch 1 mehr."""
    wil = (daten.get("attribute") or {}).get("Willenskraft") or {}
    return (
        2 + wil.get("wert", 4) // 2 + wil.get("modifier", 0)
        + ("Bodenständig" in (daten.get("selected_talente") or []))
        - ("Überempfindlich" in (daten.get("selected_handicaps") or []))
    )


def rippertech_kosten(daten: dict, setting: dict) -> int:
    return -sum(item["stabilitaet"] * anzahl for item, anzahl in _implantate(daten, setting))


def rippertech_boni(daten: dict, setting: dict) -> dict[str, int]:
    """Feste Boni der Implantate auf abgeleitete Werte."""
    boni: dict[str, int] = {}
    for item, anzahl in _implantate(daten, setting):
        for stat, wert in (item.get("effekte") or {}).items():
            boni[stat] = boni.get(stat, 0) + wert * anzahl
    return boni


def zusatzwerte(daten: dict, setting: dict) -> dict[str, str]:
    """Weitere abgeleitete Werte für Übersicht, Statblock und Bogen."""
    regeln = setting.get("settingregeln") or {}
    werte = {}
    if regeln.get("stabilität"):
        maximum = stabilitaet_maximum(daten)
        aktuell = max(0, maximum - rippertech_kosten(daten, setting))
        werte["Stabilität"] = str(aktuell) if aktuell == maximum else f"{aktuell} (ohne Rippertech {maximum})"
    if regeln.get("status_system"):
        status = status_wert(daten)
        werte["Status"] = f"{status} ({STATUS_STUFEN[status - 1]})"
    return werte
