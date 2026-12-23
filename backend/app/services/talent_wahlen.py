"""Auswahl innerhalb eines Talents (Savage Aventurien: Bevorzugte Mächte).

Ein Talent kann im Setting eine Wahl tragen:

    "wahl": {"typ": "maechte", "anzahl": 3}

Was der Charakter gewählt hat, steht je Kopie des Talents in

    charakter_daten["talent_wahlen"] = {"Bevorzugte Mächte": [["Strahl", "Barriere"], []]}

Typ "maechte": Mächte, die der Charakter beherrscht.
Typ "liste": feste Optionen aus dem Setting (Magische Handlung), je
mit Rang und ggf. eigenen Voraussetzungen. Eine Option kann zu einer Gruppe gehören, die nur bestimmten Traditionen offensteht:

    "wahl": {"typ": "liste", "anzahl": 2, "bezeichnung": "Handlungen deiner Tradition",
             "gruppen": {"Hexe": {"name": "Hexenflüche", "fuer": ["AH (Hexe)"]}},
             "optionen": {"Beute!": {"gruppe": "Hexe", "rang": "A", ...}}}

Eine unvollständige Wahl ist erlaubt und blockiert nichts.
"""

from __future__ import annotations

from app.services.aufstiege import rang_erlaubt
from app.services.macht_auspraegungen import mit_artefaktnamen
from app.services.talent_effekte import ist_auto_element, wende_talent_effekte_an

BEVORZUGTE_MAECHTE = "Bevorzugte Mächte"
MAGISCHE_HANDLUNG = "Magische Handlung"


def talent_wahlen(daten: dict, talent_name: str) -> list[list[str]]:
    """Gewähltes je Kopie; nicht mehr beherrschte Mächte entfallen."""
    anzahl = (daten.get("selected_talente") or []).count(talent_name)
    bekannt = daten.get("selected_maechte") or []
    gespeichert = (daten.get("talent_wahlen") or {}).get(talent_name) or []
    wahlen = [
        [m for m in wahl or [] if talent_name != BEVORZUGTE_MAECHTE or m in bekannt]
        for wahl in gespeichert[:anzahl]
    ]
    return wahlen + [[] for _ in range(anzahl - len(wahlen))]


def fehlendes_element(daten: dict, macht: dict, setting_talente: dict) -> list[str]:
    """50 Fathoms: Elemente, von denen die Macht eines verlangt, wenn der
    Charakter keines davon beherrscht; [] = erlaubt."""
    elemente = macht.get("elemente") or []
    eigene = {
        wahl
        for name in dict.fromkeys(daten.get("selected_talente") or [])
        if ((setting_talente.get(name) or {}).get("wahl") or {}).get("bezeichnung") == "Element"
        for kopie in talent_wahlen(daten, name)
        for wahl in kopie
    }
    return [] if eigene & set(elemente) else list(elemente)


def machtliste(daten: dict, setting_talente: dict) -> tuple[set[str] | None, set[str], str]:
    """Hellfrost: welche Mächte dem Charakter offenstehen.

    (erlaubte Mächte oder None = alle, davon ohne Rangvoraussetzung, Name der
    noch offenen Wahl). Die Listen stehen als "machtliste" am AH oder an der
    gewählten Option (Schutzgott, Element, Rune); "ohne_rang" nennt daraus die
    charakteristische Macht bzw. die Zauber einer Rune."""
    erlaubt: set[str] = set()
    ohne_rang: set[str] = set()
    begrenzt, offen = False, ""
    for name in dict.fromkeys(daten.get("selected_talente") or []):
        talent = setting_talente.get(name) or {}
        if talent.get("alle_maechte"):
            return None, ohne_rang, ""
        regel = talent.get("wahl") or {}
        optionen = regel.get("optionen") or {}
        quellen = [talent] if "machtliste" in talent else []
        if any("machtliste" in o for o in optionen.values()):
            begrenzt = True
            gewaehlt = [optionen[w] for kopie in talent_wahlen(daten, name) for w in kopie if w in optionen]
            quellen += gewaehlt
            if not gewaehlt:
                offen = regel.get("bezeichnung", "Auswahl")
        for quelle in quellen:
            begrenzt = True
            erlaubt |= set(quelle.get("machtliste") or [])
            ohne_rang |= set(quelle.get("ohne_rang") or [])
    return (erlaubt if begrenzt else None), ohne_rang, offen


