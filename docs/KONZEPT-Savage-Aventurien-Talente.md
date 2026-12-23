# Konzept: Talente in Savage Aventurien entschlacken

Stand: 2026-12-23 · Status: **umgesetzt**, 477 → 417 Talente. Keine offenen Fehler

Grundlage: Kodex der Magie, Kodex des Götterwirkens, Fantasy-Kompendium (FK), Savage Pathfinder (SWPF)
und die ursprünglich 477 Talente in `backend/gamelogic/settings/Savage Aventurien.json`.

## 1. Kurzfassung

- **Umgesetzt:** Schule entfällt. Alle Klassenfassungen von „Bevorzugte Mächte“ sind **ein** Talent: drei eigene
  Mächte, gewählt per Dropdown. Mit den vier neuen Talenten und ohne die 18 Lebensring-Talente
  und Arkane Verbindung mit der Kirche Angrosch statt Großer Offenbarung, mit der Magischen Handlung und nach den Zusammenlegungen und Streichungen hat
  die Liste jetzt 417 statt 477 Einträge.
- **Umgesetzt:** Zauberspeicher ist ein Vorrat von 5 Machtpunkten (verbessert 10) für vorab gewirkte Zauber.
- **Umgesetzt:** Ringzauber sind keine Talente mehr, sondern Ausprägungen vorhandener Mächte. Der Lebensring ist ein
  Traditionsartefakt wie jedes andere.
- **Umgesetzt:** Auch die Kräfte aller anderen Traditionsartefakte sind Ausprägungen (Abschnitt 4.10).
- Unabhängig davon gibt es **Fehler im Bestand** (Abschnitt 2). Die Voraussetzungen und die Ausrüstung sind behoben.

**Leitprinzip: Bestehende Lösungen zuerst.** Für jede DSA-Idee gilt diese Reihenfolge:

1. Gibt es eine passende **Macht**? Dann genügt eine **Ausprägung**.
2. Gehört es zu einem Gegenstand? Dann genügt das **Traditionsartefakt**.
3. Gibt es ein passendes **Talent**? Dann kommt der DSA-Name in dessen Beschreibung.
4. Erst wenn es am Tisch etwas anderes *tut* als alles Vorhandene, wird es ein **neues Talent**.

## 2. Fehler im Bestand (unabhängig vom Umbau)

| Fund | Folge | Lösung |
|---|---|---|
| Die Prüfung akzeptiert für jede Voraussetzung wie `AH (Hexe)` **irgendeinen** arkanen Hintergrund | Ein Magier darf alle 6 Hexen- und 30 von 33 Geweihten-Talenten wählen; „Nur verfügbare“ filtert kaum | **Behoben** in allen Settings: Tradition wird geprüft, inklusive Listen, `beliebig` und `jeder außer …`. Kennt ein Setting den genannten AH nicht, genügt weiter ein beliebiger |
| Voraussetzung fest auf `Zaubern (VER)` | **Hexen können Hexenflüche nicht regulär wählen**, Elfen keine Elfenlieder. Auch Epische Meisterschaft, Energieschub, Schlachtenmagie und Seelenentzug sind für alle WIL-Zauberer gesperrt | **Behoben:** `Arkane Fertigkeit W…` nimmt die Fertigkeit des eigenen AH |
| Schamane zaubert mit `Zaubern (WIL)`, seine Talente verlangen `Glaube W8` | Geweihter Fetisch und Knochenkeule passen nicht zur Klasse | **behoben**, ebenfalls `Arkane Fertigkeit W8` |
| `Alchemist` bringt automatisch `AH (Alchemist)` mit, beide geben Mächte und Machtpunkte | 6 Mächte und **30 MP** statt 3 und 15 | **behoben:** Werte stehen nur noch im AH |
| `Barbar` erhält Berserker **und** Kampfrausch | dieselbe Wirkung doppelt | nur Kampfrausch |
| `AH (Hexe)` verspricht Vertrauten und Hex, vergibt aber nichts davon | Hexe ist schwächer als beschrieben | Vertrauter automatisch: **behoben**. Text verspricht keinen Hex mehr: **behoben** |
| `Mindestens zwei …-Talente`, `Volk: …`, `Elf oder Halbelf` werden nicht geprüft | z. B. Heiliger Champion ohne Vorstufen wählbar | **Behoben.** Nur Kultur, Gesinnung und einzelne Volksmerkmale (Tiefblick, Flinker Angreifer) kennt die App nicht |
| Machtpunkte aus Mystischen Mächten landen im allgemeinen Vorrat | laut FK sind es **getrennte** 10 MP | **behoben:** eigener Vorrat |
| Texte mit `$150.000`, „Auftreten“, „Aufmerksamkeit W8“ als Fertigkeit | passt nicht zum Setting | **behoben**; Einkommen als Lebensstil statt Betrag, Preise in Silbertalern |
| `Mirakel` verweist auf einen Gottheitsbonus, `Prophezeien` auf die Macht Weissagung; beides gibt es nicht | Talente laufen leer | **behoben** |
| Elf Waffen trugen DSA-Trefferpunkte statt Savage-Worlds-Werten, 18 weitere Einträge nannten im Text andere Werte als in der Tabelle | falscher oder gar kein Schaden | **behoben** |

