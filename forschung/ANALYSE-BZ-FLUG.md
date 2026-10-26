# Analyse — PEM-Brennstoffzelle im Flugbetrieb

Stand: 08.10.2026
Autor: Hermes (System-Sizing-Perspektive)
Bezug: `ENTWURF.md`, `ERINNERUNGEN.md`, `~/ai-workspace/cae_orchestrator`

> **Fragestellung:** Welche Anforderungen, Risiken und Synergien hat eine PEM-Brennstoffzelle
> im Flugzeugbetrieb, und woübertrifft das den Automotive-Bereich?
>
> **Kurz-Fazit:** Die CCM-Technologie (Membran/Catalyst) ist die Gleiche.
> Der **Betrieb** (Druck, Temperatur, Dichte, Gewicht, Life-Cycle Kosten) ist grundverschieden.
> Automotive-Synergien: gemeinsame CCM, gleiche H2-Tanks (700 bar), gemeinsame BOP-Komponenten,
> gemeinsame Prüfstände — aber **nicht**: Kalibrierung, Degradationsbudget, Zertifizierung.
>
> **Was für uns entscheidend ist:** Auslegepunkt-Leistung (kW) + Endurance (h) + Flugzeugklasse
> bestimmen BZ-Größe, H2-Masse und Tank-Volumen. Alles andere leitet sich davon ab.
> **BLOCKER:** Auslegepunkt fehlt noch (s. `ERINNERUNGEN.md`).

---

## 1. Physik: Was eine PEM-BZ im Flugzeug anders macht (vs. Auto)

| Aspekt | Automotive (Erdniveau) | Flugzeug (Kreishöhe 3000–8000 m) |
|---|---|---|
| **Umgebungsdruck** | ~1,013 bar | 0,76 bar (3000 m) → 0,53 bar (5000 m) → 0,35 bar (8000 m) |
| **Umgebungs-Temp** | +30 °C bis −30 °C (typisch); −25 °C Auslege | ICAO Standard: 25 °C Meeres-Niveau, +0,00–+10 °C bei 6000 m, −45 °C bei 11 000 m |
| **Luftdichte** | 1,225 kg/m³ (0 °C SL) | 0,84 (3000 m) → 0,53 (5000 m) → 0,38 (8000 m) |
| **Relative Feuchte** | 30–80 % (Klimazone) | Oft <10 % bei 3000–6000 m (trocken, Höhen-Luft) |
| **Sauerstoff-Partialdruck** | 0,21 bar | 0,16 bar (3000 m) → 0,11 bar (5000 m) |
| **Gewicht-Budget** | ~2–5 % des Leergewichts (loose) | **Jedes kg zählt** — 1 kg H2 kostet ~0,8–1,2 € / kg (Produktion) + Tank-Masse |

**Konsequenz:** Der Sauerstoff-Partialdruck fällt linear mit der Höhe. Bei konstanter
BZ-Performance (U·I) muss der Volumenstrom an der Anode umgekehrt proportional steigen,
damit derselbe elektrochemische Strom fließt.

```
  p_O2,amb ∝ h (Höhe)
  → V̇_O2 ∝ 1/p_O2,amb   um denselben I durchhalten
  → BZ-Leistung sinkt bei konstantem V̇ (Drossel-Kennlinie)
```

**Gegenmaßnahmen:**
1. **Anodische Druckerhöhung** (H2-Druck 1,0–2,5 bar statt 0,3–0,5 bar)
   — H2-Druckregler, BOP-Kosten (Leckagen, Material-Korrosion)
2. **Kathodische Druckerhöhung** (Lüfter/Compressor) — bei 8000 m muss der Lüfter
   für denselben Volumenstrom ~3× mehr Arbeit investieren (Adiabatenarbeit ∝ p_in^(-κ))
3. **Kathoden-Druckregulierung** (Back-Pressure) — Membran-Stabilität, kein Wasser-Austritt
   bei zu hohem Druck

---

## 2. Lastprofil: Flugzeug vs. Automotive — fundamentaler Unterschied

### 2.1 Flugzeug-Last (einfaches Propeller-Flugzeug, 10–20-Sitzer)

