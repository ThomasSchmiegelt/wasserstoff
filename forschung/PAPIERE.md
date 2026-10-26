# Kuratierte Literatur

Zielgerichtete Liste: Wasserstoff-Brennstoffzellen + Axialfluss-Antriebsmaschine für
den Flugzeug-Einsatz. Neuesteeinschlag oben. Nach jedem Abfrage-Lauf: relevante
Treffer hier eintragen (Titel · Jahr · ID · warum relevant · Status).

**Status:** ☐ gelesen · ◐ abgearbeitet (Zahlen entnommen) · ⬅ in ENTWURF übernommen

**Abfrage-Historie:**

| Datum | Quelle | Query | Treffer | Hierher übernommen |
|---|---|---|---|---|
| 2026-10-08 | arXiv (5 Queries) | BZ-Flug / H2-Feasibility / Hybrid / UAV / Drag | 6 (Relevanz-Top) | 6 (s. u., 2606.14478 … 2310.01265) |
| 2026-10-08 | arXiv | `"hydrogen fuel cell" AND (aircraft OR aviation OR propulsion) OR (...)` | 2 (Relevanz-Top) | +1 (2509.23682) |
| 2026-10-08 | PubMed (ESummary) | `"hydrogen fuel cell" AND (aircraft OR aviation OR ...)` | 4 | 1 (PMID 38155173) |
| 2026-10-08 | S2 | – | **429 (Key nötig)** | – |
| 2026-10-08 | GP | – | **503/400 (bot-blockiert)** | – |

**Einschlag:**

### 2026 — Optimization Models and Steady-State Minimum-Fuel Operating Strategies for Hydrogen-based Hybrid Electric Aerospace Propulsion Systems
- **Quelle:** arXiv — http://arxiv.org/abs/2606.14478v1 (verifiziert 2026-10-08)
- **Warum:** H2-Hybrid-Kettengrenzwert + minimaler Verbrauch — Vergleichsmaßstab für unsere Systembilanz (ENTWURF.md §2).
- **In:** ANALYSE-BZ-FLUG.md §10.1 (Kern)
- **Status:** ☐

### 2025 — Hybrid Powertrain Optimization for Regional Aircraft Integrating Hydrogen Fuel Cells and Aluminum Air Batteries
- **Quelle:** arXiv — http://arxiv.org/abs/2509.23682v1 (verifiziert 2026-10-08, publiziert 2025-09-28)
- **Warum:** direkter Bezug: regionale Klasse, BZ + Batterie-Hybrid; erste Systembilanz-Vergleichsbasis.
- **In:** ANALYSE-BZ-FLUG.md §7.2, §10.1 (Kern)
- **Status:** ☐

### 2025 — FAST: A Future Aircraft Sizing Tool for Advanced Aircraft and Propulsion Systems
- **Quelle:** arXiv — http://arxiv.org/abs/2502.08688v1 (verifiziert 2026-10-08, publiziert 2025-02-12)
- **Warum:** Ganzflugzeug-Sizing-Tool für alternative Antriebe — Methode als Vergleichsbasis für unsere Systembilanz.
- **In:** ANALYSE-BZ-FLUG.md Vgl. (Methode)
- **Status:** ☐

### 2024 — Hydrogen in Aviation: Evaluating the Feasibility and Benefits of a Green Fuel Alternative
- **Quelle:** arXiv — http://arxiv.org/abs/2412.15137v1 (verifiziert 2026-10-08, publiziert 2024-12-19)
- **Warum:** Machbarkeits-/Nutzenrahmen H2 in der Luftfahrt — Argumentationsbasis für BZ-vs-Alternativen.
- **In:** ANALYSE-BZ-FLUG.md §10.1 (Kern)
- **Status:** ☐

### 2025 — Assessing the drag implications of hydrogen fuel utilization in small aircraft
- **Quelle:** arXiv — http://arxiv.org/abs/2310.01265v1 (verifiziert 2026-10-08)
- **Warum:** aerodynamische Konsequenzen H2-Betrieb in Kleinflugzeugen — beeinflusst P_durchschnitt in der Endurance-Bilanz.
- **In:** ANALYSE-BZ-FLUG.md §10.1
- **Status:** ☐

### 2024 — Decarbonization of Aviation via Hydrogen Propulsion: Technology Performance Targets and Energy System Impacts
- **Quelle:** arXiv — http://arxiv.org/abs/2309.14629v1 (verifiziert 2026-10-08)
- **Warum:** Leistungstechnische Ziele (W/kg, L/kg) für H2-Antriebe — Referenzkorridor für BZ-Auslegung.
- **In:** ANALYSE-BZ-FLUG.md §10.1 (Kern)
- **Status:** ☐

### 2023 — Experimental study and simulations of hydrogen cooling effectiveness for aviation PEM fuel cells
- **Quelle:** PubMed — PMID 38155173, doi:10.1038/s41598-023-49309-5 (verifiziert 2026-10-08)
- **Warum:** H2-Kühlung im Flugzeug-BZ-Stack — direkt für thermisches Management (ENTWURF.md §4.5).
- **In:** ANALYSE-BZ-FLUG.md §5, §10.2 (Kern)
- **Status:** ☐

### 2022 — The NederDrone: A hybrid lift, hybrid energy hydrogen UAV
- **Quelle:** arXiv — http://arxiv.org/abs/2011.03991v1 (verifiziert 2026-10-08)
- **Warum:** H2-UAV mit hybridem Lift — Vergleichsfall für Lastprofil und Puffer-Integration.
- **In:** ANALYSE-BZ-FLUG.md §10.1
- **Status:** ☐

### 2021 — Predictive energy management for hybrid electric aircraft propulsion systems
- **Quelle:** arXiv — http://arxiv.org/abs/2103.07909v3 (verifiziert 2026-10-08)
- **Warum:** Energiefluss-Management BZ + Puffer; für Leistungsbilanz und Degradation.
- **Status:** ☐

### 2019 — Hydrogen as a Renewable Energy Carrier for Commercial Aircraft
- **Quelle:** arXiv — http://arxiv.org/abs/1910.05632v1 (verifiziert 2026-10-08)
- **Warum:** H2-Bilanz, Endurance-Framework, Tank-Volumen — Kernbezug.
- **Status:** ◐ (Voraussetzungen in ENTWURF.md notiert, Zahlen noch zu entziehen)

**Noch zu suchen (Schnittstellen zu BZ + AFM):**
- PEM-BZ für Luftfahrt: Degradationsraten, Abwärmemanagement, Masse-/Volumen-Dichten
- Axialfluss-PM-Antriebsmaschinen: Polanzahl, Magnetisierung, Kühlkreislauf (einschl. Wasserstoff-Kühlung)
- H2-Brennstoffzelle + Propeller-Abgasvermischung unter 8 °C (Eisbildung)
- Normen: SAE/ICAO H2-aircraft, EASA-Positionen
