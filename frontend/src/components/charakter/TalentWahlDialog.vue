<template>
  <v-dialog v-model="sichtbar" max-width="520">
    <v-card>
      <v-card-title class="text-wrap">{{ talentName }}</v-card-title>
      <v-card-text>
        <p class="mb-4 text-medium-emphasis">
          Höchstens {{ anzahl }} {{ regel.bezeichnung ?? 'deiner Mächte' }}{{ wahlen.length > 1 ? ' je Wahl' : '' }}.
          Jederzeit änderbar.
        </p>
        <v-alert v-if="!eintraege.length" type="info" density="compact" variant="tonal">
          {{
            istListe
              ? 'Für die Tradition des Charakters gibt es keine Handlungen.'
              : 'Der Charakter hat noch keine Mächte. Die Auswahl lässt sich später nachholen.'
          }}
        </v-alert>
        <template v-else>
          <v-select
            v-for="(_, i) in wahlen"
            :key="i"
            v-model="wahlen[i]"
            :items="optionen(i)"
            :label="wahlen.length > 1 ? `${feldname} (${i + 1}. Wahl)` : feldname"
            :counter="anzahl"
            multiple
            chips
            closable-chips
            clearable
            class="mb-2"
          >
            <template v-if="istListe" #item="{ props: eintrag, item }">
              <v-list-item
                v-bind="eintrag"
                :prepend-icon="
                  wahlen[i].includes(item.value) ? 'mdi-checkbox-marked' : 'mdi-checkbox-blank-outline'
                "
              >
                <div class="text-caption text-medium-emphasis">{{ optionInfo(item.value) }}</div>
                <div class="text-caption">{{ regel.optionen?.[item.value]?.beschreibung }}</div>
              </v-list-item>
            </template>
          </v-select>
          <p v-for="h in hinweise" :key="h" class="text-caption text-medium-emphasis mb-2">{{ h }}</p>
        </template>
        <v-alert v-if="fehler" type="error" density="compact" variant="tonal">{{ fehler }}</v-alert>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="sichtbar = false">Abbrechen</v-btn>
        <v-btn v-if="ueberspringbar" color="warning" variant="tonal" @click="uebernehmen(true)">
          Trotzdem übernehmen
        </v-btn>
        <v-btn
          color="primary"
          variant="tonal"
          :loading="speichert"
          :disabled="!eintraege.length"
          @click="uebernehmen(false)"
        >
          Übernehmen
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCharakterStore } from '@/stores/charakter'
import { offeneGruppen, talentWahl, type WahlRegel } from '@/utils/talentWahl'
import { RANG_ORDNUNG } from '@/utils/sortierung'

const store = useCharakterStore()
const sichtbar = ref(false)
const talentName = ref('')
const regel = ref<WahlRegel>({ typ: 'maechte', anzahl: 1 })
const anzahl = computed(() => regel.value.anzahl)
const istListe = computed(() => regel.value.typ === 'liste')
const feldname = computed(() => (regel.value.bezeichnung?.split(' ')[0] ?? 'Mächte'))
// eine Auswahl je Kopie des Talents
const wahlen = ref<string[][]>([])
const speichert = ref(false)
const fehler = ref('')
// Rang oder Voraussetzung fehlt: per Bestätigung übergehbar
const ueberspringbar = ref(false)

const RAENGE = ['Anfänger', 'Fortgeschritten', 'Veteran', 'Heroisch', 'Legendär']
const charakterRang = computed(() => RAENGE.indexOf(store.abgeleiteteWerte?.rang ?? '') + 1 || 1)
const gruppen = computed(() => {
  const daten = store.aktuellerCharakter?.charakter_daten
  return daten ? offeneGruppen(daten, regel.value) : []
})
const hinweise = computed(() =>
  gruppen.value.map((g) => regel.value.gruppen?.[g].hinweis).filter((h): h is string => !!h),
)

// Mächte des Charakters bzw. die Handlungen seiner Tradition. Schon Gewähltes
// bleibt sichtbar, auch wenn die Tradition inzwischen fehlt.
const eintraege = computed(() => {
  if (!istListe.value)
    return [...(store.aktuellerCharakter?.charakter_daten.selected_maechte ?? [])].sort((a, b) =>
      a.localeCompare(b, 'de'),
    )
  return Object.entries(regel.value.optionen ?? {})
    .filter(([name, o]) => !o.gruppe || gruppen.value.includes(o.gruppe) || bisher.value.includes(name))
    .map(([name]) => name)
})
const bisher = ref<string[]>([])
// Den Rang des Talents selbst hat schon dessen Kauf geprüft
const talentRang = ref(1)

function rangFehlt(name: string) {
  const rang = regel.value.optionen?.[name]?.rang
  return !!rang && RANG_ORDNUNG[rang] > Math.max(charakterRang.value, talentRang.value) && !bisher.value.includes(name)
}

function optionInfo(name: string) {
  const o = regel.value.optionen?.[name]
  if (!o) return ''
  const mp = typeof o.machtpunkte === 'number' ? `${o.machtpunkte} MP` : o.machtpunkte && `MP ${o.machtpunkte}`
  return [RAENGE[RANG_ORDNUNG[o.rang] - 1], mp, o.macht, ...(o.voraussetzungen ?? [])]
    .filter(Boolean)
    .join(' · ')
}

// Volle Auswahl oder bei einer anderen Kopie vergeben: nicht mehr anwählbar
function optionen(kopie: number) {
  const eigene = wahlen.value[kopie]
  const andere = wahlen.value.filter((_, i) => i !== kopie).flat()
  return eintraege.value.map((m) => ({
    title: m,
    value: m,
    props: {
      disabled:
        !eigene.includes(m) &&
        (eigene.length >= anzahl.value || andere.includes(m) || rangFehlt(m)),
    },
  }))
}

function oeffne(name: string, talent: { rang: string; wahl: WahlRegel }) {
  const daten = store.aktuellerCharakter!.charakter_daten
  talentName.value = name
  regel.value = talent.wahl
  talentRang.value = RANG_ORDNUNG[talent.rang] ?? 1
  const kopien = daten.selected_talente.filter((t) => t === name).length
  wahlen.value = Array.from({ length: kopien }, (_, i) => [...talentWahl(daten, name, i)])
  bisher.value = wahlen.value.flat()
  fehler.value = ''
  ueberspringbar.value = false
  sichtbar.value = true
}

async function uebernehmen(trotzdem: boolean) {
  speichert.value = true
  ueberspringbar.value = false
  fehler.value = ''
  try {
    const result = await store.spiellogikAktion('talent/wahl', talentName.value, trotzdem, {
      wahlen: wahlen.value,
    })
    if (result.success) sichtbar.value = false
    else {
      fehler.value = result.message
      ueberspringbar.value = !!result.bestaetigung_moeglich
    }
  } finally {
    speichert.value = false
  }
}

defineExpose({ oeffne })
</script>