def _speichere(daten: dict, talent_name: str, wahlen: list[list[str]]) -> None:
    alle = daten.setdefault("talent_wahlen", {})
    if any(wahlen):
        alle[talent_name] = wahlen
    else:
        alle.pop(talent_name, None)
    if not alle:
        daten.pop("talent_wahlen")


def setze_talent_wahl(
    daten: dict, talent_name: str, setting: dict, wahlen: list[list[str]], ignoriere_pruefungen: bool = False
) -> tuple[str, bool]:
    """Ersetzt die Wahl aller Kopien. Gibt (Fehlermeldung, überspringbar)
    zurück; "" = ok. Rang und Voraussetzungen einer Option sind überspringbar."""
    talent = (setting.get("talente") or {}).get(talent_name) or {}
    regel = talent.get("wahl") or {}
    if regel.get("typ") not in ("maechte", "liste"):
        return f"'{talent_name}' hat keine Auswahl", False
    kopien = (daten.get("selected_talente") or []).count(talent_name)
    if not kopien:
        return f"'{talent_name}' ist nicht ausgewählt", False
    if len(wahlen) > kopien:
        return f"'{talent_name}' ist nur {kopien}-mal gewählt", False

    anzahl = regel.get("anzahl", 1)
    if any(len(wahl) > anzahl for wahl in wahlen):
        return f"Höchstens {anzahl} {regel.get('bezeichnung', 'Mächte')} wählbar", False
    alle = [m for wahl in wahlen for m in wahl]
    if regel["typ"] == "liste":
        # Schon Gewähltes bleibt erlaubt, auch wenn z. B. der Rang wieder sinkt
        bisher = {m for wahl in talent_wahlen(daten, talent_name) for m in wahl}
        neue = [m for m in alle if m not in bisher]
        unbekannt = [m for m in neue if m not in (regel.get("optionen") or {})]
        if unbekannt:
            return f"Unbekannte Auswahl: {', '.join(unbekannt)}", False
        fehler = "" if ignoriere_pruefungen else _pruefe_optionen(daten, talent, neue, setting)
        if fehler:
            return fehler, True
    else:
        unbekannt = [m for m in alle if m not in (daten.get("selected_maechte") or [])]
        if unbekannt:
            return f"Der Charakter beherrscht nicht: {', '.join(unbekannt)}", False
    doppelt = sorted({m for m in alle if alle.count(m) > 1})
    if doppelt:
        return f"Mehrfach gewählt: {', '.join(doppelt)}", False

    _speichere(daten, talent_name, wahlen)
    return "", False


def _gruppe_offen(daten: dict, gruppe: dict) -> bool:
    gewaehlt = daten.get("selected_talente") or []
    voelker = daten.get("voelker_selected") or {}
    return any(
        voelker.get(f.removeprefix("Volk: "), False) is not False if f.startswith("Volk: ") else f in gewaehlt
        for f in gruppe.get("fuer") or []
    )


def auswahl_erschoepft(daten: dict, talent_name: str, talent: dict) -> bool:
    """True, wenn die gewählten Kopien schon alle Optionen abdecken, die dem
    Charakter offenstehen (Geode: nur zwei Handlungen) — auch solche, deren
    Rang noch fehlt."""
    regel = talent.get("wahl") or {}
    kopien = (daten.get("selected_talente") or []).count(talent_name)
    if regel.get("typ") != "liste" or not kopien:
        return False
    gruppen = regel.get("gruppen") or {}
    offen = [
        o for o in (regel.get("optionen") or {}).values()
        if o.get("gruppe") not in gruppen or _gruppe_offen(daten, gruppen[o["gruppe"]])
    ]
    return kopien * regel.get("anzahl", 1) >= len(offen)


