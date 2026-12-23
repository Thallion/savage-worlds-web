<template>
  <v-card flat>
    <v-card-text>
      <v-alert type="info" density="compact" class="mb-4">
        Freie Talent-Slots: <strong>{{ verbleibendeTalente }}</strong> ·
        Handicap-Punkte: <strong>{{ verbleibendeHandicapPunkte }}</strong>
        — ein Talent kostet 1 Slot oder 2 Handicap-Punkte
        <template v-if="pathfinderKostenlosHinweis">
          · {{ pathfinderKostenlosHinweis }}
        </template>
      </v-alert>

      <v-snackbar v-model="meldungSichtbar" :timeout="4000">{{ meldung }}</v-snackbar>

      <!-- "Trotzdem auswählen" bei nicht erfüllten Voraussetzungen / zu hohem Rang -->
      <v-dialog v-model="bestaetigungSichtbar" max-width="480">
        <v-card>
          <v-card-title>
            {{ bestaetigungEntfernen ? 'Abhängige Aufstiege' : 'Prüfung nicht bestanden' }}
          </v-card-title>
          <v-card-text>{{ bestaetigungMeldung }}</v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="bestaetigungSichtbar = false">Abbrechen</v-btn>
            <v-btn
              color="warning"
              variant="tonal"
              @click="bestaetigungEntfernen ? trotzdemEntfernen() : trotzdemWaehlen()"
            >
              {{ bestaetigungEntfernen ? 'Trotzdem entfernen' : 'Trotzdem auswählen' }}
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>

      <!-- Ausgewählte Talente (Mehrfachauswahl als "Name ×n") -->
      <div v-if="selectedTalente.length" class="mb-4">
        <h3 class="text-subtitle-1 mb-2">Ausgewählt</h3>
        <v-chip
          v-for="[name, anzahl] in Object.entries(talentAnzahl)"
          :key="name"
          closable
          color="secondary"
          class="mr-2 mb-2 talent-chip"
          @click:close="entferneTalent(name)"
        >
          {{ name }}{{ anzahl > 1 ? ` ×${anzahl}` : '' }}
          <template v-if="hatWahl(name)">
            <span class="ml-1">({{ wahlText(name) }})</span>
            <v-btn
              icon="mdi-pencil"
              size="x-small"
              variant="text"
              density="comfortable"
              title="Auswahl ändern"
              @click.stop="oeffneWahl(name)"
            />
          </template>
        </v-chip>
      </div>

      <ElementEditor ref="elementEditor" typ="talente" />

      <div class="d-flex ga-2 flex-wrap align-center mb-2">
        <v-text-field
          v-model="suche"
          label="Talent suchen..."
          prepend-inner-icon="mdi-magnify"
          clearable
          density="compact"
          hide-details
          style="min-width: 220px; max-width: 300px"
        />
        <v-select
          v-model="kategorieFilter"
          :items="kategorien"
          label="Kategorie"
          density="compact"
          hide-details
          style="max-width: 200px"
        />
        <v-select
          v-model="rangFilter"
          :items="['Alle', 'Anfänger', 'Fortgeschritten', 'Veteran', 'Heroisch', 'Legendär']"
          label="Rang-Filter"
          density="compact"
          hide-details
          style="max-width: 180px"
        />
        <v-select
          v-model="sortOption"
          :items="['Name', 'Rang', 'Kategorie']"
          label="Sortierung"
          density="compact"
          hide-details
          style="max-width: 150px"
        />
        <v-btn
          :icon="sortAbsteigend ? 'mdi-sort-descending' : 'mdi-sort-ascending'"
          size="small"
          variant="text"
          :title="sortAbsteigend ? 'Absteigend' : 'Aufsteigend'"
          @click="sortAbsteigend = !sortAbsteigend"
        />
        <v-switch
          v-model="nurGewaehlte"
          label="Nur gewählte"
          density="compact"
          hide-details
          color="primary"
        />
        <v-switch
          v-model="nurVerfuegbare"
          label="Nur verfügbare"
          density="compact"
          hide-details
          color="primary"
        />
      </div>

      <v-list density="compact">
        <v-list-item
          v-for="(talent, name) in gefilterteTalente"
          :key="name"
          class="talent-eintrag"
          @click="waehleTalent(String(name))"
        >
          <template #prepend>
            <v-icon :color="talentAnzahl[String(name)] ? 'success' : ''">
              {{ talentAnzahl[String(name)] ? 'mdi-check-circle' : 'mdi-circle-outline' }}
            </v-icon>
          </template>
          <v-list-item-title>
            {{ talent.name || name }}
            <v-chip
              v-if="(talentAnzahl[String(name)] ?? 0) > 1 && !istMehrfach(String(name))"
              size="x-small"
              color="success"
              class="ml-1"
            >
              ×{{ talentAnzahl[String(name)] }}
            </v-chip>
            <v-chip size="x-small" class="ml-1">{{ RANG_NAMEN[talent.rang] ?? talent.rang }}</v-chip>
            <v-chip v-if="talent.kategorie" size="x-small" class="ml-1" variant="outlined">
              {{ talent.kategorie }}
            </v-chip>
            <v-chip
              v-if="istMehrfach(String(name))"
              size="x-small"
              class="ml-1"
              color="primary"
              variant="outlined"
              prepend-icon="mdi-plus-box-multiple-outline"
              title="Dieses Talent kann mehrfach gewählt werden"
            >
              mehrfach
            </v-chip>
          </v-list-item-title>
          <v-list-item-subtitle v-if="talent.voraussetzungen?.length" class="text-wrap">
            Voraussetzungen: {{ talent.voraussetzungen.join(', ') }}
          </v-list-item-subtitle>
          <template #append>
            <template v-if="istMehrfach(String(name)) && talentAnzahl[String(name)]">
              <v-btn
                icon="mdi-minus"
                size="x-small"
                variant="tonal"
                color="secondary"
                title="Eine Kopie entfernen"
                @click.stop="entferneTalent(String(name))"
              />
              <span class="mx-1 text-body-2">×{{ talentAnzahl[String(name)] }}</span>
              <v-btn
                icon="mdi-plus"
                size="x-small"
                variant="tonal"
                color="primary"
                class="mr-2"
                title="Weitere Kopie wählen"
                @click.stop="waehleTalent(String(name))"
              />
            </template>
            <v-btn
              icon="mdi-information-outline"
              size="x-small"
              variant="text"
              title="Beschreibung"
              @click.stop="beschreibungDialog?.oeffne(talent, String(name))"
            />
            <v-btn
              icon="mdi-pencil"
              size="x-small"
              variant="text"
              title="Bearbeiten"
              @click.stop="elementEditor?.bearbeiteElement(String(name))"
            />
            <v-btn
              icon="mdi-delete-outline"
              size="x-small"
              variant="text"
              title="Löschen"
              @click.stop="elementEditor?.loescheElement(String(name))"
            />
          </template>
        </v-list-item>
      </v-list>

      <BeschreibungDialog ref="beschreibungDialog" />
      <TalentWahlDialog ref="talentWahlDialog" />
    </v-card-text>
  </v-card>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useCharakterStore } from '@/stores/charakter'
