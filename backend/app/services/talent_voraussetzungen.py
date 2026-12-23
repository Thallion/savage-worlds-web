"""Prüfung von Talent-Voraussetzungen und Mächte-Kapazität.

Voraussetzungs-Strings in den Setting-JSONs (Beispiele aus SWAE):
  "WIL W8"                     Attribut-Kürzel + Mindestwürfel
  "Kämpfen W6"                 Fertigkeit + Mindestwürfel (optional mit "+")
  "Athletik oder Schießen W8"  Oder-Alternativen
  "AH", "AH (beliebig)"        beliebiger arkaner Hintergrund
  "AH (Druide, Geode)"         einer der genannten Hintergründe
  "AH (Wunder: beliebig)"      irgendeine Kirche; "AH (Wunder: Rondra, Kor)" eine davon
  "AH (jeder außer Barde)"     ein anderer Hintergrund als der genannte
  "MM"                         Mystische Mächte
  "Arkane Fertigkeit W8"       Fertigkeit des eigenen arkanen Hintergrunds
  "Anführer"                   anderes Talent
  "Blutrünstig oder Fies"      Oder-Alternativen aus Talenten/Handicaps
  "Volk: Elf oder Halbelf"     gewählte Abstammung
  "Handicap: Klein"            gewähltes Handicap
  "Status 3+"                  Status in Rippers
  "Schutzgott: Tiw"            gewählter Schutzgott in Hellfrost
  "Mindestens zwei Hexen-Talente"  zwei dazugekaufte Talente der Kategorie

Unbekannte Formate blockieren nicht (lenient), damit exotische Settings
nutzbar bleiben.
"""

import re

from app.services.aufstiege import ausgegebene_aufstiege, rang_fuer_aufstiege
from app.services.charakter_init import load_config
from app.services.rippers import status_wert
from app.services.talent_effekte import ist_auto_element
from app.services.volk_wahlen import arkane_fertigkeit_aus_ah

ATTRIBUT_KUERZEL = {
    "STÄ": "Stärke",
    "GES": "Geschicklichkeit",
    "KON": "Konstitution",
    "VER": "Verstand",
    "WIL": "Willenskraft",
}

RANG_NAMEN = {"A": "Anfänger", "F": "Fortgeschritten", "V": "Veteran", "H": "Heroisch", "L": "Legendär"}


def hat_arkanen_hintergrund(daten: dict, setting_talente: dict) -> bool:
    for name in daten.get("selected_talente", []):
        talent = setting_talente.get(name, {})
        if talent.get("neue_maechte", 0) > 0 or name.startswith("AH"):
            return True
    return False


def einmal_pro_rang_regel(talent_name: str) -> dict | None:
    """Regel für Talente, die nur einmal pro Rang wählbar sind (ab Legendär
    beliebig oft), z. B. {"machtpunkte_legendaer": 2} für "Machtpunkte"."""
    return load_config("talent_config.json").get("einmal_pro_rang_talente", {}).get(talent_name)


def talent_kopie_raenge(daten: dict, talent_name: str) -> list[str]:
    """Rang je gewählter Kopie des Talents, zum Zeitpunkt der Wahl (nach der
    Bezahlung, wie Rang-Gate und Journal). Kopien aus dem Steigerungs-Journal tragen
    den Rang aus der laufenden Aufstiegssumme; ältere (Erschaffung, Importe)
    gelten als Anfänger."""
    anzahl = daten.get("selected_talente", []).count(talent_name)
    entries = (daten.get("steigerungs_journal") or {}).get("entries") or []

    def kosten(eintrag: dict) -> float:
        details = eintrag.get("details") or {}
        if details.get("kosten_typ") != "Aufstieg":
            return 0
        try:
            return float(details.get("kosten") or 0)
        except (TypeError, ValueError):
            return 0

    summe = max(0, ausgegebene_aufstiege(daten) - sum(kosten(e) for e in entries))
    journal_raenge = []
    for eintrag in entries:
        if eintrag.get("type") == "talent_hinzugefuegt" and (eintrag.get("details") or {}).get("name") == talent_name:
            journal_raenge.append(rang_fuer_aufstiege(summe + kosten(eintrag)))
        summe += kosten(eintrag)
    journal_raenge = journal_raenge[-anzahl:] if anzahl else []
    return ["Anfänger"] * (anzahl - len(journal_raenge)) + journal_raenge