def _pruefe_optionen(daten: dict, talent: dict, namen: list[str], setting: dict) -> str:
    from app.services.talent_voraussetzungen import pruefe_voraussetzungen  # Importzyklus

    regel = talent["wahl"]
    for name in namen:
        option = regel["optionen"][name]
        gruppe = (regel.get("gruppen") or {}).get(option.get("gruppe"))
        if gruppe and not _gruppe_offen(daten, gruppe):
            return f"'{name}' gehört zu einer anderen Tradition ({option.get('gruppe')})"
        # Den Rang des Talents selbst hat schon dessen Kauf geprüft
        rang = option.get("rang", "A")
        if rang != talent.get("rang") and not rang_erlaubt(rang, daten):
            return f"Der Rang reicht noch nicht für '{name}'"
        fehlend = pruefe_voraussetzungen(
            option, daten, setting.get("talente") or {}, setting.get("handicaps"), setting.get("voelker")
        )
        if fehlend:
            return f"'{name}' erfordert {', '.join(fehlend)}"
    return ""


def talent_beschreibungen(daten: dict, setting_talente: dict) -> list[str]:
    """Beschreibung je Eintrag in selected_talente, bei Talenten mit
    Liste ergänzt um die Regeln des Gewählten."""
    gesehen: dict[str, int] = {}
    texte = []
    for name in daten.get("selected_talente") or []:
        kopie = gesehen.get(name, 0)
        gesehen[name] = kopie + 1
        talent = setting_talente.get(name) or {}
        zeilen = [talent.get("beschreibung") or ""]
        regel = talent.get("wahl") or {}
        hinweise = []
        for option_name in talent_wahlen(daten, name)[kopie] if regel.get("typ") == "liste" else []:
            option = (regel.get("optionen") or {}).get(option_name)
            if option:
                werte = f" ({option['machtpunkte']} MP, {option['macht']})" if option.get("macht") else ""
                zeilen.append(f"{option_name}{werte}: {option['beschreibung']}")
                hinweis = ((regel.get("gruppen") or {}).get(option.get("gruppe")) or {}).get("hinweis")
                if hinweis and hinweis not in hinweise:
                    hinweise.append(hinweis)
        texte.append("\n".join(z for z in zeilen + hinweise if z))
    return texte


def entferne_letzte_talent_wahl(daten: dict, talent_name: str) -> None:
    """Vor dem Abwählen aufrufen: verwirft die Wahl der zuletzt gewählten Kopie."""
    if talent_name in (daten.get("talent_wahlen") or {}):
        _speichere(daten, talent_name, talent_wahlen(daten, talent_name)[:-1])


def entferne_macht_aus_wahlen(daten: dict, macht_name: str) -> None:
    for talent_name in list(daten.get("talent_wahlen") or {}):
        wahlen = talent_wahlen(daten, talent_name)
        _speichere(daten, talent_name, [[m for m in wahl if m != macht_name] for wahl in wahlen])


def talent_anzeigenamen(daten: dict) -> list[str]:
    """selected_talente in gleicher Reihenfolge, mit Wahl: 'Bevorzugte Mächte (Strahl, Barriere)'."""
    gesehen: dict[str, int] = {}
    namen = []
    for name in daten.get("selected_talente") or []:
        kopie = gesehen.get(name, 0)
        gesehen[name] = kopie + 1
        wahl = talent_wahlen(daten, name)[kopie]
        namen.append(f"{name} ({', '.join(wahl)})" if wahl else name)
    return namen


# --- Migration: Schule und die Klassenfassungen gingen in einem Talent auf ---

# Altes Talent -> Mächte, die es fest vorgab
ALTE_FASSUNGEN = {
    "Bevorzugte Macht": [],
    "Bevorzugte Mächte (Magier)": ["Abwehren", "Arkaner Schutz", "Aufheben"],
    "Bevorzugte Mächte (Zauberer)": ["Geschoss", "Elementarmanipulation", "Schutz"],
    "Bevorzugte Mächte (Druide)": ["Schutz", "Verstricken", "Waffe verbessern"],
    "Bevorzugte Mächte (Geweihter)": ["Heiligtum", "Heilung", "Waffe verbessern"],
}
SCHULE = "Schule"


def _als_liste(quellen) -> list:
    return [quellen] if isinstance(quellen, str) else list(quellen or [])


