# Systementwurf — BZ + Axialflussmaschine für Flugzeug

Stand: 08.10.2026 (Skelett; Sizing erst nach Auslegepunkt, s. ERINNERUNGEN.md)

## 1. Architektur (Blockdiagramm)

```
   H2-Tank (350/700 bar)
        |
        v
   +----+----+     +---------------------------+     +------------------------+
   | BZ  |     |  LE   (DC/DC + DC/AC         |     | Axialflussmaschine    |
   | PEFC| ----> |   Inverter, Regeler)       | ---->| (AFM, permanent-      |
   +--+-----+     +---------------------------+     |  magnet, axial)       |
      |                                              +-------+--------------+
      v                                                      |
  Abwärme (Wasser,      |                          Drehmoment/Takt
  Kühlmittel)          |                                                      v
                       v                                              Propeller/Getriebe
                 Rückführungs-Rest-H2 (Bypass/Recirculation)
```

Energiefluss: H2 → elektrischer Strom (BZ) → DC-Linke → AC (Inverter) → AFM → mechanische Drehmoment → Propeller.

## 2. Sizing-Gleichungen (Kern)

**Brennstoffzelle (PEM):**
```
P_elec = U_stack · I
η_bz ≈ 0,45–0,55  (Lastpunkt-abhängig)
H2-Verbrauch ≈ 1,4–2,0 kg / kWh  (elektrochemisch + Stöchiometrie)
```

**Axialflussmaschine (Momentgesetz aus cae_orchestrator):**
```
radial:  T = 2π σ R² L
axial:   T = 2π σ (Ro³ − Ri³)/3   je Luftspalt
```
→ axial gewinnt am **flachen** Bauraum und verliert am langen;
Kreuzung radial/axial ≈ axialLen ≈ 1,33 · (Ro³−Ri³)‑Skalierung.

**System (Flugzeug):**
```
Reichweite/Endurance = f( H2-Masse, P_durchschnitt, η_kette, M_Fuel-Spezifischer-Vorlauf )
```

## 3. Rahmenannahmen (zu bestätigen)

> **Systemanalyse zum BZ-Betrieb im Flug:** `forschung/ANALYSE-BZ-FLUG.md`
> (Lastprofil Cruise-vs.-Spitze, Höhe/Druck/Trockenluft, Degradation, BOP, Sicherheit,
> Automotive-Synergien, verifizierte Literatur). Diese Analyse ersetzt keine Sizing-Zahlen —
> sie grenzt die Annahmen ab, die hier bestätigt werden müssen.

| Parameter | Annahme | Status |
|---|---|---|
| BZ-Typ | PEM (PEFC) | zu bestätigen (Alternativen: PEM, SOFC, PEM-H2) |
| BZ-Wirkungsgrad | 45–55 % | grob, Lastpunkt-Abhängig |
| H2-Verbrauch | 1,4–2,0 kg/kWh | zu recherchieren |
| AFM-Bauform | axial, 2 Spalte | aus cae_orchestrator-Option |
| AFM-Drehzahl | 3000–10000 rpm (Propeller-getrieben) | zu wählen |
| Wasserstoff-Speicher | Druckgas (350/700 bar) | zu wählen (je nach Klasse) |
| Kühlung | luftgebläseitig | zu bestätigen |
| Flugzeugklasse | **offen** | BLOCKER |

## 4. Offene Sizing-Fragen

1. **Auslegepunkt Leistung** (kW) — bestimmt BZ-Größe und AFM-Moment.
2. **Endurance-Ziel** — bestimmt H2-Masse und Tankvolumen.
3. **Getriebe** — Drehmoment-Drehzahl-Punkt AFM vs. Propeller-Optimalpunkt.
4. **Massen-/Volumen-Budget** — Flugzeugklasse-abhängig.
5. **Thermisch** — BZ-Abwärmemanagement (Wasser) + AFM-Kühlung unter Flugzeugbedingung.