def macht_kapazitaet(daten: dict, setting_talente: dict) -> tuple[int, int]:
    """(Mächte-Slots, Machtpunkte) aus den gewählten Talenten (AH, Neue Mächte, ...).
    Einmal-pro-Rang-Talente ("Machtpunkte") geben ab Legendär weniger Punkte."""
    slots = punkte = 0
    gewaehlt = daten.get("selected_talente", [])
    for name in gewaehlt:
        talent = setting_talente.get(name, {})
        slots += talent.get("neue_maechte", 0)
        if einmal_pro_rang_regel(name) is None and not talent.get("gebundene_machtpunkte"):
            punkte += talent.get("machtpunkte", 0)
    # Zusätzliche Mächte je Kopie eines anderen Talents, z. B. Zauberbücher:
    # {"Neue Mächte": 1} -> jedes "Neue Mächte" bringt drei statt zwei Mächte.
    for name in dict.fromkeys(gewaehlt):
        for anderes, bonus in (setting_talente.get(name, {}).get("maechte_bonus_pro_talent") or {}).items():
            slots += bonus * gewaehlt.count(anderes)
    for name in dict.fromkeys(daten.get("selected_talente", [])):
        regel = einmal_pro_rang_regel(name)
        if regel is None:
            continue
        basis = setting_talente.get(name, {}).get("machtpunkte", 0)
        legendaer = regel.get("machtpunkte_legendaer", basis)
        for rang in talent_kopie_raenge(daten, name):
            punkte += legendaer if rang == "Legendär" else basis
    if hat_arkanen_hintergrund(daten, setting_talente):
        wahlen = (daten.get("volk_effekte") or {}).get("wahlen") or {}
        punkte += sum(wahl.get("machtpunkte", 0) for wahl in wahlen.values())
    return slots, punkte


def gebundene_machtpunkte(daten: dict, setting_talente: dict) -> dict[str, int]:
    """Eigene Vorräte neben den allgemeinen Machtpunkten, z. B.
    {"Schattentänzer III": 10}. Sie gelten nur für die Mächte des jeweiligen Talents."""
    vorrat: dict[str, int] = {}
    for name in daten.get("selected_talente", []):
        talent = setting_talente.get(name, {})
        if talent.get("gebundene_machtpunkte"):
            vorrat[name] = vorrat.get(name, 0) + talent.get("machtpunkte", 0)
    return vorrat


def machtpunkte_text(werte: dict) -> str:
    """"15" bzw. "15 + 10 gebunden"."""
    gebunden = sum((werte.get("gebundene_machtpunkte") or {}).values())
    text = str(werte.get("machtpunkte", 0))
    return f"{text} + {gebunden} gebunden" if gebunden else text


def _eigenschaft_erfuellt(name: str, wert: int, daten: dict) -> bool:
    name = ATTRIBUT_KUERZEL.get(name, name)
    attr = daten.get("attribute", {}).get(name)
    if attr is not None:
        return attr.get("wert", 4) >= wert
    fert = daten.get("fertigkeiten", {}).get(name)
    if fert is not None:
        wuerfel = fert.get("wuerfel", {})
        if wuerfel.get("modifier", 0) == -2:  # ungelernt
            return False
        return wuerfel.get("value", 4) >= wert
    return True  # unbekannte Eigenschaft: nicht blockieren


def _arkane_fertigkeit_erfuellt(wert: int, daten: dict, setting_talente: dict) -> bool:
    """Eine arkane Fertigkeit eines gewählten AH reicht; ohne erkennbare
    Fertigkeit wird nicht blockiert (den AH selbst prüft "AH (beliebig)")."""
    fertigkeiten = {
        arkane_fertigkeit_aus_ah(setting_talente.get(name) or {})
        for name in daten.get("selected_talente", [])
        if name.startswith("AH")
    } - {None}
    return not fertigkeiten or any(_eigenschaft_erfuellt(f, wert, daten) for f in fertigkeiten)