def _entferne_talente(daten: dict, namen: set[str], ersatzquelle: str | None = None) -> bool:
    """Entfernt Talente, die es nicht mehr gibt. Bezahlte werden erstattet;
    ersatzquelle gilt, wenn nicht vermerkt ist, womit bezahlt wurde."""
    entfernt = [t for t in daten.get("selected_talente") or [] if t in namen]
    if not entfernt:
        return False
    daten["selected_talente"] = [t for t in daten["selected_talente"] if t not in namen]
    gewaehrt = set()
    for feld in ("talent_effekte", "volk_effekte"):
        eintraege = daten.get(feld) or {}
        snapshots = [eintraege] if feld == "volk_effekte" else [
            s for e in eintraege.values() for s in (e if isinstance(e, list) else [e])
        ]
        for snapshot in snapshots:
            if namen & set(snapshot.get("talente") or []):
                gewaehrt |= namen & set(snapshot["talente"])
                snapshot["talente"] = [t for t in snapshot["talente"] if t not in namen]
        if feld == "talent_effekte":
            for name in entfernt:
                eintraege.pop(name, None)

    for name in entfernt:
        (daten.get("talent_wahlen") or {}).pop(name, None)
    if "talent_wahlen" in daten and not daten["talent_wahlen"]:
        daten.pop("talent_wahlen")

    zahlungen = daten.get("talent_zahlungen") or {}
    for name in dict.fromkeys(entfernt):
        quellen = _als_liste(zahlungen.pop(name, None))
        if not quellen and name not in gewaehrt and ersatzquelle:
            quellen = [ersatzquelle]
        for quelle in quellen:
            feld, betrag = {
                "slot": ("verbleibende_talente", 1),
                "handicap_punkte": ("verbleibende_handicap_punkte", 2),
                "aufstieg": ("verbleibende_aufstiege", 1),
            }.get(quelle, (None, 0))
            if feld:
                daten[feld] = daten.get(feld, 0) + betrag
    journal = daten.get("steigerungs_journal") or {}
    if journal.get("entries"):
        journal["entries"] = [
            e for e in journal["entries"]
            if not (e.get("type") == "talent_hinzugefuegt" and (e.get("details") or {}).get("name") in namen)
        ]
    return True


def migriere_bevorzugte_maechte(daten: dict, setting: dict) -> bool:
    """Schreibt Schule und die alten Fassungen von Bevorzugte Mächte um. Jede
    alte Fassung bleibt als eigene Kopie erhalten, also geht nichts Bezahltes
    verloren. Settings, die die alten Talente noch führen, bleiben unberührt."""
    talente = setting.get("talente") or {}
    if not (talente.get(BEVORZUGTE_MAECHTE) or {}).get("wahl"):
        return False
    eigene = (daten.get("setting_overrides") or {}).get("talente") or {}

    geaendert = SCHULE not in talente and SCHULE not in eigene and _entferne_talente(daten, {SCHULE})

    alt = {n for n in ALTE_FASSUNGEN if n not in talente and n not in eigene}
    gewaehlt = daten.get("selected_talente") or []
    if not alt & set(gewaehlt):
        return geaendert

    vorhandene = talent_wahlen(daten, BEVORZUGTE_MAECHTE)
    vergeben = {m for wahl in vorhandene for m in wahl}
    bekannt = daten.get("selected_maechte") or []
    wahlen = []
    for name in gewaehlt:
        if name == BEVORZUGTE_MAECHTE:
            wahlen.append(vorhandene.pop(0))
        elif name in alt:
            wahl = [m for m in ALTE_FASSUNGEN[name] if m in bekannt and m not in vergeben]
            vergeben.update(wahl)
            wahlen.append(wahl)
    _benenne_um(daten, alt, BEVORZUGTE_MAECHTE)
    _speichere(daten, BEVORZUGTE_MAECHTE, wahlen)
    return True


