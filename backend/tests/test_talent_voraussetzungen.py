

def test_zauberbuecher_eine_macht_sofort_und_drei_je_neue_maechte():
    from app.services.charakter_init import load_setting
    from app.services.talent_voraussetzungen import macht_kapazitaet
    talente = load_setting("Savage Aventurien")["talente"]
    basis = {"selected_talente": ["AH (Magier)"]}
    slots_ah, _ = macht_kapazitaet(basis, talente)
    mit_buch = {"selected_talente": ["AH (Magier)", "Zauberbücher"]}
    assert macht_kapazitaet(mit_buch, talente)[0] == slots_ah + 1
    zweimal_neu = {"selected_talente": ["AH (Magier)", "Zauberbücher", "Neue Mächte", "Neue Mächte"]}
    assert macht_kapazitaet(zweimal_neu, talente)[0] == slots_ah + 1 + 2 * 3
    ohne_buch = {"selected_talente": ["AH (Magier)", "Neue Mächte"]}
    assert macht_kapazitaet(ohne_buch, talente)[0] == slots_ah + 2
