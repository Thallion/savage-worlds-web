"""Die Bibliothek zeigt zu jedem Archetyp, was dahintersteckt."""

from app.services.archetypen import liste_archetypen


def test_jeder_archetyp_hat_ein_konzept():
    assert [a["id"] for a in liste_archetypen() if not a["konzept"]] == []
