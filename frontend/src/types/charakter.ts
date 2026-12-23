export interface WuerfelState {
  value: number
  modifier: number
  typ: string
}

export interface FertigkeitState {
  fertigkeit_name: string
  grundfertigkeit: boolean
  ausgewaehlt: boolean
  aktiv: boolean
  wuerfel: WuerfelState
  attribut: string | null
  custom?: boolean
}

export interface AttributState {
  attribut_name: string
  wert: number
  modifier: number
}

export type TalentZahlung = 'slot' | 'handicap_punkte' | 'aufstieg' | 'pathfinder_kostenlos' | 'kostenlos'

export interface TalentEffektSnapshot {
  handicaps?: string[]
  talente?: string[]
  maechte?: string[]
  attribut_stufen?: [string, string][]
  fertigkeit_links?: Record<string, string | null>
}

// Steigerungs-Journal (Original: historie_view.py). entries schreibt die
// Web-App für Steigerungen nach Abschluss der Erschaffung; cost_entries ist
// das Erschaffungs-Kauf-Journal aus Kivy-Exporten/Archetypen (nur Anzeige).
export interface SteigerungsJournalEintrag {
  id?: string
  timestamp?: string
  type: string
  rang?: string
  details?: {
    name?: string
    von?: string | number
    nach?: string | number
    kosten?: number | string
    kosten_typ?: string
    stufe?: string
    punkte?: number
    leicht?: string
    volk?: boolean
  }
}

export interface SteigerungsKostenEintrag {
  typ?: string
  name?: string
  wert?: number
  zahlungsquelle?: string
  kosten?: number | string
}

export interface SteigerungsJournal {
  entries?: SteigerungsJournalEintrag[]
  cost_entries?: SteigerungsKostenEintrag[]
}

