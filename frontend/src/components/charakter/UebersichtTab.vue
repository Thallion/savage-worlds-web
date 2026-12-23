<template>
  <v-card flat>
    <v-card-text>
      <v-row>
        <!-- Abgeleitete Werte -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Abgeleitete Werte</h3>
          <v-card variant="outlined" class="mb-2 pa-3">
            <div class="d-flex justify-space-between">
              <span>Parade</span>
              <strong>{{ abgeleiteteWerte.parade }}</strong>
            </div>
          </v-card>
          <v-card variant="outlined" class="mb-2 pa-3">
            <div class="d-flex justify-space-between">
              <span>Robustheit</span>
              <strong>{{ robustheitAnzeige }}</strong>
            </div>
          </v-card>
          <v-card variant="outlined" class="mb-2 pa-3">
            <div class="d-flex justify-space-between">
              <span>Bewegungsweite</span>
              <strong>{{ abgeleiteteWerte.bewegungsweite }}</strong>
            </div>
          </v-card>
          <v-card variant="outlined" class="mb-2 pa-3">
            <div class="d-flex justify-space-between">
              <span>Größe</span>
              <strong>{{ abgeleiteteWerte.groesse }}</strong>
            </div>
          </v-card>
          <v-card variant="outlined" class="mb-2 pa-3">
            <div class="d-flex justify-space-between">
              <span>Bennys</span>
              <strong>{{ abgeleiteteWerte.bennys }}</strong>
            </div>
          </v-card>
          <!-- Werte einzelner Settings, z. B. Stabilität und Status in Rippers -->
          <v-card
            v-for="(wert, name) in abgeleiteteWerte.zusatzwerte"
            :key="name"
            variant="outlined"
            class="mb-2 pa-3"
          >
            <div class="d-flex justify-space-between">
              <span>{{ name }}</span>
              <strong class="text-right ml-2">{{ wert }}</strong>
            </div>
          </v-card>
        </v-col>

        <!-- Profil-Zusammenfassung -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Profil</h3>
          <CharakterPortraet
            v-if="store.aktuellerCharakter?.bild_id"
            class="mx-auto mb-3"
            :bild-id="store.aktuellerCharakter.bild_id"
            :name="daten.profil_daten?.Name"
            variante="gross"
            :breite="160"
          />
          <v-table density="compact">
            <tbody>
              <tr v-for="(val, key) in daten.profil_daten" :key="key">
                <td class="font-weight-medium">{{ key }}</td>
                <td>{{ val }}</td>
              </tr>
              <tr>
                <td class="font-weight-medium">Setting</td>
                <td>{{ daten.active_setting_name }}</td>
              </tr>
              <tr>
                <td class="font-weight-medium">Abstammung</td>
                <td>{{ gewaehlteVoelker || '-' }}</td>
              </tr>
            </tbody>
          </v-table>
        </v-col>

        <!-- Attribute Zusammenfassung -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Attribute</h3>
          <v-table density="compact">
            <tbody>
              <tr v-for="(attr, name) in daten.attribute" :key="name">
                <td class="font-weight-medium">{{ name }}</td>
                <td>{{ formatWuerfel(attr.wert, attr.modifier + ruestungMalus(String(name))) }}</td>
              </tr>
            </tbody>
          </v-table>
        </v-col>
      </v-row>

      <v-row class="mt-4">
        <!-- Handicaps -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Handicaps</h3>
          <v-chip
            v-for="h in daten.selected_handicaps"
            :key="h"
            class="mr-1 mb-1"
            color="accent"
          >
            {{ h }}
          </v-chip>
          <p v-if="!daten.selected_handicaps?.length && !volkHandicapAnzahl" class="text-grey">
            Keine
          </p>
          <p v-if="volkHandicapAnzahl" class="text-caption text-medium-emphasis mt-1">
            + {{ volkHandicapAnzahl }} aus der Abstammung (siehe unten)
          </p>
        </v-col>

        <!-- Talente -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Talente</h3>
          <v-chip
            v-for="(t, i) in talentAnzeigenamen(daten)"
            :key="i"
            class="mr-1 mb-1"
            color="secondary"
          >
            {{ t }}
          </v-chip>
          <p v-if="!daten.selected_talente?.length" class="text-grey">Keine</p>
        </v-col>

        <!-- Fertigkeiten -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Fertigkeiten</h3>
          <v-table density="compact">
            <tbody>
              <tr v-for="(fert, name) in aktiveFertigkeiten" :key="name">
                <td class="text-body-2">{{ name }}</td>
                <td>
                  {{
                    formatWuerfel(
                      fert.wuerfel?.value ?? 4,
                      (fert.wuerfel?.modifier ?? 0) + ruestungMalus(String(name)),
                    )
                  }}
                </td>
              </tr>
            </tbody>
          </v-table>
        </v-col>
      </v-row>

      <!-- Abstammungs-Eigenschaften (wie die Abstammungs-Sektion im Charakterbogen) -->
      <v-row v-if="volkEigenschaften" class="mt-4">
        <v-col cols="12">
          <h3 class="text-h6 mb-3">Abstammung: {{ volkEigenschaften.name }}</h3>
          <v-row>
            <v-col
              v-for="block in volkEigenschaften.bloecke"
              :key="block.titel"
              cols="12"
              md="4"
            >
              <div class="text-subtitle-2 mb-2">{{ block.titel }}</div>
              <v-list density="compact" class="pa-0 bg-transparent">
                <v-list-item v-for="eintrag in block.eintraege" :key="eintrag.text" class="px-0">
                  <v-list-item-title
                    class="text-body-2 text-wrap"
                    :class="{ 'text-decoration-line-through text-medium-emphasis': eintrag.status === 'abgekauft' }"
                  >
                    {{ eintrag.text }}
                  </v-list-item-title>
                  <v-list-item-subtitle v-if="eintrag.status" class="text-caption">
                    {{ eintrag.status === 'abgekauft' ? 'abgekauft' : 'auf leicht reduziert' }}
                  </v-list-item-subtitle>
                </v-list-item>
              </v-list>
            </v-col>
          </v-row>
        </v-col>
      </v-row>

      <v-row class="mt-4">
        <!-- Mächte -->
        <v-col cols="12" md="4">
          <h3 class="text-h6 mb-3">Mächte</h3>
          <v-chip
            v-for="m in daten.selected_maechte"
            :key="m"
            class="mr-1 mb-1"
            color="primary"
          >
            {{ m }}
            <span v-if="daten.macht_auspraegungen?.[m]?.length" class="ml-1 text-medium-emphasis">
              ({{ daten.macht_auspraegungen[m].join(', ') }})
            </span>
          </v-chip>
          <p v-if="!daten.selected_maechte?.length" class="text-grey">Keine</p>
          <p v-else-if="abgeleiteteWerte.machtpunkte" class="text-caption mt-1">
            {{ abgeleiteteWerte.machtpunkte }} Machtpunkte
          </p>
          <p
            v-for="(mp, name) in abgeleiteteWerte.gebundene_machtpunkte"
            :key="name"
            class="text-caption"
          >
            {{ name }}: {{ mp }} gebundene Machtpunkte
          </p>
        </v-col>

        <!-- Superkräfte -->
        <v-col v-if="gewaehlteSuperkraefte.length" cols="12" md="4">
          <h3 class="text-h6 mb-3">Superkräfte</h3>
          <v-chip
            v-for="kraft in gewaehlteSuperkraefte"
            :key="kraft.name"
            class="mr-1 mb-1"
            color="primary"
          >
            {{ kraft.name }} ({{ kraft.gesamt }} SKP)
          </v-chip>
          <p v-if="superkraftWerte" class="text-caption mt-1">
            {{ superkraftWerte.verbleibend }} von {{ superkraftWerte.budget }} SKP frei
          </p>
        </v-col>

        <!-- Ausrüstung -->
        <v-col cols="12" :md="gewaehlteSuperkraefte.length ? 4 : 8">
          <h3 class="text-h6 mb-3">Ausrüstung</h3>
          <v-table v-if="besitz.length" density="compact">
            <tbody>
              <tr v-for="eintrag in besitz" :key="eintrag.name">
                <td>{{ eintrag.name }}</td>
                <td class="text-right">
                  <span v-if="eintrag.anzahl > 1">{{ eintrag.anzahl }}x</span>
                  <v-chip v-if="eintrag.angelegt" size="x-small" class="ml-2" color="success">
                    angelegt
                  </v-chip>
                </td>
              </tr>
            </tbody>
          </v-table>
          <p v-else class="text-grey">Keine</p>
        </v-col>
      </v-row>

      <!-- Statblock-Export -->
      <v-row class="mt-4">
        <v-col cols="12">
          <div class="d-flex align-center ga-2 mb-3">
            <h3 class="text-h6">Statblock</h3>
            <v-btn
              size="small"
              variant="tonal"
              prepend-icon="mdi-refresh"
              @click="ladeStatblock"
            >
              Erzeugen
            </v-btn>
            <v-btn
              v-if="statblockText"
              size="small"
              variant="tonal"
              prepend-icon="mdi-content-copy"
              @click="kopiereStatblock"
            >
              Kopieren
            </v-btn>
            <v-btn
              v-if="statblockText"
              size="small"
              variant="tonal"
              prepend-icon="mdi-download"
              @click="downloadStatblock"
            >
              Als .txt speichern
            </v-btn>
            <span v-if="statblockMeldung" class="text-caption">{{ statblockMeldung }}</span>
          </div>
          <v-card v-if="statblockText" variant="outlined" class="pa-4">
            <pre class="statblock-text">{{ statblockText }}</pre>
          </v-card>
        </v-col>
      </v-row>

      <!-- Charakterbogen (HTML, wie im Original) -->
      <v-row class="mt-4">
        <v-col cols="12">
          <div class="d-flex align-center flex-wrap ga-2 mb-3">
            <h3 class="text-h6">Charakterbogen</h3>
            <v-btn
              size="small"
              variant="tonal"
              prepend-icon="mdi-open-in-new"
              @click="oeffneCharakterbogen"
            >
              Im Browser öffnen
            </v-btn>
            <v-btn
              size="small"
              variant="tonal"
              prepend-icon="mdi-download"
              @click="downloadCharakterbogen"
            >
              Als .html speichern
            </v-btn>
            <v-btn
              size="small"
              variant="tonal"
              prepend-icon="mdi-file-pdf-box"
              :loading="pdfLaedt"
              @click="downloadCharakterbogenPdf"
            >
              Als .pdf speichern
            </v-btn>
            <v-checkbox
              v-model="druckerfreundlich"
              label="Druckerfreundliche Version (ohne Farben)"
              density="compact"
              hide-details
            />
            <span v-if="bogenMeldung" class="text-caption">{{ bogenMeldung }}</span>
          </div>
        </v-col>
      </v-row>

      <!-- Steigerungen (Journal-Sektion wie im Original-Charakterbogen) -->
      <v-row v-if="steigerungen.length" class="mt-4">
        <v-col cols="12">
          <h3 class="text-h6 mb-3">Steigerungen</h3>
          <v-table density="compact">
            <thead>
              <tr>
                <th>Rang</th>
                <th>Typ</th>
                <th>Name</th>
                <th>Kosten</th>
                <th v-if="rueckgaengigMoeglich" />
              </tr>
            </thead>
            <tbody>
              <tr v-for="(zeile, i) in steigerungen" :key="i">
                <td>{{ zeile.rang }}</td>
                <td>{{ zeile.typ }}</td>
                <td>{{ zeile.name }}</td>
                <td>{{ zeile.kosten }}</td>
                <td v-if="rueckgaengigMoeglich" class="text-right">
                  <v-btn
                    v-if="zeile.ref"
                    icon="mdi-undo"
                    size="x-small"
                    variant="text"
                    title="Rückgängig machen (Aufstieg wird erstattet)"
                    @click="nimmZurueck(zeile.ref)"
                  />
                </td>
              </tr>
            </tbody>
          </v-table>
          <v-snackbar v-model="rueckgaengigMeldungSichtbar" :timeout="5000">
            {{ rueckgaengigMeldung }}
          </v-snackbar>
          <v-dialog v-model="rueckgaengigBestaetigung" max-width="520">
            <v-card>
              <v-card-title>Abhängige Aufstiege</v-card-title>
              <v-card-text>{{ rueckgaengigMeldung }}. Trotzdem rückgängig machen?</v-card-text>
              <v-card-actions>
                <v-spacer />
                <v-btn variant="text" @click="rueckgaengigBestaetigung = false">Abbrechen</v-btn>
                <v-btn color="warning" variant="tonal" @click="nimmZurueck(rueckgaengigRef, true)">
                  Trotzdem rückgängig
                </v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>
        </v-col>
      </v-row>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.statblock-text {
  white-space: pre-wrap;
  font-family: monospace;
  font-size: 0.85rem;
}
</style>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useCharakterStore } from '@/stores/charakter'
import { talentAnzeigenamen } from '@/utils/talentWahl'
import { useEinstellungenStore } from '@/stores/einstellungen'
import { mergeKatalog } from '@/utils/settingElemente'
import { api } from '@/api/client'
import CharakterPortraet from './CharakterPortraet.vue'

