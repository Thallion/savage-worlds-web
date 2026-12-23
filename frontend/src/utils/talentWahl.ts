import type { CharakterDaten } from '@/types/charakter'

const BEVORZUGTE_MAECHTE = 'Bevorzugte Mächte'

export interface WahlOption {
  gruppe?: string
  rang: string
  machtpunkte?: number | string
  macht?: string
  voraussetzungen?: string[]
  beschreibung: string
}
/** Auswahlregel eines Talents aus dem Setting (backend/app/services/talent_wahlen.py) */
export interface WahlRegel {
  typ: 'maechte' | 'liste'
  anzahl: number
  bezeichnung?: string
  gruppen?: Record<string, { name: string; fuer: string[]; hinweis?: string }>
  optionen?: Record<string, WahlOption>
}

/** Gruppen einer Liste, die Tradition oder Volk des Charakters offenstehen */
export function offeneGruppen(daten: CharakterDaten, regel: WahlRegel): string[] {
  return Object.entries(regel.gruppen ?? {})
    .filter(([, g]) =>
      g.fuer.some((f) =>
        f.startsWith('Volk: ')
          ? !!daten.voelker_selected?.[f.slice(6)]
          : daten.selected_talente.includes(f),
      ),
    )
    .map(([name]) => name)
}

/** Gewähltes einer Talent-Kopie; nicht mehr beherrschte Mächte entfallen. */
export function talentWahl(daten: CharakterDaten, name: string, kopie: number): string[] {
  const wahl = daten.talent_wahlen?.[name]?.[kopie] ?? []
  return wahl.filter((m) => name !== BEVORZUGTE_MAECHTE || daten.selected_maechte?.includes(m))
}

/** selected_talente mit Wahl: "Bevorzugte Mächte (Strahl, Barriere)" */
export function talentAnzeigenamen(daten: CharakterDaten): string[] {
  const gesehen: Record<string, number> = {}
  return (daten.selected_talente ?? []).map((name) => {
    const kopie = gesehen[name] ?? 0
    gesehen[name] = kopie + 1
    const wahl = talentWahl(daten, name, kopie)
    return wahl.length ? `${name} (${wahl.join(', ')})` : name
  })
}
