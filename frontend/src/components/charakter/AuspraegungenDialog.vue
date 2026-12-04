<template>
  <v-dialog v-model="sichtbar" max-width="640" scrollable>
    <v-card>
      <v-card-title class="text-wrap">Ausprägungen: {{ machtName }}</v-card-title>
      <v-card-subtitle class="text-wrap">
        Welche Zauber bzw. Liturgien beherrscht der Charakter? Fehlt einer, unten als eigene
        Ausprägung ergänzen. Jederzeit änderbar.
      </v-card-subtitle>
      <div v-if="auspraegungen.length" class="d-flex ga-2 align-center px-4 pt-2">
        <v-text-field
          v-model="suche"
          label="Ausprägung suchen..."
          prepend-inner-icon="mdi-magnify"
          clearable
          density="compact"
          hide-details
        />
        <v-switch
          v-model="nurGewaehlte"
          label="Nur gewählte"
          density="compact"
          hide-details
          color="primary"
          class="flex-grow-0"
        />
      </div>
      <v-card-text style="max-height: 60vh">
        <v-list v-if="auspraegungen.length" density="compact">
          <v-list-item
            v-for="a in gefiltert"
            :key="a.name"
            @click="umschalten(a.name)"
          >
            <template #prepend>
              <v-checkbox-btn :model-value="auswahl.has(a.name)" @click.stop="umschalten(a.name)" />
            </template>
            <v-list-item-title class="text-wrap">{{ a.name }}</v-list-item-title>
            <v-list-item-subtitle v-if="a.beschreibung" class="text-wrap" style="-webkit-line-clamp: unset">
              {{ a.beschreibung }}
            </v-list-item-subtitle>
          </v-list-item>
          <v-list-item v-if="!gefiltert.length" class="text-medium-emphasis">
            Keine Treffer.
          </v-list-item>
        </v-list>

        <div class="text-subtitle-2 mt-4 mb-1">Eigene Ausprägungen</div>
        <v-list v-if="eigene.length" density="compact">
          <v-list-item v-for="(a, i) in eigene" :key="a.name">
            <template #prepend>
              <v-icon size="small" class="mr-2">mdi-auto-fix</v-icon>
            </template>
            <v-list-item-title class="text-wrap">{{ a.name }}</v-list-item-title>
            <v-list-item-subtitle v-if="a.beschreibung" class="text-wrap" style="-webkit-line-clamp: unset">
              {{ a.beschreibung }}
            </v-list-item-subtitle>
            <template #append>
              <v-btn
                icon="mdi-delete-outline"
                size="x-small"
                variant="text"
                title="Eigene Ausprägung entfernen"
                @click="eigene.splice(i, 1)"
              />
            </template>
          </v-list-item>
        </v-list>
        <div class="d-flex flex-column ga-2 mt-2">
          <v-text-field
            v-model="neuName"
            label="Name (z. B. Manifesto)"
            density="compact"
            hide-details="auto"
            :error-messages="neuFehler"
            @keydown.enter.prevent="eigeneHinzufuegen"
          />
          <v-textarea
            v-model="neuBeschreibung"
            label="Beschreibung (optional)"
            density="compact"
            rows="2"
            auto-grow
            hide-details
          />
          <div>
            <v-btn
              size="small"
              variant="tonal"
              prepend-icon="mdi-plus"
              :disabled="!neuName.trim()"
              @click="eigeneHinzufuegen"
            >
              Eigene Ausprägung hinzufügen
            </v-btn>
          </div>
        </div>
      </v-card-text>
      <v-card-actions>
        <span class="text-caption text-medium-emphasis ml-2">
          {{ auswahl.size + eigene.length }} gewählt
        </span>
        <v-spacer />
        <v-btn variant="text" @click="sichtbar = false">Abbrechen</v-btn>
        <v-btn color="primary" variant="tonal" :loading="speichert" @click="uebernehmen">
          Übernehmen
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCharakterStore } from '@/stores/charakter'

interface Auspraegung {
  name: string
  beschreibung?: string
}

const emit = defineEmits<{ fehler: [meldung: string] }>()

const store = useCharakterStore()
const sichtbar = ref(false)
const machtName = ref('')
const auspraegungen = ref<Auspraegung[]>([])
const auswahl = ref(new Set<string>())
const suche = ref('')
const nurGewaehlte = ref(false)
const speichert = ref(false)
const eigene = ref<Auspraegung[]>([])
const neuName = ref('')
const neuBeschreibung = ref('')
const neuFehler = ref('')

const gefiltert = computed(() => {
  const s = suche.value?.toLowerCase() ?? ''
  return auspraegungen.value.filter(
    (a) =>
      (!nurGewaehlte.value || auswahl.value.has(a.name)) &&
      (!s || a.name.toLowerCase().includes(s) || a.beschreibung?.toLowerCase().includes(s)),
  )
})

function umschalten(name: string) {
  const neu = new Set(auswahl.value)
  if (neu.has(name)) neu.delete(name)
  else neu.add(name)
  auswahl.value = neu
}

function eigeneHinzufuegen() {
  const name = neuName.value.trim()
  if (!name) return
  const vorhanden = [...auspraegungen.value, ...eigene.value].find(
    (a) => a.name.toLowerCase() === name.toLowerCase(),
  )
  if (vorhanden) {
    if (auspraegungen.value.includes(vorhanden)) {
      // gibt es schon im Setting: einfach ankreuzen
      auswahl.value = new Set([...auswahl.value, vorhanden.name])
      neuName.value = ''
      neuBeschreibung.value = ''
      neuFehler.value = ''
    } else {
      neuFehler.value = 'Diese Ausprägung gibt es schon'
    }
    return
  }
  eigene.value = [...eigene.value, { name, beschreibung: neuBeschreibung.value.trim() }]
  neuName.value = ''
  neuBeschreibung.value = ''
  neuFehler.value = ''
}

function oeffne(name: string, macht: Record<string, any>) {
  machtName.value = name
  auspraegungen.value = macht?.auspraegungen ?? []
  const daten = store.aktuellerCharakter?.charakter_daten
  eigene.value = [...(daten?.eigene_auspraegungen?.[name] ?? [])]
  const settingNamen = new Set(auspraegungen.value.map((a) => a.name))
  const gewaehlt = (daten?.macht_auspraegungen?.[name] ?? []).filter((n) => settingNamen.has(n))
  auswahl.value = new Set(gewaehlt)
  neuName.value = ''
  neuBeschreibung.value = ''
  neuFehler.value = ''
  suche.value = ''
  nurGewaehlte.value = false
  sichtbar.value = true
}

async function uebernehmen() {
  if (neuName.value.trim()) {
    eigeneHinzufuegen()
    if (neuFehler.value) return
  }
  speichert.value = true
  try {
    const result = await store.spiellogikAktion('macht/auspraegungen', machtName.value, false, {
      auswahl: [...auswahl.value],
      eigene: eigene.value,
    })
    if (result.success) sichtbar.value = false
    else if (result.message) emit('fehler', result.message)
  } finally {
    speichert.value = false
  }
}

defineExpose({ oeffne })
</script>