const store = useCharakterStore()
const einstellungenStore = useEinstellungenStore()

const statblockText = ref('')
const statblockMeldung = ref('')

async function ladeStatblock() {
  statblockMeldung.value = ''
  try {
    const result = await api.post<{ statblock: string }>('/spiellogik/statblock', {
      charakter_daten: daten.value,
    })
    statblockText.value = result.statblock
  } catch (e) {
    statblockMeldung.value =
      e instanceof Error ? `Fehler: ${e.message}` : 'Statblock konnte nicht erzeugt werden.'
  }
}

async function kopiereStatblock() {
  await navigator.clipboard.writeText(statblockText.value)
  statblockMeldung.value = 'In die Zwischenablage kopiert.'
}

const druckerfreundlich = ref(false)
const bogenMeldung = ref('')

async function ladeBogenHtml(): Promise<string> {
  const result = await api.post<{ html: string }>('/spiellogik/charakterbogen', {
    charakter_daten: daten.value,
    printer_friendly: druckerfreundlich.value,
    bild_id: store.aktuellerCharakter?.bild_id ?? null,
  })
  return result.html
}

async function oeffneCharakterbogen() {
  bogenMeldung.value = ''
  // Fenster synchron öffnen, damit der Popup-Blocker den Klick noch zuordnet
  const fenster = window.open('', '_blank')
  try {
    const html = await ladeBogenHtml()
    if (fenster) {
      fenster.document.open()
      fenster.document.write(html)
      fenster.document.close()
    }
  } catch (e) {
    fenster?.close()
    bogenMeldung.value =
      e instanceof Error ? `Fehler: ${e.message}` : 'Charakterbogen konnte nicht erzeugt werden.'
  }
}