## 3. Die drei Kernthemen

### 3.1 Bevorzugte Mächte (umgesetzt)

Bisher gab es sieben Talente für eine Idee: Schule (Text ohne Regelwirkung), Bevorzugte Macht, Bevorzugte Mächte
und deren Fassungen für Magier, Zauberer, Druide und Geweihter. Die Zauberer-Fassung verlangt zudem versehentlich
das FK-Talent „Zauberer“ statt der gleichnamigen Pathfinder-Klasse.

> **Bevorzugte Mächte** · Fortgeschritten · AH (beliebig), Arkane Fertigkeit W8
> Wähle drei deiner Mächte. Einmal pro Zug ignorierst du beim Wirken einer dieser Mächte bis zu 2 Punkte Abzüge.
> Freie Plätze darfst du später füllen. Mehrfach wählbar, jedes Mal mit drei anderen Mächten.

**Warum drei Mächte?** Der Kodex verlangt für die Merkmalskenntnis drei Zauber des Merkmals, und die
Pathfinder-Fassungen nennen ebenfalls je drei Mächte. Das passt zu beiden Vorlagen.

**Kein Merkmal wählen** (Rückmeldung aus der Spielrunde): Die Mächte sind keinen Merkmalen zugeordnet, die Wahl
hätte also keine Regelwirkung. Welches Merkmal die drei Mächte verbindet, ist Sache der Spielenden. Damit
entfallen auch eine Zuordnungstabelle und eine Sonderregel für Geweihte: Sie nehmen dasselbe Talent.

**Name:** „Bevorzugte Mächte“ statt „Merkmalskenntnis“, weil kein Merkmal gewählt wird und der Name auch für
Geweihte passt. „Merkmalskenntnis“ und „Aspektkenntnis“ stehen in der Beschreibung, damit die Suche sie findet.

**Bedienung:** ein Dropdown mit den eigenen Mächten, Mehrfachauswahl bis drei, je Kopie des Talents eines.

**Bestandscharaktere** werden beim Laden umgestellt: Jede alte Fassung bleibt als eine Kopie erhalten, samt den fest
vorgegebenen Mächten, soweit der Charakter sie beherrscht. Schule verschwindet; wurde sie bezahlt, kommt der Preis zurück.

### 3.2 Zauberspeicher (umgesetzt)

Bisher waren es 5 MP für eine festgelegte Macht, also ein schlechteres „Machtpunkte“. Im Kodex ist der Reiz ein
anderer: Der Zauber ist **vorab fertig gewirkt** und wird ohne Formel und Geste ausgelöst.