def _benenne_um(daten: dict, alt: set[str], neu: str) -> None:
    """Führt alte Talente als Kopien des neuen weiter, samt Bezahlung und Journal."""
    daten["selected_talente"] = [neu if t in alt else t for t in daten["selected_talente"]]
    zahlungen = daten.get("talent_zahlungen") or {}
    quellen = [q for n in (neu, *sorted(alt)) for q in _als_liste(zahlungen.pop(n, None))]
    if quellen:
        zahlungen[neu] = quellen
    for eintrag in (daten.get("steigerungs_journal") or {}).get("entries") or []:
        details = eintrag.get("details") or {}
        if eintrag.get("type") == "talent_hinzugefuegt" and details.get("name") in alt:
            details["name"] = neu
    # Freies Volks-Talent
    volk = daten.get("volk_effekte") or {}
    if volk.get("talente"):
        volk["talente"] = [neu if t in alt else t for t in volk["talente"]]


# --- Migration: Ringzauber der Geoden sind Ausprägungen vorhandener Mächte ---

LEBENSRING_BINDUNG = "Bindung des Rings"
# Altes Talent -> (Macht, Ausprägung)
RINGZAUBER = {
    "Heilkräfte der Natur": ("Heilung", "Heilkräfte der Natur"),
    "Machtvolle Heilkräfte": ("Heilung", "Heilkräfte der Natur"),
    "Beherrscher der Flammen": ("Elementarmanipulation", "Beherrscher der Flammen"),
    "Macht über Regen": ("Elementarmanipulation", "Macht über Regen"),
    "Seelenfeuer": ("Schadensfeld", "Seelenfeuer"),
    "Wasserbann": ("Schutz vor Naturgewalten", "Wasserbann"),
    "Machtvoller Wasserbann": ("Schutz vor Naturgewalten", "Wasserbann"),
    "Wirbelnder Luftschild": ("Abwehren", "Wirbelnder Luftschild"),
    "Machtvoller Luftschild": ("Abwehren", "Wirbelnder Luftschild"),
    "Launen des Windes": ("Fliegen", "Launen des Windes"),
    "Magnetismus": ("Telekinese", "Magnetismus"),
    "Eiskristalle": ("Geschoss", "Eiskristalle"),
    "Frostwelle": ("Flächenschlag", "Frostwelle"),
    "Schutzzone vor Bösem": ("Heiligtum", "Schutzzone vor Bösem"),
    "Weg durch Sumus Leib": ("Teleportation", "Weg durch Sumus Leib"),
    "Pforte durch Sumus Leib": ("Teleportation", "Weg durch Sumus Leib"),
    "Machtvolle Ringzauber": None,
}


def migriere_ringzauber(daten: dict, setting: dict) -> bool:
    """Erstattet Ringzauber-Talente. Beherrscht der Charakter die Macht schon,
    wird die Ausprägung gleich angehakt."""
    talente = setting.get("talente") or {}
    if "AH (Geode)" not in talente or LEBENSRING_BINDUNG in talente:
        return False
    eigene = (daten.get("setting_overrides") or {}).get("talente") or {}
    alt = {n for n in (LEBENSRING_BINDUNG, *RINGZAUBER) if n not in talente and n not in eigene}
    gewaehlt = [t for t in daten.get("selected_talente") or [] if t in alt]
    quelle = "aufstieg" if daten.get("char_gen_completed") else "slot"
    geaendert = _entferne_talente(daten, alt - {LEBENSRING_BINDUNG}, quelle)
    geaendert = _entferne_talente(daten, alt & {LEBENSRING_BINDUNG}) or geaendert
    for name in gewaehlt:
        macht, auspraegung = RINGZAUBER.get(name) or (None, None)
        if macht in (daten.get("selected_maechte") or []):
            auspraegung = mit_artefaktnamen(auspraegung, (setting.get("maechte") or {}).get(macht) or {})
            liste = daten.setdefault("macht_auspraegungen", {}).setdefault(macht, [])
            if auspraegung not in liste:
                liste.append(auspraegung)
    return geaendert


# --- Migration: Angleichung der Traditionen (Savage Aventurien) ---