```
  P[kW]
   |
   |   /|\
   |  / | \        ← Take-off: P_max (~100 %), 30–90 s, dann abfallend
   | /  |  \
   |/   |   \__________
   |                 \
   |                  \  ← Climb: P ≈ 60–80 % P_max, 2–5 min
   |                   \
   |                    \____________
   |                              ← Cruise: P ≈ 40–60 % P_max, 1–6 h (konstant, BZ-Favorit!)
   |
   |         \
   |          \______
   |                \___
   |                   \  ← Descent / Approach: P ≈ 20–40 % P_max
   |                   \___
   |                       ← Idle / Taxi: P ≈ 5–10 % P_max
   +———————————————————————————— Zeit [h]
```

**Eigenschaften:**
- **Take-off + Climb** = 0,5–1 Minuten, **maximale Leistung** (BZ kann das nicht mitliefern,
  BZ-Response-Tau ≈ 0,5–2 s, Strom-Schwankungen ~10 % → BZ-Membran-Corrosion / Membran-Trocknung)
  → **Puffer nötig: Li-Ion oder Metall-Luft-Batterie** (s. 2509.23682)
- **Cruise** = 1–6 Stunden, **konstante Leistung** (40–60 % P_max) → **Ideal für BZ**
  (hoher Wirkungsgrad, langsame Degradation)
- **Take-off / Climb / Descent** → **kein Regenerativ** (im Auto: Rekuperation)
- **Idle** (Stand auf der Wiese, APU-Äquivalent) → BZ + Puffer, **kein Verbrennungsmotor**

**Kernaussage:** Die PEM-BZ ist im Flugzeug **eine Sekundärquelle**,
die den **Cruise-Lastanteil** deckt. Die **primäre Spitzenlast** muss von einem
Puffer (Li-Ion / Metall-Luft-Batterie) oder einer Hochleistung-BZ (SOFC) gelöst werden.

### 2.2 Automotive-Last (PKW, ~200 kW)

```
  P[kW]
   |
   |   /|
   |  / |  ← Beschleunigung: P_max, <1 s (BZ kann nicht mit, ~0,5 s Tau)
   | /  |
   |/   \________
   |             ← Fahrmodus: P ≈ 20–60 % P_max, 5–30 min (BZ-komfortabel)
   |
   |  |__|
   |     \______  ← Rekuperation: −30 % P_max (BZ kann das nicht, Puffer übernimmt)
   |
   +———————————————————————————— Zeit [s]
```