> **Zauberspeicher** · Fortgeschritten · AH (Magier, Kristallomant, Scharlatan), Arkane Fertigkeit W8
> Dein Artefakt fasst Zauber im Wert von **5 Machtpunkten**. Du wirkst sie vorher ganz normal, mit Probe und allen
> gewünschten Modifikatoren, und zahlst die Machtpunkte dabei. Ergebnis und Modifikatoren sind damit festgelegt.
> Solange du das Artefakt berührst, löst du einen gespeicherten Zauber als **begrenzte freie Aktion** aus, ohne Probe,
> Worte oder Gesten. Ziel und Ort bestimmst du beim Auslösen. Danach ist sein Platz wieder frei.
>
> **Verbesserter Zauberspeicher** · Veteran · Zauberspeicher
> Der Speicher fasst **10 Machtpunkte**.

- **Wie viele Zauber?** So viele, wie hineinpassen: etwa zwei bis drei mit 5 MP. Eine feste Zahl ist unnötig.
- **Begrenzte freie Aktion:** höchstens ein Zauber pro Zug, also drei Zauber in drei Runden wie gewünscht.
- **Grenze ist der Speicher selbst.** Wer am Vorabend füllt, geht mit 5 (10) MP mehr in den Tag, aber nur für genau
  die vorbereiteten Zauber. Das ist der Wert des Talents.
- **App:** keine neuen Felder. Was gerade gespeichert ist, ändert sich im Spiel und gehört auf den Notizzettel.

### 3.3 Talentwahl: die technische Grundlage (umgesetzt für Mächte)

Ein Talent kann jetzt eine Auswahl speichern:

```jsonc
// Setting
"Bevorzugte Mächte": { "mehrfach": true, "wahl": { "typ": "maechte", "anzahl": 3 } }

// Charakter: eine Liste je gewählter Kopie
"talent_wahlen": { "Bevorzugte Mächte": [["Strahl", "Barriere", "Geschoss"]] }
```

- Endpunkt `talent/wahl`, Dialog `TalentWahlDialog.vue`, Logik in `app/services/talent_wahlen.py`.
- Anzeige als „Bevorzugte Mächte (Strahl, Barriere, Geschoss)“ in Talente-Reiter, Übersicht, Bogen, PDF und Statblock.
- Eine leere oder unvollständige Wahl ist erlaubt und blockiert nichts.
- **Umgesetzt:** `"typ": "liste"` für Magische Handlungen (4.3). `"typ": "text"` für
  Lieblingswaffe, Erzfeind oder Gelehrter. Heute steht dort nirgends, *welche* Waffe gemeint ist.

## 4. Talente zusammenfassen

| # | Bisher | Künftig | Ersparnis |
|---|---|---|---|
| 4.1 | Schule + 6 × Bevorzugte Macht/Mächte | **Bevorzugte Mächte** (umgesetzt) | 6 |
| 4.2 | Epische Meisterschaft, Arkane Meisterschaft (Magier, Zauberer, Hexe), Göttliche Meisterschaft (allgemein, Druide, Geweihter) | **Epische Meisterschaft** (Veteran, wie im FK, umgesetzt) | 6 |
| 4.3 | Zusätzlicher, Großer und Grandioser Hex, Hexenflüche, Geodenrituale, Elfenlieder | **Magische Handlung** (umgesetzt) | 5 |
| 4.4 | Arkane Verbindung | gestrichen (umgesetzt), kein Talent Traditionsartefakt | 1 |
| 4.5 | 16 Ringzauber, Machtvolle Ringzauber, Bindung des Rings | **Ausprägungen** und Traditionsartefakt (umgesetzt) | 18 |
| 4.6 | Mystische Kräfte, Mystische Mächte (Schurke, Waldläufer, Inquisitor), Kampfsegen | gestrichen (umgesetzt), siehe unten | 5 |
| 4.7 | Entdeckung, Fortgeschrittene und Große Entdeckung; Alchemist + AH (Alchemist) | nur **AH (Alchemist)** (umgesetzt); auch Meisteralchemist I–III entfällt | 7 |
| 4.8 | Dubletten, siehe unten | jeweils ein Talent (umgesetzt) | 8 |
| 4.9 | Zauberer, Volles Rohr! | gestrichen (umgesetzt) | 2 |
| 4.10 | Bindung des Stabes, Fokus des Stabes, Flammenschwert, Kraftfokus, Kugelzauber, Dolch des Druiden | **Ausprägungen** (umgesetzt) | 6 |
| | | **Summe** | **64** |