import { useEinstellungenStore } from '@/stores/einstellungen'
import { api } from '@/api/client'
import ElementEditor from '@/components/charakter/ElementEditor.vue'
import BeschreibungDialog from '@/components/charakter/BeschreibungDialog.vue'
import TalentWahlDialog from '@/components/charakter/TalentWahlDialog.vue'
import { talentWahl } from '@/utils/talentWahl'
import { mergeKatalog } from '@/utils/settingElemente'
import { RANG_ORDNUNG, sortiertesObjekt } from '@/utils/sortierung'

const store = useCharakterStore()
const einstellungenStore = useEinstellungenStore()
const elementEditor = ref<InstanceType<typeof ElementEditor> | null>(null)
const beschreibungDialog = ref<InstanceType<typeof BeschreibungDialog> | null>(null)
const talentWahlDialog = ref<InstanceType<typeof TalentWahlDialog> | null>(null)
const suche = ref('')
const rangFilter = ref('Alle')
const kategorieFilter = ref('Alle Kategorien')
const sortOption = ref('Name')
const sortAbsteigend = ref(false)
const nurGewaehlte = ref(false)
const nurVerfuegbare = ref(false)

const daten = computed(() => store.aktuellerCharakter!.charakter_daten)
const selectedTalente = computed(() => daten.value.selected_talente || [])
// Kopien pro Talent (Mehrfachauswahl, z. B. "Neue Mächte" ×2)
const talentAnzahl = computed(() => {
  const anzahl: Record<string, number> = {}
  for (const name of selectedTalente.value) anzahl[name] = (anzahl[name] ?? 0) + 1
  return anzahl
})
// Savage Pathfinder: ein Klassen-, Hintergrund- oder Expertentalent ist bei der Erschaffung kostenlos
const pathfinderKostenlosHinweis = computed(() => {
  if (daten.value.char_gen_completed) return ''
  if (!daten.value.active_setting_name?.toLowerCase().includes('pathfinder')) return ''
  return (daten.value.pathfinder_kostenlose_talente_gewaehlt ?? 0) > 0
    ? 'kostenloses Talent eingelöst'
    : 'ein Klassen-Talent (oder Hintergrund-/Expertentalent) ist kostenlos'
})
// Talente, die laut Regeln mehrfach wählbar sind ("+"/"−" in der Liste)
const mehrfachWaehlbar = ref<Set<string>>(new Set())
api
  .get<{ mehrfach_waehlbar: string[] }>('/spiellogik/talente/mehrfach')
  .then((r) => (mehrfachWaehlbar.value = new Set(r.mehrfach_waehlbar)))
  .catch(() => {})
