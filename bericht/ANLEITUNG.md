# LaTeX-Bericht — kapitelweise

**Dies ist die Hauptfassung des Forschungsberichts** (seit 21.10.2026,
übernommen aus `entwurf/paper_bz_flugbetrieb.tex` V0.4, das jetzt nur noch
Archiv ist und nicht mehr bearbeitet wird).

Jedes Kapitel ist eine **eigene kleine Datei** in `kapitel/`. Es wird einzeln
gebaut und am Ende zu `bericht.pdf` gemergt. So passt immer nur **ein**
Kapitel ins Kontextfenster, nie das ganze Dokument.

## Regeln für Hermes

1. **Nur die Kapiteldatei öffnen, an der gearbeitet wird.** `main.tex`,
   `praeambel.tex` und andere Kapitel nicht lesen. Überblick: `./build.sh liste`.
2. **Keine Logs per `cat` lesen.** `./build.sh NN` gibt nur Fehler mit
   Zeilennummer aus (`l.42 ...` = Zeile 42 in der Kapiteldatei).
3. Kapiteldateien enthalten **nur Inhalt**: kein `\documentclass`, kein
   `\begin{document}`, kein `\usepackage`. Pro Kapitel genau ein `\section{...}`.
4. Kapitel bleiben **unter ~40 KB**. Wird eins größer, Abschnitte in den
   Unterordner `kapitel/teile/` auslagern und im Kapitel einbinden:
   `kapitel/teile/03_tankmasse.tex` → `\input{kapitel/teile/03_tankmasse}`.
   (Dateien direkt in `kapitel/` mit `NN_` vorne gelten als eigenes Kapitel.)
5. Labels müssen im ganzen Bericht eindeutig sein: `sec:`, `tab:`, `fig:`, `eq:`
   plus Kapitelstichwort, z.B. `tab:speicher_masse`.
6. Quellen kommen nach `quellen.bib` und werden mit `\cite{schluessel}` zitiert.
   Titel/Autor/Version stehen nur in `meta.tex`.

## Befehle (im Ordner `bericht/`)

| Befehl | Wirkung |
|---|---|
| `./build.sh liste` | Kapitel mit Größe (KB) und Seitenzahl |
| `./build.sh neu 03 speicher "H2-Speicher: Kugel vs. Zylinder"` | neues Kapitel `kapitel/03_speicher.tex` aus der Vorlage |
| `./build.sh 03` | nur Kapitel 03 bauen → `pdfs/03_speicher.pdf` |
| `./build.sh log 03` | Fehler/Warnungen von Kapitel 03 nochmal zeigen |
| `./build.sh alle` | alle Kapitel einzeln bauen (2 Durchläufe) + mergen → `bericht.pdf` |
| `./build.sh merge` | nur mergen |
| `./build.sh gesamt` | ein Lauf über alles → `bericht_gesamt.pdf` (klickbare Links, für die Abgabe) |
| `./build.sh clean` | `build/` und `pdfs/` leeren |

**Typischer Ablauf:** Kapitel bearbeiten → `./build.sh NN` → Fehler beheben →
am Ende `./build.sh alle`. Meldet der Einzelbau „Seitenzahl geändert“, ebenfalls
`./build.sh alle` ausführen, damit Seitenzahlen und Inhaltsverzeichnis stimmen.

## Große Kapitel: Teil-Dateien

Kapitel 2 (BZ im Flugbetrieb) besteht nur aus `\section` + `\input`-Zeilen.
Der Text steht je Unterabschnitt in `kapitel/teile/02_NN_*.tex`.
Zum Bearbeiten von z.B. „Kaltstart“ nur `kapitel/teile/02_03_kaltstart.tex`
öffnen, gebaut wird trotzdem mit `./build.sh 02`. Neuer Unterabschnitt: Datei in
`kapitel/teile/` anlegen und eine `\input`-Zeile in `kapitel/02_bz_im_flugbetrieb.tex` ergänzen.

## Reihenfolge und Nummern

- Dateiname `NN_name.tex` legt die Reihenfolge fest. `00_titel` (Titel,
  Zusammenfassung, Inhaltsverzeichnis) steht immer vorne, `99_quellen` immer hinten.
- Einschieben ohne Umnummerieren: `03a_name.tex` steht zwischen `03_` und `04_`.
- Die Kapitelnummer im PDF (1, 2, 3 …) ergibt sich aus der Reihenfolge,
  nicht aus dem Dateinamen.
- Kapitel löschen = Datei löschen. Das alte PDF räumt `merge` selbst weg.

## Bausteine (Beispiele in `kapitel/_beispiel.tex`, wird nicht mitgebaut)

- Einheiten: `\SI{700}{bar}`, `\SIrange{45}{55}{\percent}`; Chemie: `\ce{2 H2 + O2 -> 2 H2O}`, `\Hh`, `\Oo`
- Befund-Box: `\befund{B-XX-001}{Beobachtung}{Messung}{Fundstelle}{Status}`
- Offener Punkt (rot im PDF): `\offen{Flugzeugklasse festlegen}`
- Tabellen mit `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), Platzierung `[H]`
- Bilder nach `abbildungen/`, Einbindung ohne Endung: `\includegraphics[width=0.8\linewidth]{blockdiagramm}`
- Neue eigene Befehle nur in `makros.tex`.

## Technik (nur bei Problemen lesen)

`main.tex` bindet die Kapitel per `\include` ein. Die Liste schreibt `build.sh`
automatisch nach `build/kapitelliste.tex`. Ein Einzelbau läuft mit
`\includeonly{kapitel/NN_...}`. Kapitelnummer, Startseite, Inhaltsverzeichnis und
Querverweise kommen aus den `.aux`-Dateien der übrigen Kapitel
(`build/kapitel/*.aux`). Deshalb einmal `./build.sh alle` ausführen, bevor
Einzelbauten die richtigen Nummern zeigen. Hilfsdateien liegen alle in `build/`.