**4.3 Magische Handlung (umgesetzt, alle 50 Handlungen in `LISTE-Magische-Handlungen.md`)** (Anfänger, AH einer passenden Tradition, mehrfach wählbar). Der Kodex nutzt genau diesen
Oberbegriff. Je Wahl erhältst du zwei Handlungen deiner Tradition; das Dropdown zeigt nur die eigenen:

| Tradition | Handlungen (Beispiele aus dem Kodex) |
|---|---|
| Hexe | Hexenflüche: Hexenschuss, Pech an den Hals wünschen, Zunge lähmen, Todesfluch (Heroisch) |
| Druide | Herrschaftsrituale: Figur der Schmerzen, Kristall der Herrschaft, Wurzel des Blutes |
| Schelm | Schelmenstreiche: Lachkrampf, Juckpulver, Schelmenkleister, Verschwindibus |
| Zaubertänzer | Zaubertänze: Tanz der Ermutigung, der Liebe, der Täuschung, des Feuers |
| Elf, Geode, Goblinzauberin, Runenschöpfer, Zibilja, Barde | Elfenlieder, Geodenrituale, Goblinrituale, Zauberrunen, Zibiljarituale, Zaubermelodien |

Jede Handlung ist ein Einzeiler nach festem Schema: *SW-Macht + Ausprägung + eine Besonderheit*. So bekommen
Schelm, Zaubertänzer, Zibilja, Goblinzauberin und Runenschöpfer erstmals eigenes Profil, ohne je eigene Talentliste.

**4.4 Kein Talent „Traditionsartefakt“ (verworfen).** Geplant war +1 auf die Arkane Fertigkeit, solange man das Artefakt
hält. Als Dauerbonus ist das zu stark: Bei W8 mit Wildcard-Würfel steigen Erfolge von 81 auf 92 %, Steigerungen von 25 auf
38 %. Es wäre ein Pflichttalent für alle. Aus demselben Grund entfällt *Arkane Verbindung* des Magiers (umgesetzt). Artefakte bleiben kostenlose Ausrüstung, an der einzelne Talente wie der Zauberspeicher hängen.

**4.5 Ringzauber sind Ausprägungen (umgesetzt).** Jeder Ringzauber nennt schon heute seine Macht. Der Geode lernt also die Macht
und hakt die Ausprägung an, wie jeder andere Zauberer. Der Lebensring ist sein Traditionsartefakt; unzerbrechlich
und nicht ablegbar bleibt er als Beschreibung.

| Macht | Neue Ausprägung | Früher eigener Ringzauber, jetzt Modifikator |
|---|---|---|
| Heilung | Heilkräfte der Natur | Machtvolle Heilkräfte: *Neutralisieren* |
| Elementarmanipulation | Beherrscher der Flammen, Macht über Regen | |
| Schadensfeld | Seelenfeuer | |
| Schutz vor Naturgewalten | Wasserbann | Machtvoller Wasserbann: *Zusätzliche Empfänger* |
| Abwehren | Wirbelnder Luftschild (nur Fernkampf) | Machtvoller Luftschild: *Zusätzliche Empfänger* |
| Fliegen | Launen des Windes | |
| Telekinese | Magnetismus | |
| Geschoss, Flächenschlag | Eiskristalle, Frostwelle | |
| Heiligtum | Schutzzone vor Bösem | |
| Teleportation | Weg durch Sumus Leib | Pforte durch Sumus Leib: *Zusätzliche Empfänger* |

