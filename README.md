# Wasserstoff — Brennstoffzellen + Axialflussmaschine

**Flugzeug-Einsatz.** Elektrifizierter Antrieb: Wasserstoff-Brennstoffzellen
(BZ) als Energiequelle, Axialflussmaschine (AFM) als Antriebsmotor.
Projektordner: `/home/cae/hermes/wasserstoff`

## Zweck

Den Antrieb als Ganzes denken und bemessen: Brennstoffzellen-System +
Leistungselektronik + Axialfluss-Antrieb + Wasserstoffspeicher, auf ein
konkretes Flugzeug abgestimmt. Kernfragen:

1. **Auslegepunkt** — welche Leistung, welches Flugprofil, welche Flugzeugklasse?
2. **Brennstoffzelle** — BZ-Typ (PEM/H2), Stack-Größe, Effizienz, H2-Verbrauch,
   Volumen/Masse, Abwärme, Degradation.
3. **Axialflussmaschine** — Bauenform (Radialfluss vs. Axialfluss), Ø,
   Polzahl, Magnetkonfiguration, Drehzahl, Masse/Dichte, Kühlung.
4. **Systembilanz** — Masse, Volumen, Wirkungsgrad, Reichweite/Endurance,
   H2-Nachschub, thermisches Management.

## Aufbau

| Ordner/Datei | Inhalt |
|---|---|
| `README.md` | diese Datei: Zweck, Scope, Aufbau |
| `ERINNERUNGEN.md` | **meine Projekterinnerungen** — Kontext, offene Parameter, Entscheidungen, nächste Schritte (laufend gepflegt) |
| `ENTWURF.md` | Systemübersicht + Sizing-Rahmen (Blockdiagramm, Leistungsfluss, Rahmenannahmen) |
| `BEFUNDE.md` | Befund-Logik (Beobachtung · Messung · Fundstelle · Status) — was wir über das System/Modell wissen, auch wo es hakt |
| `forschung/`  | **Forschung & Patente**: `research_stack.py` (abfragebares API-Kit), `PAPIERE.md` (Kuratiertes-Reading), `patente/` (Tabelle) |
| `quellen/` | Referenzen: Datasheets, Papers, Normen, Vergleichsbauformen |
| `rechen/` | Bemessungsskripte (Python), Modell, Sensitivitäten |
| `entwurf/` | Geometrie/CAD-Referenzen, Ansichten |
| `bericht/` | **LaTeX-Bericht, kapitelweise** (`kapitel/NN_*.tex`, `build.sh`, Anleitung: `bericht/ANLEITUNG.md`) |
| `cad/` | **3D-Modell BZ-Stack** (Blender, parametrisch: `bz_stack.py` → `.blend`/`.glb`/`.stl` + Renderings), s. `cad/README.md` |

## Research- & Patent-Stack (2026-10-08)

Venv in `.venv/` (Python 3.12, `requests`, `semanticscholar`, `paperscraper`).
Abfrage-Kit: `forschung/research_stack.py` — Quellen & Zustand:

| Quelle | Status | Wie |
|---|---|---|
| **arXiv** | ✅ keyless | `... research_stack.py arxiv` |
| **PubMed** | ✅ keyless | `... research_stack.py pubmed` |
| **Semantic Scholar** | ⚠️ hart 429 ohne Key | `export S2_API_KEY=…` (kostenlos: api-key-form) |
| **Google Patents** | ❌ hier bot-geblockt (503/400) | nur per Browser oder Proxy |
| **EPO-OPS** | ✅ sauberer Pfad, kostenlos, 4M/Mon | `export OPS_TOKEN='<user> <key>'` → `... research_stack.py ops` |
| SerpApi | ⏸ optional | `export SERPAPI_KEY=…` (Freemium-Credits) |
| Crawl4AI/Playwright | ⏸ nicht installiert | nur falls JS-lastige Seiten |

## Konventionen

- **Sprache:** Deutsch (Dokumente & Kommentare), englisch bei Fachbegriffen/Kennwerten.
- **Befund statt Stille:** Mangel/Modellgrenze aufschreiben (in `BEFUNDE.md`) statt
  still um die Ecke rechnen. Format: *Beobachtung · Messung · Fundstelle · Status*.
- **Messung schlägt Schätzung:** Zahlen mit Fundquelle, keine bloßen Annahmen
  ohne Kennzeichnung.
- **Anbindung an `~/ai-workspace/cae_orchestrator`:** dort stehen die
  Axialfluss-Bemessung (`ema_axial.py`), der FDM-Kern, die Welle-Logik und die
  thermische Kette. Dieses Projekt ist die **Systemebene darüber** — Flugzeug +
  BZ + AFM zusammen. Dorthin verweisen, nicht duplizieren.

## Status

- [ ] Projekt aufgesetzt (08.10.2026), Struktur + Notizen initial
- [x] **Offen:** Auslegepunkt (Flugzeug, Leistung, Flugprofil) — s. `ERINNERUNGEN.md`
- [ ] Erste Sizing-Runde (BZ + AFM) nach Auswahl des Auslegepunkts (s. `ERINNERUNGEN.md`)