def _handicap_basis(eintrag: str) -> str:
    """"Hässlich_schwer" / "Hässlich (schwer: ...)" → "Hässlich"."""
    if eintrag.endswith(("_leicht", "_schwer")):
        eintrag = eintrag[:-7]
    return eintrag.split(" (", 1)[0].strip()


def _handicap_gewaehlt(name: str, daten: dict) -> bool:
    """"Klein" in jeder Stufe, "Verpflichtung (schwer)" nur in dieser."""
    basis = _handicap_basis(name)
    stufe = next((s for s in ("leicht", "schwer") if name.endswith(f" ({s})")), None)
    return any(
        _handicap_basis(h) == basis
        and (stufe is None or not h.endswith(("_leicht", "_schwer")) or h.endswith(f"_{stufe}"))
        for h in daten.get("selected_handicaps", [])
    )


_OBERBEGRIFFE = {"Magie": "Zaubern", "Wunder": "Glaube", "Psionik": "Psionik"}


def _ah_erfuellt(v: str, daten: dict, setting_talente: dict) -> bool:
    """Prüft die Tradition, sofern das Setting alle genannten AH kennt; sonst
    reicht ein beliebiger (viele Settings übernehmen Talente fremder AH)."""
    irgendeiner = hat_arkanen_hintergrund(daten, setting_talente)
    m = re.fullmatch(r"AH \((.+)\)", v)
    if not irgendeiner or not m or m.group(1) == "beliebig":
        return irgendeiner
    gewaehlt = [t for t in daten.get("selected_talente", []) if t.startswith("AH")]
    inhalt = m.group(1)

    if v not in setting_talente and inhalt in ("Wunder", "Wunder: beliebig"):
        if any(t.startswith("AH (Wunder: ") for t in setting_talente):
            return any(t.startswith("AH (Wunder: ") for t in gewaehlt)
        return True

    ausser = inhalt.startswith("jeder außer ")
    if ausser:
        inhalt = inhalt[len("jeder außer "):]
    kirche, trenner, liste = inhalt.partition(": ")
    praefix = kirche + trenner if trenner else ""
    genannte = [f"AH ({praefix}{name.strip()})" for name in (liste or kirche).split(",")]
    if ausser:
        return any(t not in genannte for t in gewaehlt) or not gewaehlt
    if not all(name in setting_talente for name in genannte):
        return True
    # Oberbegriffe erfüllt auch ein speziellerer AH mit derselben Fertigkeit,
    # z. B. AH (Priester) mit Glaube für "AH (Wunder)"
    fertigkeit = _OBERBEGRIFFE.get(inhalt)
    if fertigkeit and any(
        fertigkeit in (setting_talente.get(t, {}).get("beschreibung") or "") for t in gewaehlt
    ):
        return True
    # "AH (Zauberer)" gilt auch als "AH (Zauberer) Drachenblutlinie"
    return any(t == name or t.startswith(f"{name} ") for t in gewaehlt for name in genannte)


_MINDESTENS_RE = re.compile(r"^mindestens zwei (?:weitere )?(?P<gruppe>.+?)-?talente$", re.IGNORECASE)
_GRUPPEN = {"Druiden": "Druide", "Hexen": "Hexe", "Schurken": "Schurke"}


def _zwei_talente_erfuellt(gruppe: str, daten: dict, setting_talente: dict) -> bool | None:
    """Zählt dazugekaufte Talente der Kategorie; automatisch gewährte
    (Zauberbücher, Kirchen-Sonderfertigkeiten) zählen nicht."""
    gruppe = _GRUPPEN.get(gruppe, gruppe)
    if sum(t.get("kategorie") == gruppe for t in setting_talente.values()) < 2:
        return None
    return sum(
        setting_talente.get(t, {}).get("kategorie") == gruppe and not ist_auto_element(daten, "talente", t)
        for t in daten.get("selected_talente", [])
    ) >= 2