Das sind 12 neue Ausprägungen statt 18 Talenten. Die Sonderregel „automatischer Erfolg ohne Probe“ entfällt.
**Bestandscharaktere:** Bezahlte Ringzauber werden beim Laden erstattet; beherrscht der Charakter die Macht schon, ist
die Ausprägung gleich angehakt. In lokaler Datenbank, Archetypen und Exporten betrifft das niemanden mehr.

**4.6 Mystische Kräfte:** *AH (Begabt)* leistet fast dasselbe: 15 MP und eine Macht wie Eigenschaft erhöhen, weitere über
Neue Mächte. Wirken ohne Probe passt nicht zu Aventurien. Geweihte lernen die Mächte des Kampfsegens als Liturgien.

**4.7 Alchemist:** Bomben, Mutagene und Entdeckungen stammen aus Pathfinder. Zauberalchimisten brauen Elixiere, das ist
*AH (Alchemist)* mit *Chemiker* und *Meisterlicher Alchemist*. Das +2 auf das Erkennen alchemistischer Gegenstände und VER W6
sind dorthin gewandert.

**4.8 Dubletten** (links entfallen):

| Entfällt | Bleibt |
|---|---|
| Schnelles Schießen, Verbessertes Schießen | Schnellfeuer, Verbessertes Schnellfeuer |
| Kampf mit zwei Waffen | Beidhändiger Kampf / Beidhändiger Fernkampf |
| Berserker | Kampfrausch, auch ohne Barbar wählbar |
| Kraftvoller Schlag | Wildling |
| Reflexbewegung | Unglaubliche Reflexe |
| Grabgesang | Klagelied |
| Lindernde Hand | Gnade |

**4.9 Streichen:** Das FK nimmt das Talent *Zauberer* ausdrücklich heraus, weil freies Wechseln der Ausprägung
Spezialisten verwässert. Das gilt für DSA-Zauber erst recht. *Volles Rohr!* setzt Waffen mit hoher Feuerrate voraus.

**4.10 Traditionsartefakte sind Fluff (umgesetzt).** Wie beim Lebensring gibt ein Artefakt keine Mächte, es zeigt nur, wie der
Zauber aussieht: Wer *Strahl* beherrscht, wirkt ihn als *Energiestrahl* aus dem Magierstab, mit normalen Kosten und normaler
Probe. 337 Fähigkeiten wurden so zu 257 neuen Ausprägungen mit dem Artefakt im Namen; auch die zwölf Ringzauber tragen
jetzt den Zusatz „(Lebensring)“.

- Die Bindung ist keine Ausprägung mehr: Jedes Artefakt ist an seinen Träger gebunden und im normalen Gebrauch unzerbrechlich.
- Gleiche Kräfte stehen nur einmal da, stärkere Stufen derselben Kraft sind zusammengelegt. Tägliche Gratiseffekte und
  Dauerboni entfallen.
- Zuordnungen, die nicht zum Text der Macht passten, sind berichtigt (z. B. Keulenwurf: Geschoss statt Telekinese;
  *Segen* wirkt ein Jahr lang auf Gemeinschaften und passt deshalb nicht zu persönlichem Glück).
- Kraftfokus gab einen W8 als Wild Die auf jede Zaubernprobe und entfällt aus demselben Grund wie die Arkane Verbindung (4.4).
- Talente bleiben Zauberspeicher, Geweihter Fetisch und Knochenkeule. Die Astralspeicher-Haube der Kristallomanten entfällt,
  weil sie den Zauberspeicher gedoppelt hätte.

