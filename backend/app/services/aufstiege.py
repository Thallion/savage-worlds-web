"""Aufstiege und Rang nach der Erschaffung (Original: character_advancement.py).

Nach Abschluss der Erschaffung (char_gen_completed) werden Steigerungen aus
verbleibende_aufstiege bezahlt: Attribut = 1 Aufstieg, Fertigkeit = 0.5
(über dem Attribut das Doppelte), Talent = 1. Der Rang ergibt sich aus den
ausgegebenen Aufstiegen (aufstiege_gesamt - verbleibende_aufstiege).
"""

RANG_MAPPING = [
    (0, 4, "Anfänger"),
    (4, 8, "Fortgeschritten"),
    (8, 12, "Veteran"),
    (12, 16, "Heroisch"),
    (16, 10**9, "Legendär"),
]

# Reihenfolge der Rang-Kürzel aus den Setting-JSONs (talent["rang"])
RANG_REIHENFOLGE = ["A", "F", "V", "H", "L"]

AUFSTIEG_KOSTEN_ATTRIBUT = 1
AUFSTIEG_KOSTEN_FERTIGKEIT = 0.5
AUFSTIEG_KOSTEN_TALENT = 1
# Ein schweres Handicap auf leicht reduzieren oder ein leichtes ganz abkaufen
# kostet je einen Aufstieg (SWADE: "Ein Handicap abkaufen").
AUFSTIEG_KOSTEN_HANDICAP = 1


def ausgegebene_aufstiege(daten: dict) -> float:
    return max(0, daten.get("aufstiege_gesamt", 0) - daten.get("verbleibende_aufstiege", 0))


def rang_fuer_aufstiege(ausgegeben: float) -> str:
    """Rang-Name zu einer Anzahl ausgegebener Aufstiege."""
    for min_val, max_val, name in RANG_MAPPING:
        if min_val <= ausgegeben < max_val:
            return name
    return "Anfänger"


def charakter_rang(daten: dict) -> str:
    """Voller Rang-Name; während der Erschaffung immer Anfänger."""
    if not daten.get("char_gen_completed"):
        return "Anfänger"
    return rang_fuer_aufstiege(ausgegebene_aufstiege(daten))


def kauf_rang(daten: dict, kosten: float = 0) -> str:
    """Rang, in dem eine Steigerung für `kosten` Aufstiege gekauft wird.

    Maßgeblich ist der Rang nach der Bezahlung (wie im Steigerungs-Journal):
    der 4. Aufstieg ist bereits der erste des Rangs Fortgeschritten und darf
    Fortgeschrittenen-Talente kaufen."""
    if not daten.get("char_gen_completed"):
        return "Anfänger"
    return rang_fuer_aufstiege(ausgegebene_aufstiege(daten) + kosten)


def rang_erlaubt(element_rang: str, daten: dict, kosten: float = 0) -> bool:
    """True, wenn der Rang des Talents/der Macht den Charakterrang nicht
    übersteigt. kosten: Aufstiege, mit denen das Element gerade bezahlt wird."""
    rang_name = kauf_rang(daten, kosten)
    char_index = next(
        (i for i, (_, _, name) in enumerate(RANG_MAPPING) if name == rang_name), 0
    )
    # Manche Settings schreiben den Rang aus ("Fortgeschritten" statt "F")
    kuerzel = (element_rang or "")[:1]
    element_index = RANG_REIHENFOLGE.index(kuerzel) if kuerzel in RANG_REIHENFOLGE else 0
    return element_index <= char_index