async function downloadCharakterbogen() {
  bogenMeldung.value = ''
  try {
    const html = await ladeBogenHtml()
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' })
    speichereBlob(blob, `${daten.value.profil_daten?.Name || 'charakter'}.html`)
  } catch (e) {
    bogenMeldung.value =
      e instanceof Error ? `Fehler: ${e.message}` : 'Charakterbogen konnte nicht erzeugt werden.'
  }
}

const pdfLaedt = ref(false)

async function downloadCharakterbogenPdf() {
  bogenMeldung.value = ''
  pdfLaedt.value = true
  try {
    const blob = await api.postBlob('/spiellogik/charakterbogen/pdf', {
      charakter_daten: daten.value,
      printer_friendly: druckerfreundlich.value,
      bild_id: store.aktuellerCharakter?.bild_id ?? null,
    })
    speichereBlob(blob, `${daten.value.profil_daten?.Name || 'charakter'}.pdf`)
  } catch (e) {
    bogenMeldung.value =
      e instanceof Error ? `Fehler: ${e.message}` : 'Charakterbogen konnte nicht erzeugt werden.'
  } finally {
    pdfLaedt.value = false
  }
}

function speichereBlob(blob: Blob, dateiname: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = dateiname
  a.click()
  URL.revokeObjectURL(url)
}