## 5. Klassentalente aus Pathfinder und FK anpassen

| Klasse | Anpassung |
|---|---|
| **Magier** | Schule entfällt ohne Ersatz. Arkane Verbindung ebenfalls (umgesetzt). Sein Vorteil sind 7 Mächte und die Zauberbücher |
| **Alle Traditionen und Kirchen** | Einheitlich 15 MP zum Start (umgesetzt) |
| **Geweihte** | Die Paladin-Talente Niederstrecken des Unheiligen, Geweihte Aura und Gesegnetes Streitross gibt es nur noch für streitbare Kirchen: Praios, Rondra, Boron, Kor, Swafnir. Eine Tsa-Geweihte mit Schlachtross passt nicht. **Umgesetzt** |
| **Geweihte** | Die Sonderfertigkeiten der Kirchen bleiben; mit korrekter AH-Prüfung sieht jeder nur noch seine eigenen |
| **Offenbarung, Große Offenbarung** | Offenbarung einmal pro Begegnung, Große Offenbarung gestrichen (umgesetzt) |
| **Hexe** | Pathfinder-„Hex“ wird zum Hexenfluch (4.3); Vertrauter automatisch (umgesetzt) |
| **Schwertmagier** | Verlangt `AH (Magier)`, Zaubererinnerung einmal pro Tag (umgesetzt) |
| **Inquisitor** | Passt gut als Praios-Laie; Mystische Mächte gestrichen (umgesetzt) |
| **Kavalier** | Beispiele der Ordensfähigkeit durch aventurische Orden ersetzen und als Talentwahl führen |
| **Nekromant, Kristallomant** | Haben keine eigenen Talente. Bevorzugte Mächte, ihr Artefakt und (Kristallomant) der Zauberspeicher genügen fürs Erste |
| **Meisterschaften (43)** | Vorerst unverändert. Das sind Laufbahnen für lange Kampagnen; bei Bedarf eigener Durchgang |

## 6. Was wirklich fehlt

Nach dem Leitprinzip bleibt wenig übrig. **Alles umgesetzt:**

| Idee | Lösung |
|---|---|
| **Aura verbergen** | **Ausprägung** von *Arkanes entdecken/verbergen*. Die Macht verbirgt bereits eine Stunde lang, der Modifikator *Stark* gibt −2 auf das Entdecken. Kein Talent |
| **Flugsalbe** | **Eigenes Talent** (Anfänger, AH (Hexe)): Der bestrichene Besen trägt die Hexe eine Stunde lang mit Bewegungsweite 12, ohne Machtpunkte; im Kampf nur zum Landen. Als Ausprägung ginge das nicht: *Fliegen* dauert 5 Runden, kostet 3 MP und ist erst ab Veteran wählbar. Für den Flug im Kampf gibt es zusätzlich die Ausprägung *Hexenflug* von Fliegen, passend zum Artefakt Fluggerät |
| **Exorzist** (F, AH beliebig) | +2 auf Verbannen und Aufheben gegen Dämonen, Geister und Besessenheit |
| **Predigt** (A, Geweihte) | Einmal pro Sitzung für einen Bennie: Die nächste Furchtprobe aller Zuhörer gelingt automatisch, oder jeder erhält +1 auf eine Probe seiner Wahl |

**Schon abgedeckt, nicht nachbauen** (DSA-Name gern in die Beschreibung, damit die Suche ihn findet):

| DSA-Sonderfertigkeit | Vorhandenes Talent |
|---|---|
| Kraftkontrolle | Kanalisieren |
| Verbotene Pforten | Seelenentzug |
| Große Meditation | Machtpunkte |
| Magische Regeneration | Schnelle Machtregeneration |
| Improvisationszauberei | Stillzauberer |
| Merkmalskenntnis, Aspektkenntnis, Lieblingszauber, Lieblingsliturgie | Bevorzugte Mächte |