export interface CharakterDaten {
  profil_daten: Record<string, string>
  active_setting_name: string
  char_gen_completed: boolean
  attribute: Record<string, AttributState>
  fertigkeiten: Record<string, FertigkeitState>
  selected_handicaps: string[]
  selected_talente: string[]
  selected_maechte: string[]
  // Auswahl innerhalb eines Talents, eine Liste je Kopie (Bevorzugte Mächte)
  talent_wahlen?: Record<string, string[][]>
  // gewählte Ausprägungen je Macht (Savage Aventurien: DSA-Zauber/Liturgien)
  macht_auspraegungen?: Record<string, string[]>
  // vom Charakter selbst angelegte Ausprägungen je Macht (immer gewählt)
  eigene_auspraegungen?: Record<string, { name: string; beschreibung?: string }[]>
  voelker_selected: Record<string, any>
  // Ausrüstung: {name: {anzahl, angelegt}}; Geld wird in /berechne hergeleitet
  ausruestung_selected?: Record<string, { anzahl: number; angelegt?: boolean }>
  // kostenlos aus Abstammung/Talenten gestellte natürliche Waffen
  // (backend/app/services/natuerliche_waffen.py)
  natuerliche_waffen?: string[]
  ausruestung_ausgegeben?: number
  startgeld_bonus_punkte?: number
  // Overrides aus dem Vermögens-Dialog (Original: Vermögens-Popup)
  startkapital?: number
  waehrungseinheit?: string
  // im Spiel erhaltenes (+) / verlorenes (−) Geld, fließt in die Herleitung ein
  geld_angepasst?: number
  // Cyberware (SciFi-Kompendium)
  cyberware_installationen?: Record<string, number>
  cyberware_inaktiv?: string[]
  cyberware_ausgegeben?: number
  cyberware_nebenwirkungen?: { wurf: number; name: string; effekt: string }[]
  // Effekt-Snapshots je installierter Instanz (Rücknahme bei Deinstallation)
  cyberware_effekte?: Record<
    string,
    {
      konfiguration?: Record<string, string>
      attribut?: string
      fertigkeit_schritte?: Record<string, string[]>
      chip?: { fertigkeit: string; alter_wert: number; alter_modifier: number; war_ausgewaehlt: boolean }
      talente?: string[]
    }[]
  >
  // Superkräfte (Superkräfte-Kompendium)
  superkraft_stufe?: string
  selected_superkraefte?: Record<string, { punkte: number; modifikatoren: Record<string, number> }>
  verbleibende_attributsteigerungen?: number
  verbleibende_fertigkeitssteigerungen?: number
  maximale_attributsteigerungen?: number
  maximale_fertigkeitssteigerungen?: number
  gesamt_handicap_punkte?: number
  verbleibende_handicap_punkte?: number
  // tatsächlich gutgeschriebene Punkte je Handicap (über dem Maximum 0)
  handicap_punkte_gewaehrt?: Record<string, number>
  // wie oft je Option Handicap-Punkte eingelöst wurden (für die Rücknahme)
  handicap_einloesungen?: Partial<Record<'attribut' | 'fertigkeit' | 'startgeld' | 'talent', number>>
  aufstiege_gesamt?: number
  verbleibende_aufstiege?: number
  verbleibende_talente?: number
  steigerungs_journal?: SteigerungsJournal
  settingregeln?: Record<string, boolean>
  volk_effekte?: {
    attribute: Record<string, number>
    fertigkeiten: Record<string, { war_untrainiert: boolean; delta: number }>
    talente: string[]
    handicaps: string[]
    talent_slots?: number
    wahl?: { typ: 'talent' | 'fertigkeitspunkte' | 'attribut'; ziel?: string; feld?: string }
    // Snapshots angewendeter Spezial-Wahlen (backend/app/services/volk_wahlen.py)
    wahlen?: Record<
      string,
      {
        typ: string
        ziel?: string
        ah_talent?: string
        fertigkeit?: string
        handicap?: string
        malus?: number
        label?: string
        entfernt?: boolean
        war_untrainiert?: boolean
        delta?: number
        talent_hinzugefuegt?: boolean
      }
    >
  }
  // Zahlungsquelle je gekaufter Talent-Kopie für korrekte Rückerstattung
  // beim Entfernen (Altbestand: einzelner String statt Liste)
  talent_zahlungen?: Record<string, TalentZahlung | TalentZahlung[]>
  // Savage Pathfinder: gewählte kostenlose Klassen-/Hintergrund-/Expertentalente (max. 1)
  pathfinder_kostenlose_talente_gewaehlt?: number
  // Snapshot der Auto-Effekte gewählter Talente (Berserker, AH-Auto-Handicaps, ...)
  // — eine Liste je Kopie bei Mehrfachauswahl (Altbestand: einzelnes Objekt)
  talent_effekte?: Record<string, TalentEffektSnapshot | TalentEffektSnapshot[]>
}

export interface AbgeleiteteWerte {
  parade: number
  robustheit: number
  bewegungsweite: number
  groesse: number
  bennys: number
  panzerung: number
  // Würfelseiten; steigt beim Übereinandertragen von Rüstungen (0 = keine)
  ruestung_mindeststaerke?: number
  schild_mindeststaerke?: number
  // −1 je fehlendem Würfeltyp Stärke (Rüstung + Schild), gilt für die Namen in ruestung_malus_ziele
  ruestung_malus?: number
  ruestung_malus_ziele?: string[]
  vermoegen: number
  startkapital_gesamt: number
  startkapital_basis: number
  waehrung: string
  traglast: number
  gesamtgewicht: number
  // Weitere Werte des Settings, z. B. { Stabilität: '5', Status: '2 (Arbeiterklasse)' }
  zusatzwerte?: Record<string, string>
  // Hellfrost: Mächte, die Arkaner Hintergrund, Schutzgott, Element oder Rune erlauben
  machtliste?: string[]
  // nur in Cyberware-Settings (SciFi-Kompendium)
  cyberware?: { stress: number; stresslimit: number; stress_maximum: number; ueber_limit: number }
  // nur in Superkräfte-Settings
  superkraefte?: {
    stufe: string
    budget: number
    ausgegeben: number
    verbleibend: number
    kraftobergrenze: number
    talent_gewaehlt: boolean
  }
  machtpunkte: number
  // Eigene Vorräte neben den allgemeinen, z. B. { 'Schattentänzer III': 10 }
  gebundene_machtpunkte?: Record<string, number>
  verbleibende_maechte: number
  verbleibende_attributsteigerungen: number
  verbleibende_fertigkeitssteigerungen: number
  verbleibende_handicap_punkte: number
  verbleibende_talente: number
  verbleibende_aufstiege: number
  aufstiege_gesamt: number
  rang: string
}