function istMehrfach(name: string) {
  // Das Setting kann die allgemeine Liste überstimmen
  if (talente.value[name]?.mehrfach === false) return false
  return (
    !!talente.value[name]?.mehrfach ||
    mehrfachWaehlbar.value.has(name) ||
    mehrfachWaehlbar.value.has(talente.value[name]?.name)
  )
}
// Talente mit eigener Auswahl (Savage Aventurien: z. B. Bevorzugte Mächte, Magische Handlung)
function hatWahl(name: string) {
  return !!talente.value[name]?.wahl
}
function wahlText(name: string) {
  const gewaehlt = Array.from({ length: talentAnzahl.value[name] ?? 0 }, (_, i) =>
    talentWahl(daten.value, name, i),
  ).flat()
  return gewaehlt.join(', ') || 'noch offen'
}
function oeffneWahl(name: string) {
  talentWahlDialog.value?.oeffne(name, talente.value[name])
}
const verbleibendeTalente = computed(() => daten.value.verbleibende_talente ?? 0)
const verbleibendeHandicapPunkte = computed(() => daten.value.verbleibende_handicap_punkte ?? 0)

const meldung = ref('')
const meldungSichtbar = ref(false)

const bestaetigungSichtbar = ref(false)
const bestaetigungMeldung = ref('')
const bestaetigungTalent = ref('')
// Nach der Erschaffung: Abwählen bricht ggf. Voraussetzungen späterer Aufstiege
const bestaetigungEntfernen = ref(false)

const talente = computed(() =>
  mergeKatalog(einstellungenStore.aktuellesSetting?.talente, daten.value, 'talente'),
)

const RANG_NAMEN: Record<string, string> = {
  A: 'Anfänger',
  F: 'Fortgeschritten',
  V: 'Veteran',
  H: 'Heroisch',
  L: 'Legendär',
}

const kategorien = computed(() => [
  'Alle Kategorien',
  ...[...new Set(
    Object.values(talente.value)
      .filter((t: any) => t.aktiv !== false)
      .map((t: any) => t.kategorie as string)
      .filter(Boolean),
  )].sort(),
])

// "Nur verfügbare": Rang- und Voraussetzungs-Prüfung liegt im Backend
const verfuegbareTalente = ref<Set<string> | null>(null)
watch(
  [nurVerfuegbare, daten],
  async ([aktiv]) => {
    if (!aktiv) {
      verfuegbareTalente.value = null
      return
    }
    const result = await api.post<{ verfuegbar: string[] }>('/spiellogik/talente/verfuegbar', {
      charakter_daten: daten.value,
    })
    verfuegbareTalente.value = new Set(result.verfuegbar)
  },
  { immediate: false },
)