## 6a. Durchsicht vom 23.12.2026: Balancing und Lücken

Beide Tabellen, Holberker und Angrosch sind **umgesetzt**. Der Zwerg bleibt bewusst unverändert.

**Zu stark oder ausnutzbar**

| Fund | Vorschlag |
|---|---|
| **Offenbarung** (F, mehrfach): jede Runde eine Macht gratis als begrenzte freie Aktion | Einmal pro Begegnung, Machtpunkte normal zahlen, nicht mehrfach |
| **Geweihter Fetisch** (A): Wiederholung jeder misslungenen Probe, bei W8 also 96 statt 81 % Erfolg | Einmal pro Begegnung |
| **Elfenlieder** (A): +1 für alle, solange das Lied dauert, ohne Machtpunkte | 1 MP pro Lied, höchstens 5 Runden im Kampf; Probe auf Darbietung statt Verstand |
| **Hexenflüche** (A): Eigenschaft senken und Verstricken beliebig oft ohne Machtpunkte | Kostenlos nur einmal pro Begegnung, danach normale Kosten |
| **Mystische Kräfte** und verwandte Talente: die 10 gebundenen MP landen im allgemeinen Vorrat, ein Magier steigt so von 15 auf 25 | Getrennt ausgewiesen; Mystische Kräfte inzwischen gestrichen (4.6), die Regel gilt noch für Schattentänzer III |
| **Alchemist**: 6 Mächte und 30 MP, weil Klasse und AH doppelt zählen | Werte nur im AH |
| **Zaubererinnerung** (V): alle Machtpunkte zurück, ohne Begrenzung | Einmal pro Tag |
| **Flugsalbe** (A): beliebig oft eine Stunde Flug | Einmal pro Tag |

**Zu schwach oder ohne Funktion**

| Fund | Vorschlag |
|---|---|
| **Fey, Schelm, Scharlatan, Golembauer**: nur 2 Mächte, Magier 7 | Fey 4, die anderen 3 |
| **Schwertmagier**: weder Mächte noch Machtpunkte | AH (Magier) als Voraussetzung |
| **Gjalsker Tierkrieger**: Verwandlung kostet Machtpunkte, die er nicht hat | Einmal pro Tag je eine Stunde, ohne Machtpunkte |
| **Mirakel**: der genannte Bonus fehlt | +2 auf eine Probe, die zur Gottheit passt |
| **Prophezeien**: nennt die Macht Weissagung | Macht Vision, einmal pro Tag |
| **Große Offenbarung, Hex-Talente**: keine konkrete Regel | **Erledigt:** Große Offenbarung gestrichen, Hex-Talente in Magische Handlung (4.3) |
| **Flammenschwert** (V): Schaden „VE+W8“, dazu laufende Kosten | **Erledigt:** gestrichen, jetzt Ausprägung von *Waffe verbessern* (4.10) |
| **Aves, Ifirn**: nur eine Nischen-Sonderfertigkeit; Praios, Phex, Rondra und Kor erhalten vollwertige Talente | Aves zusätzlich Flink, Ifirn zusätzlich Tierempathie |

**Völker** (Punkte nach Savage Worlds, Soll 2; grob gerechnet): Zwerg 4, Halbork 3, Mensch und Halbelf 2, Elf, Ork,
Goblin und Achaz etwa 1, Holberker 0. Holberker haben jetzt zusätzlich Stärke W6; der Zwerg behält die Magische Abwehr.

**Aus den Kodizes noch offen**

- **Magische Handlungen** (4.3) sind umgesetzt. Schelm, Zibilja, Zaubertänzer, Goblinzauberin und Runenschöpfer haben
  damit eigenes Profil.
- **Kirchen:** Angrosch ist umgesetzt (nur Zwerge, Sonderfertigkeiten wie Ingerimm). Marbo, Levthan, Numinoru und der
  Namenlose Kult fehlen: Marbo läuft über Boron, der Rest gehört der Spielleitung.