export interface CharakterListItem {
  id: number
  ordner_id: number | null
  char_name: string
  active_setting_name: string
  char_gen_completed: boolean
  // Porträt (nur Konto-Charaktere); URLs baut utils/charakterBild.ts
  bild_id?: string | null
  aktualisiert_am: string
}

export interface CharakterDetail extends CharakterListItem {
  charakter_daten: CharakterDaten
  bild_fokus_y?: number | null
  erstellt_am: string
}

export interface Ordner {
  id: number
  name: string
  erstellt_am: string
  anzahl_charaktere: number
}

// Schreibgeschützte Vorlage-Charaktere aus dem Original (Datei-basiert, für alle).
export interface Archetyp {
  id: string
  name: string
  konzept: string
  setting: string
  char_gen_completed: boolean
}

export interface ArchetypOrdner {
  setting: string
  anzahl: number
}

// Kampfrelevante Werte für den Kampfsimulator (/spiellogik/kampfprofil).
// Robustheit ohne Panzerung, damit Panzerbrechend (PB) verrechnet werden kann.
export interface KampfprofilWaffe {
  name: string
  fertigkeit: string
  schaden: string
  pb: number
  mindeststaerke: number
  reichweite: string
}

export interface Kampfprofil {
  name: string
  attribute: Record<string, string>
  fertigkeiten: Record<string, string>
  parade: number
  robustheit: number
  panzerung: number
  bennys: number
  waffen: KampfprofilWaffe[]
  talente: string[]
  // Bei Stufen-Handicaps mit Stufe, z. B. "Dünnhäutig (schwer)"
  handicaps: string[]
  // Größe (0 = Mensch): Größenkategorie und zusätzliche Wunden
  groesse?: number
  // Nur aus dem Bestiarium; Charaktere liefern diese Felder nicht.
  widerstandsfaehig?: number
  zaeh?: boolean
  // Mächte: leer bei Kämpfern ohne Arkanen Hintergrund.
  arkane_fertigkeit?: string
  machtpunkte?: number
  maechte?: string[]
  // Grundkosten der Mächte im Setting des Charakters
  macht_kosten?: Record<string, number>
}

// Bestiarium (/api/bestiarium): schreibgeschützte Kreaturen-Bibliothek.
// Anders als im Kampfprofil ist robustheit hier der gedruckte Gesamtwert
// inklusive Panzerung, genau wie im Regelwerk.
export interface BestiariumEintrag {
  id: string
  name: string
  kategorie: string
  setting: string
  wildcard: boolean
  parade: number
  robustheit: number
  panzerung: number
  groesse: number
  seite: number | null
}

export interface Spezialfaehigkeit {
  name: string
  text: string
}

export interface BestiariumKreatur extends BestiariumEintrag {
  beschreibung: string
  attribute: Record<string, string>
  fertigkeiten: Record<string, string>
  tierischer_verstand: boolean
  bewegungsweite: number | null
  parade_hinweis?: string
  talente: string[]
  handicaps: string[]
  ausruestung: string
  waffen: KampfprofilWaffe[]
  widerstandsfaehig: number
  zaeh: boolean
  spezialfaehigkeiten: Spezialfaehigkeit[]
}