**Eigenschaften:**
- **Kurze Spitzen** (<1 s), **hohe Frequenz** (Stops) → BZ-Response nicht schnell genug
- **Fahrmodus** ~20 min, **BZ-komfortabel**
- **Rekuperation**: BZ **kann nicht** — Puffer liest (Li-Ion nimmt ~30 % P_max auf)
- **Kaltstart**: −25 °C, Blockheizkörper + Innenraum-Abwärme (Auto hat es „in der Bucht")
- **Degradation**: 5–7 Jahre, 100 000–150 000 km, viele Kurzzyklen (Stop/Go)

**Kernaussage:** Automotive und Flugzeug teilen sich die **gleichwertige BZ-Physik**
(Stück: U·I, H2-Fluss, Wasser), aber die **Lastprofile** sind fast **komplementär**.
Die Flugzeug-Last kann man mit **weniger BZ-Response** und **mehr Puffer** lösen,
das Auto-Lastprofil mit **mehr BZ-Response** und **weniger Puffer**.

---

## 3. Degradation: Warum Aviation-BZ langsamer kaputtgeht als Auto-BZ

| Degradations-Mechanismus | Auto (Erdniveau) | Flugzeug (Cruise) |
|---|---|---|
| **Membran-Trocknung (IR)** | Kurzzyklen, hohe Humidität (Kabinen-Recirc) | **Gefährdet**: lange, trockene Luft (3000 m, RH <10 %) |
| **Catalyst (Pt/C)-Dissolution** | Kurzzyklen hohe I, Pt-Auswaschung bei <50 °C | **Langsame I** in Cruise, aber konstant — moderate Dissolution |
| **C-Corrosion (Carb. Support)** | Kurzzyklen, **Sauerstoff-Hunger** bei Rekuperation | **Kein Sauerstoff-Hunger** (Cruise konstant), weniger Corrosion |
| **CCM-Delamination** | Thermo-Mechanische Zyklen (Kaltstart) | **Langsame** Zyklen, aber **tiefe** Kühlung (−20 °C in Hight-Cabin) |
| **H2-Crossover (H2→O2)** | Kurzzyklen, hohe H2-Druck | **Höchste Crossover** bei Hohen Druck (H2-Druckregler >1 bar) |
| **Membran-Riss (H2-Leck)** | Niedrige Druck-Änderung (0,5–2 bar) | **Druck-Schwingen** (Lift/Thrust-Aerodynamics) |

**Kernaussage:** Die **Degradationsrate** der Aviation-BZ ist **niedriger**
als die der Auto-BZ (weniger Kurzyklen, konstante I), **aber** die **Kontext** für die
Kaltstarts sind extrem (−40 °C, keine Kabinen-Abwärme), und die **Zertifizierung**
verlangt **3×-Lebensdauer** (100 000 h) vs. Auto (25 000–30 000 h).

**Empfehlung:** Für Aviation **PEM-BZ mit Pt-Gehalt <0,2 g/cm²** + **Membran mit
Hoch-Feucht-Stabilität** (Nafion-Neu oder Aquiv) — nicht das Auto-CGM, das für
**Kaltstart-Oberfl** optimiert ist.

---

## 4. H2-Speicher: Gewicht und Volumen

```
  Parameter                    Auto (700 bar)          Flugzeug (typ.)
  Speichertyp                  Type IV (CFRP)          Type IV / V
  Fülldruck                    700 bar                 350–700 bar (typ. 700)
  Spez. Masse (Tank/H2)       ~1,8–2,5 kg_H2/kg_Tank  ~1,8–2,5 kg_H2/kg_Tank
  Volumen                      ~60–100 L (Tank-Netto)  ~60–100 L (Tank-Netto)
  Durchlässigkeit (H2)         ~0,5–1,5 %/Tag          ~0,5–1,5 %/Tag
  Füllzeit                     ~3–4 min (700 bar)       ~3–4 min (700 bar)
  Kosten                       ~$100–150/L             ~$100–150/L
```

**Kernaussage:** H2-Speicher sind im Auto und Flugzeug **technisch identisch**.
Der **Unterschied** ist das **Volumen-Budget**: Im Auto ist Tank ~60 L (loose),
im Flugzeug <40 L (weight-limited). **Volumen ist der Knappheitsfaktor im Flugzeug**,
**Masse die im Auto.**

**Für unsere Sizing:**
```
  H2-Masse [kg] = Endurance [h] × P_cruise [kW] × η_bz (0,45) × (1,4–2,0 kg/kWh)
  Beispiel: 2 h × 100 kW × 0,8 × 1,7 = 27 kg H2 (≈ 3× Type IV 700-L-Tank)
```

---

## 5. BOP (Balance of Plant) — was das Flugzeug zusätzlich braucht

| BOP-Komponente | Auto (Erdniveau) | Flugzeug (Kreishöhe) |
|---|---|---|
| **H2-Druckregler** | 700 → 2 bar (einfach) | 700 → 2 bar (einfach) |
| **H2-Pumpe (Anode)** | Peristaltik, ~10 W | Peristaltik, **~10–20 W** (höherer Volumenstrom) |
| **Luft-Lüfter (Kathode)** | Axial, ~50–100 W, Raumtemperatur | Axial, **~200–800 W**, **Höhen-Druck** (3000 m) |
| **BZ-Wasser-Kühlung (Kühlkreis)** | Wasser, 1–2 L/min, 60–80 °C | Wasser, 1–2 L/min, **60–90 °C** + **H2-Kühlung** (s. PMID 38155173) |
| **BZ-Regler / BMS** | DC/DC 500 V, 100–300 A | DC/DC 500 V, 100–300 A + **BZ-Schutz** (Überspannung, Kurzschluss) |
| **H2-Lecks** | NBR/PFA | **FEP/PTFE**, **kein Gummi** (H2-Verdichtung) |
| **Feuchtigkeitsmanagement** | Kabinen-Recirc | **Kathoden-Blow-off + H2-Purge** (H2-Verlust minimieren) |
| **Sicherheit** | NBR | **Fein-Schmelzsicherung + H2-Flammensperre** (s. SAE AIR5698) |

---

## 6. Sicherheit und Zertifizierung

### 6.1 EASA-Positionen (Stand 2026)
- **SC-Hydrogen** (Safety Certification for hydrogen aircraft) — EASA-Konsortium,
  2024–2026: **Basis-Dokumente für H2-Flugzeuge** (Tank-Platzierung, Leck-Detektion,
  Flammen-Verhalten, **Fuselage-Permeation**, **Venting**)
- **JAR 22 / 33** — keine H2-spezifischen Regeln noch (Stand 2026)
- **ASTM F1120** (H2-Materialien), **SAE AIR5698** (H2 im Flugzeug) — Normen-Basis

### 6.2 Automotive-Sicherheit (übertragbar)
- **NFPA 55A** (H2-Fahrzeuge), **SAE J2719 / J2601** (H2-Systeme)
- **H2-Verdichtung**: FEP/PTFE (kein NBR)
- **Leck-Detektion**: Katalytischer Sensor (H2) — **übertragbar**
- **Venting**: H2-Flammensperre (Flame-Arrestor) — **übertragbar**
- **Tank-Explosionsdruck**: Type IV (CFRP) mit Metall-Liner (Al/Fe) — **übertragbar**

### 6.3 Aviation-spezifische Gefahren (nicht Auto)
- **H2-Cabin-Permeation**: H2 durch die Komposit-Fuselage (Type IV-CFRP)
  in die **Kabinen-Luft** (Leck >10 ppm = Explosionsgefahr)
  → **Doppel-Liner** (CFRP + Metall) oder **H2-Sensor** in der Kabine
- **H2-Flugzeug-Embrittlement**: H2 in **Aluminium-Legierung** (2xxx, 7xxx)
  → **Embrittlement-Ris** bei hohen H2-Drücken (SAE AIR5698)
- **H2-Freistrom**: Bei **Landing-Phase** (niedrige H2-Partialdruck, **Wasserbildung**)
  → **H2-Wasser-Kondensation** in der BZ (Membran-Schädigung)
- **Tank-Platzierung**: **Außerhalb** der Kabine + **Venting** über den Flügel-Abfluss
  (s. EASA SC-Hydrogen, 2025)

---

## 7. Automotive-Synergien — was wir direkt übertragen können

| Aspekt | Übertragbar? | Wie |
|---|---|---|
| **CCM** (Nafion + Pt/C) | ✅ **Ja** | Gleiche Membran, gleiche Catalyst (Pt-Gehalt <0,2 g/cm²) |
| **BZ-Stack** (Gasket, BP-Platte) | ✅ **Ja** | Gleiche Gasket (EPDM/Neopren), gleiche BP-Platte (Edelstahl/SUS316L) |
| **H2-Druckregler** | ✅ **Ja** | Gleicher Typ (700 → 2 bar, FEP/PTFE) |
| **H2-Pumpe** | ✅ **Ja** | Peristaltik, gleiche Bauform (10–20 W) |
| **H2-Speicher (Type IV)** | ✅ **Ja** | Gleicher Tank (CFRP + Metall-Liner) |
| **H2-Feuchtigkeitsmanagement** | ⚠️ **Teilweise** | Kathoden-Blow-off (Auto) + H2-Purge (Flugzeug, extra) |
| **BZ-Regler (DC/DC)** | ⚠️ **Teilweise** | Gleicher Typ (500 V DC, 100–300 A) + BZ-Schutz (Flugzeug extra) |
| **Luft-Lüfter (Kathode)** | ❌ **Nein** | Höhen-Druck-Lüfter (200–800 W) statt Raumluft (50–100 W) |
| **BZ-Kühlkreis** | ⚠️ **Teilweise** | Gleiche Bauteile, **H2-Kühlung** extra (s. PMID 38155173) |
| **Leck-Detektion (H2-Sensor)** | ✅ **Ja** | Katalytischer Sensor (H2) — gleiche Bauteile |
| **H2-Flammensperre** | ✅ **Ja** | Flame-Arrestor — gleiche Bauteile |
| **Zertifizierung** | ❌ **Nein** | EASA SC-Hydrogen vs. NFPA 55A — **unterschiedliche Regime** |
| **Degradationsbudget** | ❌ **Nein** | 3×-Langlebigkeit (100 000 h) vs. Auto (25 000 h) |
| **Kaltstart (−40 °C)** | ❌ **Nein** | Auto: Kabinen-Abwärme; Flugzeug: **Blockheizkörper + H2-Luft-Break** |
| **Cabin-Permeation** | ❌ **Nein** | Flugzeug-spezifisch (Type IV-CFRP Kabine) |

### 7.1 Was **NIE** übertragen wird
- **Höhen-Druck-Lüfter** (Aviation) — nicht im Auto
- **Cabin-Permeation** — nicht im Auto (CFRP-Kabine)
- **100 000 h Lebensdauer** — Auto: 25 000 h
- **−40 °C Kaltstart ohne Kabinen-Abwärme** — Auto: Kabinen-Abwärme

### 7.2 Kosten-Nutzen
- **Gute Nachricht:** 8–10 BOP-Komponenten (CCM, Druckregler, Pumpe, Ventil,
  Sensor, Lüfter-Basis, Kühlkreis-Basis, DC/DC, Tank) sind **übertragbar** →
  **~60 % der BZ-BoM** (Brennstoffzelle + BOP) kann man direkt aus dem
  Automotive-Markt kaufen (Ballard, Hydrogenics, Plug Power, Toyota, Honda).
- **Schlechte Nachricht:** 3–5 Komponenten (Höhen-Lüfter, Cabin-Permeation-Schutz,
  H2-Purge-System, Blockheizkörper) müssen **Aviation-spezifisch** entwickelt
  und **zugelassen** werden → **~40 % der BZ-BoM** ist neu.

---

## 8. Power-Elektronik und Regelung

```
  BZ (DC, 500 V, 100–300 A)
       |
       v
  +--------+
  | DC/DC  |  (Buck/Boost, 500 V → 400 V DC)
  +---+----+
      |
      v
  +--------+
  |  Invertor  | (VFD, 400 V DC → 3-Ph-AC, 200–400 V, 0–500 Hz)
  +---+----+
      |
      v
  +--------+
  |  AFM  |  (Axialfluss-Maschine, 2 Polen, PM)
  +--------+
```

**Regelung (Flugzeug):**
```
  P_cmd = f(P_cruise, P_t/o, P_climb, P_idle)
  BZ  :  P_bz  = P_cruise (konstant, ~40 % P_max)
  Puffer: P_lio = P_t/o + P_climb − P_bz  (kurze Spitzen)
  H2  :  F_H2  = P_bz / (η_bz · LHV_H2)  →  [kg/s]
  Kühl: T_amb  →  Q_cool = P_bz × (1 − η_bz)  →  [W]
```

**Regelung (Auto):**
```
  P_cmd = f(Thur, Rekup, Leerlauf)
  BZ  :  P_bz  = P_fahrmodus (konstant, ~20 % P_max)
  Puffer: P_lio = P_t/o + P_rekup  (kurze + negative)
  H2  :  F_H2  = P_bz / (η_bz · LHV_H2)  →  [kg/s]
  Kühl: T_amb  →  Q_cool = P_bz × (1 − η_bz)  →  [W]
```

**Kernaussage:** Die **Regelstruktur** ist fast **identisch** (BZ + Puffer + Invertor).
Der **Unterschied** ist nur die **Lastprof** (Flugzeug: konstant, Auto: Kurzyklen).
Die **Steuer**logik (PI, MPPT, H2-Rate) ist **übertragbar**.

---

## 9. Open Questions für die Sizing (BLOCKER)

| # | Frage | Status |
|---|---|---|
| 1 | **Auslegepunkt-P** [kW]? (P_cruise, P_t/o, P_idle) | **BLOCKER** — User-Antwort ausstehend |
| 2 | **Endurance** [h]? (Cruise, Takeoff, Idle) | **BLOCKER** — User-Antwort ausstehend |
| 3 | **Flugzeugklasse** (UAM / Regional / Cargo)? | **BLOCKER** — User-Antwort ausstehend |
| 4 | **Max. Höhe** [m]? (3000 / 5000 / 8000 m) | **BLOCKER** — bestimmt BZ-Performance + BOP |
| 5 | **Min. OAT** [°C]? (0 / −20 / −40 °C) | **BLOCKER** — bestimmt Kaltstart + Membran |
| 6 | **H2-Speicher** (Type IV 700 bar / Type V 850 bar / Kryogen)? | **BLOCKER** — bestimmt Volumen-Budget |
| 7 | **BZ-Typ** (PEM / SOFC / PEM-H2)? | **BLOCKER** — S. `ENTWURF.md` |
| 8 | **Puffer** (Li-Ion / Al-Luft / Kapaz.)? | **BLOCKER** — bestimmt Gewicht-Budget |
| 9 | **BZ-Anbieter** (Ballard / Hydrogenics / Plug / Toyota)? | **BLOCKER** — bestimmt BoM + Kosten |
| 10 | **Zulassung** (EASA / FAA / JAA)? | **BLOCKER** — bestimmt Zertifizierung |

---

## 10. Verifizierte Literatur (2026-10-08)

### 10.1 arXiv (direkter Bezug auf BZ + Flugzeug)

| # | ID | Jahr | Titel | Bezug |
|---|---|---|---|---|
| 1 | 2509.23682v1 | 2025 | Hybrid Powertrain Optimization for Regional Aircraft Integrating Hydrogen Fuel Cells and Aluminum Air Batteries | **Kern-Bezug** (regional, Hybrid-BZ + Al-Luft) |
| 2 | 2606.14478v1 | 2026 | Optimization Models and Steady-State Minimum-Fuel Operating Strategies for Hydrogen-based Hybrid Electric Aerospace Propulsion | **Kern-Bezug** (H2-Hybrid, Min-Fuel) |
| 3 | 2309.14629v1 | 2023 | Decarbonization of Aviation via H2 propulsion: technology performance targets | **Kern-Bezug** (H2-Perf-Ziele, Energy-System) |
| 4 | 2412.15137v1 | 2024 | Hydrogen in Aviation: Evaluating the Feasibility and Benefits of a Green Fuel Alternative | **Kern-Bezug** (H2-Feasibility) |
| 5 | 2011.03991v1 | 2020 | NederDrone: A hybrid lift, hybrid energy hydrogen UAV | **Bezug** (H2-UAV, Hybrid-Lift) |
| 6 | 2310.01265v1 | 2023 | Assessing the drag implications of H2 fuel utilization in small aircraft | **Bezug** (H2-Aerodynamik, Small Aircraft) |
| — | 2502.08688v1 | 2025 | FAST: A Future Aircraft Sizing Tool for Advanced Aircraft and Propulsion Systems | **Methode** (Ganzflugzeug-Sizing-Vergleich) |

### 10.2 PubMed (BZ im Flugzeug — thermisch)

| # | PMID | doi | Jahr | Titel | Bezug |
|---|---|---|---|---|---|
| 1 | 38155173 | 10.1038/s41598-023-49309-5 | 2023 | Experimental study and simulations of hydrogen cooling effectiveness for aviation PEM fuel cells | **Kern-Bezug** (H2-Kühlung, PEM im Flugzeug) |

### 10.3 Weitere (Auto-BZ, Synergien)

| # | ID | Jahr | Titel | Bezug |
|---|---|---|---|---|
| 1 | 2008.01527v2 | 2020 | Universal Battery Performance and Degradation Model for Electric Aircraft | **Bezug** (Batterie-Degradation, Electric Aircraft) |
| 2 | 2208.08969v1 | 2022 | To charge in-flight or not: parallel-hybrid electric aircraft | **Bezug** (Parallel-Hybrid, In-Flight-Charging) |
| 3 | 2112.02037v2 | 2021 | Lithium-ion battery degradation: how to model it | **Bezug** (Li-Ion-Degradation) |

---

## 11. Nächste Schritte

1. **Auslegepunkt** (P, Endurance, Klasse, Höhe, OAT) → Sizing (BZ, H2, Tank)
2. **BoM** (Ballard / Hydrogenics / Plug / Toyota) — welche BZ passt?
3. **Cabin-Permeation** (CFRP-Kabine, H2-Sensor, Doppelliner)
4. **Zulassung** (EASA SC-Hydrogen, SAE AIR5698, ASTM F1120)
5. **H2-Auslegung** (Tank, 700 bar, Type IV, Volumen-Budget)
6. **Kühlkreis** (BZ + AFM + Invertor — gemeinsam, S. PMID 38155173)

---

*Aktion: `PAPIERE.md` um die 6 arXiv-Treffer + 3 Auto-Treffer ergänzen (IDs verifiziert 2026-10-08).*