- **Traditionen:** Zauberbarde, Brobim-Geode, Darna, Qabalyamagier und Meistertalentierte sind mit Barde, Geode, Hexe,
  Magier und Begabt abgedeckt. Animist und Bannzeichner bei Bedarf.
- **Bewusst weglassen:** Akademiestile, Entrückung, Kraftknoten, Reversalis, Blutmagie-Stufen, Hohe Weihe (entspricht
  Machtpunkte), Weihe- und Predigtvarianten.

## 7. Umsetzung in Etappen

| Etappe | Inhalt | Nutzen |
|---|---|---|
| **0** | Ausrüstung, Bevorzugte Mächte mit Talentwahl, Voraussetzungen, Zauberspeicher, Flugsalbe, Exorzist, Predigt, Aura verbergen, Ringzauber | **erledigt** |
| **A** | Übrige Fehler aus Abschnitt 2 mit Tests | Fast alles **erledigt** (6a). Barbar mit 4.8, Währung ebenfalls erledigt |
| **C** | Übrige Zusammenlegungen aus Abschnitt 4 mit Migration | **erledigt** |
| **D** | Magische Handlungen | **erledigt** |

**Bestandscharaktere:** Beim Laden werden alte Namen auf neue umgeschrieben. Fallen zwei bezahlte Talente zusammen, kommt der Aufstieg zurück.
Automatisch erhaltene wie Schule verschwinden ersatzlos. Strengere Voraussetzungen gelten nur für neue Käufe.
In den vorhandenen Exporten und Archetypen betrifft das wenig: sechsmal Schule, einmal Bevorzugte Macht, einmal
Kampfsegen, niemals Zauberspeicher. Auf dem Pi hat eine Figur Kampfsegen und bekommt den Aufstieg zurück.

## 8. Entscheidungen

Entschieden:

1. **Bevorzugte Mächte:** drei Mächte ohne Merkmal. Der Magier bekommt das Talent **nicht** kostenlos, Schule
   entfällt ersatzlos. *Umgesetzt.*
2. **Zauberspeicher:** Vorrat von 5 MP, verbessert 10 MP. Zauber werden vorher mit Modifikatoren gewirkt und gespeichert.
   Rang Fortgeschritten, verbessert Veteran. *Umgesetzt.*
3. **Ringzauber:** keine Talente mehr, sondern Ausprägungen; der Lebensring ist ein Traditionsartefakt. *Umgesetzt.*
4. **Aura verbergen:** Ausprägung, kein Talent. *Umgesetzt.*
5. **Paladin-Talente:** nur für Praios, Rondra, Boron, Kor und Swafnir; „Trotzdem auswählen“ bleibt möglich. *Umgesetzt.*
6. **Leitprinzip:** bestehende Lösungen zuerst (Abschnitt 1).
7. **Traditionsartefakt:** kein eigenes Talent, kein Dauerbonus; Arkane Verbindung entfällt. *Umgesetzt.*
8. **Flugsalbe, Exorzist und Predigt** als eigene Talente. *Umgesetzt.*
9. **Startwerte:** alle Arkanen Hintergründe mit 15 MP, die Hexe mit kostenlosem Vertrauten. *Umgesetzt.*
10. **Magische Handlung:** zwei Handlungen je Wahl, die erste kostenlos für Schelm, Goblinzauberin und Runenschöpfer. *Umgesetzt.*
11. **Zusammenlegungen** 4.2, 4.8 und 4.9. *Umgesetzt.*
12. **Mystische Kräfte, Entdeckung, Klasse Alchemist und Meisteralchemist** passen nicht zu Aventurien und entfallen. *Umgesetzt.*
13. **Traditionsartefakte:** Kräfte sind Ausprägungen, sechs Talente entfallen (4.10). *Umgesetzt.*
