"""Ausprägungen von Mächten (Savage Aventurien: DSA-Zauber und -Liturgien).

Eine Macht kann im Setting eine Liste möglicher Ausprägungen tragen:

    "auspraegungen": [{"name": "Ignifaxius", "beschreibung": "..."}, ...]

Welche davon ein Charakter beherrscht, steht in

    charakter_daten["macht_auspraegungen"] = {"Strahl": ["Ignifaxius"], ...}

Zusätzlich kann ein Charakter eigene Ausprägungen anlegen (z. B. ein Zauber,
den das Setting nicht kennt oder einer anderen Macht zuordnet):

    charakter_daten["eigene_auspraegungen"] = {"Kriegersegen": [{"name": "...", "beschreibung": "..."}]}

Eigene Ausprägungen gelten immer als gewählt; wer sie nicht mehr will, löscht sie.

Charakterbogen und Statblock zeigen nur die gewählten Ausprägungen.
"""

from __future__ import annotations


def verfuegbare_auspraegungen(macht: dict) -> list[dict]:
    """Ausprägungen, die das Setting für die Macht vorsieht."""
    return [a for a in (macht.get("auspraegungen") or []) if isinstance(a, dict) and a.get("name")]


def eigene_auspraegungen(daten: dict, macht_name: str) -> list[dict]:
    """Vom Charakter selbst angelegte Ausprägungen der Macht."""
    return [
        a for a in ((daten.get("eigene_auspraegungen") or {}).get(macht_name) or [])
        if isinstance(a, dict) and a.get("name")
    ]


def alle_auspraegungen(daten: dict, macht: dict, macht_name: str) -> list[dict]:
    """Setting-Ausprägungen plus eigene (eigene mit gleichem Namen werden ignoriert)."""
    setting = verfuegbare_auspraegungen(macht)
    namen = {a["name"] for a in setting}
    return setting + [a for a in eigene_auspraegungen(daten, macht_name) if a["name"] not in namen]


def gewaehlte_auspraegungen(daten: dict, macht_name: str) -> list[str]:
    return list((daten.get("macht_auspraegungen") or {}).get(macht_name) or [])


def _bereinige_eigene(eigene: list, setting_namen: set[str]) -> list[dict]:
    sauber, gesehen = [], set()
    for eintrag in eigene or []:
        if not isinstance(eintrag, dict):
            continue
        name = str(eintrag.get("name") or "").strip()[:120]
        if not name or name in gesehen or name in setting_namen:
            continue
        gesehen.add(name)
        sauber.append({"name": name, "beschreibung": str(eintrag.get("beschreibung") or "").strip()[:2000]})
    return sauber


def setze_auspraegungen(daten: dict, macht: dict, macht_name: str, auswahl: list[str],
                        eigene: list | None = None) -> list[str]:
    """Übernimmt die Auswahl (Reihenfolge wie im Setting, Unbekanntes verworfen).

    eigene=None lässt die eigenen Ausprägungen unverändert, sonst ersetzt die
    Liste sie vollständig. Eigene Ausprägungen sind immer gewählt."""
    setting_namen = [a["name"] for a in verfuegbare_auspraegungen(macht)]
    if eigene is not None:
        alle_eigenen = daten.setdefault("eigene_auspraegungen", {})
        sauber = _bereinige_eigene(eigene, set(setting_namen))
        if sauber:
            alle_eigenen[macht_name] = sauber
        else:
            alle_eigenen.pop(macht_name, None)
    gewaehlt = [n for n in setting_namen if n in set(auswahl)]
    gewaehlt += [a["name"] for a in eigene_auspraegungen(daten, macht_name) if a["name"] not in setting_namen]
    alle = daten.setdefault("macht_auspraegungen", {})
    if gewaehlt:
        alle[macht_name] = gewaehlt
    else:
        alle.pop(macht_name, None)
    return gewaehlt


def entferne_auspraegungen(daten: dict, macht_name: str) -> None:
    (daten.get("macht_auspraegungen") or {}).pop(macht_name, None)
    (daten.get("eigene_auspraegungen") or {}).pop(macht_name, None)


def mit_artefaktnamen(name: str, macht: dict) -> str:
    """Name eines Ringzaubers, wie ihn das Setting führt: Die Ausprägungen des
    Lebensrings tragen inzwischen den Zusatz „(Lebensring)“."""
    namen = {a["name"] for a in verfuegbare_auspraegungen(macht)}
    neu = f"{name} (Lebensring)"
    return neu if name not in namen and neu in namen else name


def migriere_verschobene_auspraegungen(daten: dict, setting: dict) -> bool:
    """Zieht gewählte Ausprägungen um, die das Setting inzwischen einer anderen
    Macht zuordnet. Beherrscht der Charakter die neue Macht, wandert die Wahl
    dorthin; sonst bleibt sie als eigene Ausprägung bei der alten Macht. So
    verliert ein Bestandscharakter nichts."""
    maechte = setting.get("maechte") or {}
    if not maechte:
        return False
    texte = {a["name"]: a.get("beschreibung", "") for m in maechte.values() for a in verfuegbare_auspraegungen(m)}
    beherrscht = daten.get("selected_maechte") or []
    geaendert = False
    auswahl = daten.get("macht_auspraegungen") or {}
    for macht_name, gewaehlt in list(auswahl.items()):
        macht = maechte.get(macht_name)
        if macht is None:
            continue
        bekannt = {a["name"] for a in alle_auspraegungen(daten, macht, macht_name)}
        umbenannt = [n if n in bekannt else mit_artefaktnamen(n, macht) for n in gewaehlt or []]
        if umbenannt != (gewaehlt or []):
            auswahl[macht_name] = gewaehlt = list(dict.fromkeys(umbenannt))
            geaendert = True
        for name in [n for n in gewaehlt or [] if n not in bekannt]:
            geaendert = True
            ziel = next(
                (m for m in beherrscht
                 if any(a["name"] == name for a in verfuegbare_auspraegungen(maechte.get(m) or {}))),
                None,
            )
            if ziel is None:
                daten.setdefault("eigene_auspraegungen", {}).setdefault(macht_name, []).append(
                    {"name": name, "beschreibung": texte.get(name, "")})
                continue
            auswahl[macht_name] = [n for n in auswahl[macht_name] if n != name]
            if not auswahl[macht_name]:
                del auswahl[macht_name]
            if name not in auswahl.setdefault(ziel, []):
                auswahl[ziel].append(name)
    return geaendert


def macht_anzeigename(daten: dict, macht_name: str) -> str:
    """'Strahl (Ignifaxius, Frigifaxius)' bzw. nur der Name ohne Auswahl."""
    gewaehlt = gewaehlte_auspraegungen(daten, macht_name)
    return f"{macht_name} ({', '.join(gewaehlt)})" if gewaehlt else macht_name


def macht_beschreibung(daten: dict, macht_name: str, macht: dict) -> str:
    """Regeltext der Macht plus Text der gewählten Ausprägungen."""
    teile = [macht.get("beschreibung") or ""]
    gewaehlt = set(gewaehlte_auspraegungen(daten, macht_name))
    zeilen = [
        f"{a['name']}: {a['beschreibung']}" if a.get("beschreibung") else a["name"]
        for a in alle_auspraegungen(daten, macht, macht_name)
        if a["name"] in gewaehlt
    ]
    if zeilen:
        teile.append("\n".join(zeilen))
    return "\n\n".join(t for t in teile if t)