# Ersatzlos gestrichen; bezahlte Talente werden erstattet
GESTRICHEN = (
    "Arkane Verbindung", "Große Offenbarung", "Zauberer", "Volles Rohr!",
    # AH (Begabt) bzw. die Liturgien der Geweihten leisten dasselbe
    "Mystische Kräfte", "Mystische Mächte (Schurke)", "Mystische Mächte (Waldläufer)",
    "Mystische Mächte (Inquisitor)", "Kampfsegen",
    # Bomben und Mutagene; übrig bleibt AH (Alchemist)
    "Entdeckung", "Fortgeschrittene Entdeckung", "Große Entdeckung",
    "Meisteralchemist", "Meisteralchemist II", "Meisteralchemist III",
    # Artefaktkräfte sind Ausprägungen vorhandener Mächte
    "Bindung des Stabes", "Fokus des Stabes", "Flammenschwert", "Kraftfokus",
    "Kugelzauber", "Dolch des Druiden",
)
# Talente, die inzwischen kostenlos zu einem anderen gehören
KOSTENLOS_DAZU = {
    "AH (Hexe)": "Vertrauter",
    "AH (Wunder: Aves)": "Flink",
    "AH (Wunder: Ifirn)": "Tierempathie",
    "AH (Schelm)": MAGISCHE_HANDLUNG,
    "AH (Goblinzauberin)": MAGISCHE_HANDLUNG,
    "AH (Runenschöpfer)": MAGISCHE_HANDLUNG,
}


def migriere_traditionen(daten: dict, setting: dict) -> bool:
    """Entfernt gestrichene Talente und ergänzt, was eine Tradition inzwischen
    kostenlos mitbringt; ein dafür schon bezahltes Talent wird erstattet."""
    talente = setting.get("talente") or {}
    if "AH (Geode)" not in talente:  # nur Savage Aventurien
        return False
    eigene = (daten.get("setting_overrides") or {}).get("talente") or {}
    geaendert = False
    abgeschlossen = "aufstieg" if daten.get("char_gen_completed") else "slot"
    for name in GESTRICHEN:
        if name not in talente and name not in eigene:
            # Arkane Verbindung kam automatisch mit AH (Magier)
            ersatz = None if name == "Arkane Verbindung" else abgeschlossen
            geaendert = _entferne_talente(daten, {name}, ersatz) or geaendert
    if "Alchemist" not in talente and "Alchemist" not in eigene:
        geaendert = _klasse_alchemist_wird_ah(daten, talente, abgeschlossen) or geaendert
    for quelle, dazu in KOSTENLOS_DAZU.items():
        if dazu in ((talente.get(quelle) or {}).get("auto_talente") or []):
            geaendert = _gib_kostenlos_dazu(daten, quelle, dazu, abgeschlossen) or geaendert
    return geaendert


def _klasse_alchemist_wird_ah(daten: dict, talente: dict, ersatzquelle: str) -> bool:
    """Die Klasse brachte AH (Alchemist) mit: Der bleibt und übernimmt deren
    Bezahlung. War er schon einzeln bezahlt, wird die Klasse erstattet."""
    klasse, ah = "Alchemist", "AH (Alchemist)"
    if klasse not in (daten.get("selected_talente") or []):
        return False
    snapshots = (daten.get("talent_effekte") or {}).pop(klasse, None) or []
    snapshots = [snapshots] if isinstance(snapshots, dict) else snapshots
    for h in [h for s in snapshots for h in s.get("handicaps") or []]:
        if h in (daten.get("selected_handicaps") or []) and not ist_auto_element(daten, "handicaps", h):
            daten["selected_handicaps"].remove(h)
    if (daten.get("talent_zahlungen") or {}).get(ah):
        _entferne_talente(daten, {klasse}, ersatzquelle)
        return True
    daten["selected_talente"] = [t for t in daten["selected_talente"] if t != ah]
    _benenne_um(daten, {klasse}, ah)
    if not (daten.get("talent_effekte") or {}).get(ah):
        wende_talent_effekte_an(daten, ah, talente.get(ah) or {})
    return True