const gefilterteTalente = computed(() => {
  const result: Record<string, any> = {}
  for (const [key, val] of Object.entries(talente.value)) {
    const t = val as any
    if (t.aktiv === false && !selectedTalente.value.includes(key)) continue
    if (suche.value) {
      const s = suche.value.toLowerCase()
      if (
        !key.toLowerCase().includes(s) &&
        !t.name?.toLowerCase().includes(s) &&
        !t.beschreibung?.toLowerCase().includes(s)
      )
        continue
    }
    if (rangFilter.value !== 'Alle' && (RANG_NAMEN[t.rang] ?? t.rang) !== rangFilter.value) continue
    if (kategorieFilter.value !== 'Alle Kategorien' && t.kategorie !== kategorieFilter.value)
      continue
    if (nurGewaehlte.value && !selectedTalente.value.includes(key)) continue
    if (
      nurVerfuegbare.value &&
      verfuegbareTalente.value &&
      !verfuegbareTalente.value.has(key) &&
      !selectedTalente.value.includes(key)
    )
      continue
    result[key] = val
  }
  const schluessel =
    sortOption.value === 'Rang'
      ? (_n: string, t: any) => RANG_ORDNUNG[t.rang] ?? 99
      : sortOption.value === 'Kategorie'
        ? (_n: string, t: any) => (t.kategorie ?? '').toLowerCase()
        : (n: string) => n.toLowerCase()
  return sortiertesObjekt(result, schluessel, sortAbsteigend.value)
})

async function waehleTalent(name: string) {
  const result = await store.spiellogikAktion('talent/waehlen', name)
  if (result.success && hatWahl(name)) oeffneWahl(name)
  if (!result.success && result.bestaetigung_moeglich) {
    bestaetigungTalent.value = name
    bestaetigungEntfernen.value = false
    bestaetigungMeldung.value = `${result.message}. Trotzdem auswählen?`
    bestaetigungSichtbar.value = true
  } else if (!result.success && result.message) {
    meldung.value = result.message
    meldungSichtbar.value = true
  }
}

async function trotzdemWaehlen() {
  bestaetigungSichtbar.value = false
  const result = await store.spiellogikAktion('talent/waehlen', bestaetigungTalent.value, true)
  if (result.success && hatWahl(bestaetigungTalent.value)) oeffneWahl(bestaetigungTalent.value)
  if (!result.success && result.message) {
    meldung.value = result.message
    meldungSichtbar.value = true
  }
}

async function entferneTalent(name: string) {
  const result = await store.spiellogikAktion('talent/entfernen', name)
  if (!result.success && result.bestaetigung_moeglich) {
    bestaetigungTalent.value = name
    bestaetigungEntfernen.value = true
    bestaetigungMeldung.value = `${result.message}. Trotzdem entfernen?`
    bestaetigungSichtbar.value = true
  } else if (!result.success && result.message) {
    meldung.value = result.message
    meldungSichtbar.value = true
  }
}

async function trotzdemEntfernen() {
  bestaetigungSichtbar.value = false
  const result = await store.spiellogikAktion('talent/entfernen', bestaetigungTalent.value, true)
  if (!result.success && result.message) {
    meldung.value = result.message
    meldungSichtbar.value = true
  }
}
</script>

<style scoped>
/* Hochformat (Smartphone): Aktions-Buttons unter den Text statt daneben,
   damit Name, Kennzeichnungen und Beschreibung die volle Breite nutzen. */
@media (max-width: 599.98px) {
  .talent-eintrag {
    --v-list-prepend-gap: 12px;
    grid-template-areas:
      'prepend content'
      'prepend append';
    grid-template-columns: max-content 1fr;
  }

  .talent-eintrag :deep(.v-list-item__prepend) {
    align-self: start;
    padding-top: 2px;
  }

  .talent-eintrag :deep(.v-list-item__append) {
    justify-self: end;
  }

  .talent-eintrag :deep(.v-list-item-title) {
    white-space: normal;
  }

  /* Lange Namen im Chip umbrechen statt abschneiden */
  .talent-chip {
    height: auto;
    min-height: 32px;
    padding-top: 4px;
    padding-bottom: 4px;
    white-space: normal;
  }
}
</style>