function downloadStatblock() {
  const blob = new Blob([statblockText.value], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${daten.value.profil_daten?.Name || 'charakter'}-statblock.txt`
  a.click()
  URL.revokeObjectURL(url)
}

const daten = computed(() => store.aktuellerCharakter!.charakter_daten)

const abgeleiteteWerte = computed(
  () =>
    store.abgeleiteteWerte ?? {
      parade: 2,
      robustheit: 4,
      bewegungsweite: 6,
      groesse: 0,
      bennys: 3,
      panzerung: 0,
      machtpunkte: 0,
      gebundene_machtpunkte: {} as Record<string, number>,
      zusatzwerte: {} as Record<string, string>,
    },
)

// Robustheit inkl. Rüstungsschutz wie im Original: "9 (2)" — der Klammerwert
// ist der Torso-Panzerungsanteil, der bereits in der Robustheit steckt.
const robustheitAnzeige = computed(() => {
  const { robustheit, panzerung } = abgeleiteteWerte.value
  return panzerung ? `${robustheit} (${panzerung})` : `${robustheit}`
})

// Alt-Format aus der Kivy-App: {volk_name: bool} — nur truthy Einträge sind gewählt
const gewaehlteVoelker = computed(() =>
  Object.entries(daten.value.voelker_selected || {})
    .filter(([, v]) => v)
    .map(([name]) => name)
    .join(', '),
)

// Talente, Handicaps und Besonderheiten der Abstammung stehen nur am Volk und
// nicht in selected_talente/selected_handicaps (Ausnahme: auto_talente wie
// Nachtsicht). Spiegelt _volk_sektion aus backend/app/services/charakterbogen.py:
// bevorzugt der im Charakter gespeicherte Volk-Snapshot, sonst der Setting-Katalog.
const volkEigenschaften = computed(() => {
  const gewaehlt = Object.entries(daten.value.voelker_selected || {}).find(([, v]) => v)
  if (!gewaehlt) return null
  const [name, eintrag] = gewaehlt

  const katalog = mergeKatalog(einstellungenStore.aktuellesSetting?.voelker, daten.value, 'voelker')
  const volk = (typeof eintrag === 'object' ? eintrag : null) ?? katalog[name]
  if (!volk) return null

  const bloecke = (
    [
      ['Talente', 'talente'],
      ['Handicaps', 'handicaps'],
      ['Besonderheiten', 'besonderheiten'],
    ] as const
  )
    .map(([titel, feld]) => ({
      titel,
      eintraege: ((volk[feld] ?? []) as string[]).map((text) => ({
        text,
        status: feld === 'handicaps' ? volkHandicapStatus(text) : undefined,
      })),
    }))
    .filter((block) => block.eintraege.length)

  return bloecke.length ? { name, bloecke } : null
})

// Nach der Erschaffung per Aufstieg abgekaufte bzw. reduzierte Handicaps der
// Abstammung (Journal-Einträge mit details.volk), je Anzeigename. Die
// Volk-Handicaps sind Freitexte ("Pazifist (Schwer) (...)"), daher Abgleich
// über die Anfangswörter (volkHandicapPasst).
const volkHandicapAenderungen = computed(() => {
  const katalog = mergeKatalog(einstellungenStore.aktuellesSetting?.handicaps, daten.value, 'handicaps') as Record<
    string,
    any
  >
  const anzeigename = (key: string) =>
    String(katalog[key]?.name ?? key.replace(/_(leicht|schwer)$/, '')).toLowerCase()

  const aenderungen = new Map<string, 'abgekauft' | 'reduziert'>()
  for (const e of daten.value.steigerungs_journal?.entries ?? []) {
    const name = e.details?.name
    if (!e.details?.volk || !name) continue
    if (e.type === 'handicap_entfernt') aenderungen.set(anzeigename(name), 'abgekauft')
    else if (e.type === 'handicap_reduziert' && !aenderungen.has(anzeigename(name)))
      aenderungen.set(anzeigename(name), 'reduziert')
  }
  return aenderungen
})

// Wortweiser Vergleich ohne Satzzeichen ("Schwäche: Silber (...)" ↔ "Schwäche
// (Silber)"); das erste Wort darf ein Kompositum sein ("Meeresphobie" ↔ "Phobie")
const woerter = (text: string) => text.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean)

function volkHandicapPasst(name: string, text: string): boolean {
  const n = woerter(name)
  const t = woerter(text)
  if (!n.length || t.length < n.length || n.slice(1).some((w, i) => t[i + 1] !== w)) return false
  return t[0] === n[0] || (n[0].length >= 4 && t[0].endsWith(n[0]))
}

function volkHandicapStatus(text: string): 'abgekauft' | 'reduziert' | undefined {
  for (const [name, status] of volkHandicapAenderungen.value) {
    if (volkHandicapPasst(name, text)) return status
  }
  return undefined
}

const volkHandicapAnzahl = computed(
  () =>
    volkEigenschaften.value?.bloecke
      .find((b) => b.titel === 'Handicaps')
      ?.eintraege.filter((e) => e.status !== 'abgekauft').length ?? 0,
)

const besitz = computed(() =>
  Object.entries(daten.value.ausruestung_selected ?? {})
    .filter(([, e]: [string, any]) => (e.anzahl ?? 0) > 0)
    .map(([name, e]: [string, any]) => ({
      name,
      anzahl: e.anzahl ?? 1,
      angelegt: e.angelegt ?? false,
    }))
    .sort((a, b) => a.name.localeCompare(b.name)),
)

const superkraftWerte = computed(() => store.abgeleiteteWerte?.superkraefte ?? null)

// Gewählte Superkräfte inkl. Gesamtkosten (Punkte + gewählte Modifikatoren),
// analog zur Berechnung im Superkräfte-Tab.
const gewaehlteSuperkraefte = computed(() =>
  Object.entries(daten.value.selected_superkraefte ?? {})
    .map(([name, eintrag]: [string, any]) => {
      const modSumme = Object.values<number>(eintrag.modifikatoren ?? {}).reduce(
        (a, b) => a + b,
        0,
      )
      return { name, gesamt: (eintrag.punkte ?? 0) + modSumme }
    })
    .sort((a, b) => a.name.localeCompare(b.name)),
)

onMounted(() => {
  if (!store.abgeleiteteWerte) store.berechneWerte()
})

const aktiveFertigkeiten = computed(() => {
  const all = daten.value.fertigkeiten || {}
  const result: Record<string, any> = {}
  for (const [key, val] of Object.entries(all)) {
    const f = val as any
    // Eine Fertigkeit ist gelernt, wenn sie eine Grundfertigkeit ist, explizit
    // ausgewählt wurde oder über den ungelernten Grundzustand (W4-2) hinaus
    // gesteigert wurde. Letzteres deckt importierte Archetypen ab, bei denen
    // gesteigerte Fertigkeiten teils mit ausgewaehlt=false gespeichert sind.
    const wert = f.wuerfel?.value ?? 4
    const modifier = f.wuerfel?.modifier ?? -2
    const gelernt = wert > 4 || modifier > -2
    if (f.ausgewaehlt || f.grundfertigkeit || gelernt) {
      result[key] = val
    }
  }
  return result
})

// Zu schwere Rüstung: Abzug auf Geschicklichkeit und deren Fertigkeiten (aus /berechne)
function ruestungMalus(name: string): number {
  const w = store.abgeleiteteWerte
  return w?.ruestung_malus_ziele?.includes(name) ? (w.ruestung_malus ?? 0) : 0
}

function formatWuerfel(wert: number, modifier: number): string {
  if (modifier > 0) return `W${wert}+${modifier}`
  if (modifier < 0) return `W${wert}${modifier}`
  return `W${wert}`
}

// Steigerungs-Journal wie die Sektion "Steigerungen" im Original-Charakterbogen
// (utils/html_utils.py der Kivy-App): Historie-Einträge bevorzugt, sonst das
// Kauf-Journal aus Kivy-Importen/Archetypen. Dessen Zeilen tragen keinen Rang —
// Erschaffungs-Käufe erscheinen als "Start", mit Aufstiegen bezahlte werden über
// die laufende Summe der ausgegebenen Aufstiege dem damaligen Rang zugeordnet.
const STEIGERUNGS_TYPEN: Record<string, string> = {
  attribut_steigerung: 'Attribut',
  fertigkeit_steigerung: 'Fertigkeit',
  talent_hinzugefuegt: 'Talent',
  talent_entfernt: 'Talent',
  handicap_hinzugefuegt: 'Handicap',
  handicap_entfernt: 'Handicap',
  handicap_reduziert: 'Handicap',
  macht_hinzugefuegt: 'Macht',
  macht_entfernt: 'Macht',
}

const COST_ENTRY_TYPEN: Record<string, string> = {
  attribut: 'Attribut',
  fertigkeit: 'Fertigkeit',
  talent: 'Talent',
  handicap: 'Handicap',
  macht: 'Macht',
}

function formatKosten(kosten: number | string | undefined, einheit: string | undefined): string {
  if (kosten === undefined || kosten === null || kosten === '') return ''
  return `${kosten} ${einheit ?? ''}`.trim()
}

interface SteigerungsZeile {
  rang: string
  typ: string
  name: string
  kosten: string
  // Verweis für /aufstieg/rueckgaengig: Eintrags-ID, Alt-Einträge "#<index>"
  ref?: string
}

// Journal-Einträge lassen sich nach der Erschaffung einzeln zurücknehmen;
// das Backend prüft, ob spätere Aufstiege davon abhängen
const rueckgaengigMoeglich = computed(
  () => !!daten.value.char_gen_completed && !!daten.value.steigerungs_journal?.entries?.length,
)
const rueckgaengigMeldung = ref('')
const rueckgaengigMeldungSichtbar = ref(false)
const rueckgaengigBestaetigung = ref(false)
const rueckgaengigRef = ref('')

async function nimmZurueck(ref_: string, ignoriere = false) {
  rueckgaengigBestaetigung.value = false
  const result = await store.spiellogikAktion('aufstieg/rueckgaengig', ref_, ignoriere)
  if (result.success) return
  rueckgaengigMeldung.value = result.message
  if (result.bestaetigung_moeglich) {
    rueckgaengigRef.value = ref_
    rueckgaengigBestaetigung.value = true
  } else if (result.message) {
    rueckgaengigMeldungSichtbar.value = true
  }
}

const steigerungen = computed<SteigerungsZeile[]>(() => {
  const journal = daten.value.steigerungs_journal
  if (!journal) return []

  if (journal.entries?.length) {
    return journal.entries
      .map((e, index) => ({ e, ref: e.id ?? `#${index}` }))
      .filter(({ e }) => e.type in STEIGERUNGS_TYPEN)
      .map(({ e, ref }) => {
        const details = e.details ?? {}
        let name = details.name ?? ''
        if (e.type === 'attribut_steigerung' || e.type === 'fertigkeit_steigerung') {
          name = `${name}: W${details.von ?? ''} → W${details.nach ?? ''}`
        } else if (e.type.includes('entfernt')) {
          name = `${name} (entfernt)`
        } else if (e.type === 'handicap_reduziert') {
          name = `${name} (reduziert)`
        }
        return {
          rang: e.rang ?? '',
          typ: STEIGERUNGS_TYPEN[e.type],
          name,
          kosten: formatKosten(details.kosten ?? details.punkte, details.kosten_typ),
          ref,
        }
      })
  }

  let ausgegebeneAufstiege = 0
  return (journal.cost_entries ?? []).map((e) => {
    let rang = 'Start'
    if ((e.zahlungsquelle ?? '').toLowerCase().includes('aufstieg')) {
      if (typeof e.kosten === 'number') ausgegebeneAufstiege += e.kosten
      rang = rangFuerAufstiege(ausgegebeneAufstiege)
    }
    let name = e.name ?? ''
    if (e.wert && (e.typ === 'attribut' || e.typ === 'fertigkeit')) {
      name = `${name}: W${e.wert}`
    }
    return {
      rang,
      typ: COST_ENTRY_TYPEN[e.typ ?? ''] ?? e.typ ?? '',
      name,
      kosten: formatKosten(e.kosten, e.zahlungsquelle),
    }
  })
})

// Rang-Grenzen wie backend/app/services/aufstiege.py (RANG_MAPPING)
const RANG_GRENZEN: [number, string][] = [
  [16, 'Legendär'],
  [12, 'Heroisch'],
  [8, 'Veteran'],
  [4, 'Fortgeschritten'],
  [0, 'Anfänger'],
]

function rangFuerAufstiege(ausgegeben: number): string {
  const treffer = RANG_GRENZEN.find(([min]) => ausgegeben >= min)
  return treffer ? treffer[1] : 'Anfänger'
}
</script>