def _eigenschaft_alternativen(v: str) -> list[tuple[str, int]]:
    """"Kämpfen oder Schießen W6" bzw. "Athletik W8 für Wurfwaffen oder Schießen
    W8 für Bögen" -> [(Name, Würfel), ...]; ein fehlender Würfel gilt vom
    nächsten Teil. Leer, wenn der letzte Teil keinen Würfel nennt."""
    alternativen: list[tuple[str, int]] = []
    wert = None
    for teil in reversed(re.split(r"\s+oder\s+|,\s*", v)):
        m = re.fullmatch(r"(?P<name>.+?)(?:\s+W(?P<wert>\d+)\+?)?(?:\s+für\s.+)?", teil.strip())
        if not m:
            return []
        if m.group("wert"):
            wert = int(m.group("wert"))
        if wert is None:
            return []
        alternativen.append((m.group("name"), wert))
    return alternativen


def _pruefe(
    v: str, daten: dict, setting_talente: dict, handicap_namen: set[str], voelker: dict
) -> bool | None:
    """True/False, oder None bei unbekanntem Format."""
    if v == "AH" or v.startswith(("AH ", "AH(", "AH:")) and " oder AH" not in v and " oder Volk: " not in v:
        return _ah_erfuellt(v, daten, setting_talente)
    if v == "MM":
        return any(t.startswith("Mystische Mächte") for t in daten.get("selected_talente", []))
    if v.startswith("Volk: "):
        namen = [n.strip() for n in v[len("Volk: "):].split(" oder ")]
        if not all(n in voelker for n in namen):
            return None
        # Altformat {Volk: bool} über alle Völker
        gewaehlt = daten.get("voelker_selected") or {}
        return any(gewaehlt.get(n, False) is not False for n in namen)
    m = re.fullmatch(r"Status (\d)\+", v)
    if m:
        return status_wert(daten) >= int(m.group(1))
    if v.startswith("Schutzgott: "):
        gott = v.removeprefix("Schutzgott: ")
        return any(gott in kopie for wahl in (daten.get("talent_wahlen") or {}).values() for kopie in wahl)
    m = _MINDESTENS_RE.match(v)
    if m:
        return _zwei_talente_erfuellt(m.group("gruppe"), daten, setting_talente)

    alternativen = _eigenschaft_alternativen(v)
    if alternativen:
        return any(
            _arkane_fertigkeit_erfuellt(wert, daten, setting_talente)
            if name == "Arkane Fertigkeit"
            else _eigenschaft_erfuellt(name, wert, daten)
            for name, wert in alternativen
        )

    if v in setting_talente:
        return v in daten.get("selected_talente", [])

    # Oder-Alternativen: erfüllt, wenn eine bekannte erfüllt ist. Ist keine
    # bekannt, wird nicht blockiert; ein Talent oder Handicap, das es im
    # Setting nicht gibt, kann der Charakter auch nicht haben.
    teile = re.split(r"\s+oder\s+(?![^(]*\))", v)
    if len(teile) > 1:
        ergebnisse = [_pruefe(t.strip(), daten, setting_talente, handicap_namen, voelker) for t in teile]
        if any(ergebnisse):
            return True
        return None if all(e is None for e in ergebnisse) else False

    # "Keine Rüstungsbeschränkung": erfüllt, solange das Handicap fehlt
    for praefix in ("Keine ", "Kein "):
        if v.startswith(praefix):
            return not _handicap_gewaehlt(v[len(praefix):], daten)
    name = v.removeprefix("Handicap: ")
    if _handicap_gewaehlt(name, daten):
        return True
    return False if _handicap_basis(name) in handicap_namen else None


def _als_text(voraussetzung: str | dict) -> str:
    """Horror Kompendium speichert Alternativen als {"oder": [...]}."""
    if isinstance(voraussetzung, dict):
        return " oder ".join(str(a) for a in voraussetzung.get("oder", []))
    return str(voraussetzung)


def pruefe_voraussetzungen(
    talent_data: dict,
    daten: dict,
    setting_talente: dict,
    setting_handicaps: dict | None = None,
    setting_voelker: dict | None = None,
) -> list[str]:
    """Gibt die Liste der NICHT erfüllten Voraussetzungen zurück."""
    handicap_namen = {_handicap_basis(h) for h in (setting_handicaps or {})}
    return [
        text
        for text in map(_als_text, talent_data.get("voraussetzungen", []))
        if _pruefe(text.strip(), daten, setting_talente, handicap_namen, setting_voelker or {}) is False
    ]