def _gib_kostenlos_dazu(daten: dict, quelle: str, dazu: str, ersatzquelle: str) -> bool:
    if quelle not in (daten.get("selected_talente") or []):
        return False
    if ist_auto_element(daten, "talente", dazu) or dazu in (
        (daten.get("volk_effekte") or {}).get("talente") or []
    ):
        return False
    effekte = daten.setdefault("talent_effekte", {})
    snapshots = effekte.get(quelle) or [{}]
    if isinstance(snapshots, dict):
        snapshots = [snapshots]
    # Magische Handlung ist mehrfach wählbar: eine gekaufte bleibt daneben bestehen
    if dazu in daten["selected_talente"] and dazu != MAGISCHE_HANDLUNG:
        _entferne_talente(daten, {dazu}, ersatzquelle)
    daten["selected_talente"].append(dazu)
    snapshots[-1].setdefault("talente", []).append(dazu)
    effekte[quelle] = snapshots
    return True


# --- Migration: Zusammengelegte Talente (Savage Aventurien) ---

# Neues Talent mit Auswahl -> {altes Talent: feste Auswahl}
IN_AUSWAHL = {
    MAGISCHE_HANDLUNG: {
        "Zusätzlicher Hex": [],
        "Großer Hex": [],
        "Grandioser Hex": [],
        "Hexenflüche": [],
        "Geodenrituale": ["Trank des ungehinderten Weges", "Gestalt aus Rauch"],
        "Elfenlieder": ["Melodie der Kunstfertigkeit"],
    },
}
# Gleichwertige Talente; wer beide bezahlt hat, bekommt eines erstattet
DUBLETTEN = {
    "Arkane Meisterschaft (Magier)": "Epische Meisterschaft",
    "Arkane Meisterschaft (Zauberer)": "Epische Meisterschaft",
    "Arkane Meisterschaft (Hexe)": "Epische Meisterschaft",
    "Göttliche Meisterschaft": "Epische Meisterschaft",
    "Göttliche Meisterschaft (Druide)": "Epische Meisterschaft",
    "Göttliche Meisterschaft (Geweihter)": "Epische Meisterschaft",
    "Schnelles Schießen": "Schnellfeuer",
    "Verbessertes Schießen": "Verbessertes Schnellfeuer",
    "Kampf mit zwei Waffen": "Beidhändiger Kampf",
    "Berserker": "Kampfrausch",
    "Kraftvoller Schlag": "Wildling",
    "Reflexbewegung": "Unglaubliche Reflexe",
    "Grabgesang": "Klagelied",
    "Lindernde Hand": "Gnade",
}


def migriere_zusammenlegungen(daten: dict, setting: dict) -> bool:
    talente = setting.get("talente") or {}
    if "AH (Geode)" not in talente:  # nur Savage Aventurien
        return False
    eigene = (daten.get("setting_overrides") or {}).get("talente") or {}

    def entfallen(name: str) -> bool:
        return name not in talente and name not in eigene

    geaendert = False
    for neu, alte in IN_AUSWAHL.items():
        if (talente.get(neu) or {}).get("wahl"):
            alt = {n: wahl for n, wahl in alte.items() if entfallen(n)}
            geaendert = _fuehre_als_auswahl_weiter(daten, neu, alt) or geaendert
    for name, neu in DUBLETTEN.items():
        gewaehlt = daten.get("selected_talente") or []
        if name not in gewaehlt or neu not in talente or not entfallen(name):
            continue
        if neu in gewaehlt:
            ersatz = "aufstieg" if daten.get("char_gen_completed") else "slot"
            if name == "Berserker" and "Barbar" in gewaehlt:
                ersatz = None  # brachte der Barbar kostenlos mit
            _entferne_talente(daten, {name}, ersatz)
        else:
            _benenne_um(daten, {name}, neu)
        geaendert = True
    return geaendert


def _fuehre_als_auswahl_weiter(daten: dict, neu: str, alt: dict[str, list[str]]) -> bool:
    """Jedes alte Talent bleibt als Kopie des neuen erhalten."""
    gewaehlt = daten.get("selected_talente") or []
    if not set(alt) & set(gewaehlt):
        return False
    vorhandene = talent_wahlen(daten, neu)
    vergeben = {m for wahl in vorhandene for m in wahl}
    wahlen = []
    for name in gewaehlt:
        if name == neu:
            wahlen.append(vorhandene.pop(0))
        elif name in alt:
            wahlen.append([h for h in alt[name] if h not in vergeben])
            vergeben.update(wahlen[-1])
    _benenne_um(daten, set(alt), neu)
    _speichere(daten, neu, wahlen)
    return True
