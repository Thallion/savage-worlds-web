from typing import Any

from pydantic import BaseModel


class SpiellogikRequest(BaseModel):
    charakter_daten: dict[str, Any]
    element_name: str | None = None
    # "Trotzdem auswählen": überspringt Rang- und Voraussetzungs-Prüfung
    # (Original: ignore_rang_check / ignore_voraussetzungen)
    ignoriere_pruefungen: bool = False
    # Ausrüstung kaufen/verkaufen: Menge und abweichender Stückpreis (wie im
    # Original anpassbar). preis=None -> Katalogpreis des Settings.
    menge: int = 1
    preis: float | None = None
    # Eigene Fertigkeit hinzufügen: verknüpftes Attribut (Original: add_fertigkeit)
    attribut: str | None = None
    # Start-Punkte anpassen (Original: Punkte-Popup der Charakterverwaltung)
    attributspunkte: int | None = None
    fertigkeitspunkte: int | None = None
    # Startkapital/Währung anpassen (Original: Vermögens-Popup)
    startkapital: float | None = None
    waehrung: str | None = None
    # Geld erhalten (+) oder verlieren (−) außerhalb von Käufen
    betrag: float | None = None
    # Cyberware installieren: Wahl konfigurierbarer Implantate,
    # z. B. {"attribut": "Stärke"} oder {"fertigkeit": "Schießen"}
    konfiguration: dict[str, str] | None = None
    # Ausprägungen einer Macht festlegen (Savage Aventurien: DSA-Zauber/Liturgien)
    auswahl: list[str] | None = None
    # Auswahl innerhalb eines Talents (talent/wahl): eine Liste je Kopie
    wahlen: list[list[str]] | None = None
    # Eigene Ausprägungen der Macht: [{"name", "beschreibung"}]; None = unverändert
    eigene: list[dict[str, Any]] | None = None


class CharakterbogenRequest(SpiellogikRequest):
    # Druckerfreundliche Version ohne Hintergrundfarben (wie im Original)
    printer_friendly: bool = False
    # Porträt des gespeicherten Charakters (Capability-ID wie in /api/bilder);
    # der Endpoint bleibt ohne DB-Zugriff und liest nur die Datei.
    bild_id: str | None = None


class SettingElementRequest(SpiellogikRequest):
    # Bearbeitung von Setting-Elementen (talente, handicaps, maechte, ausruestung)
    element_typ: str
    element_daten: dict[str, Any] | None = None
    # gesetzt beim Bearbeiten; weicht er von element_name ab, ist es eine Umbenennung
    alter_name: str | None = None


class SpiellogikResponse(BaseModel):
    success: bool
    message: str = ""
    charakter_daten: dict[str, Any] | None = None
    # True, wenn die Ablehnung per ignoriere_pruefungen übersprungen werden kann
    bestaetigung_moeglich: bool = False


class BerechneResponse(BaseModel):
    parade: int
    robustheit: int
    bewegungsweite: int
    verbleibende_attributsteigerungen: int
    verbleibende_fertigkeitssteigerungen: int
    verbleibende_handicap_punkte: int
