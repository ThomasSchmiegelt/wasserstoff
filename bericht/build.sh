#!/usr/bin/env bash
# ============================================================
# build.sh — Kapitelweiser LaTeX-Build mit Merge
#
#   ./build.sh liste              Kapitel-Übersicht (Größe, Seiten, Status)
#   ./build.sh NN                 nur Kapitel NN bauen  -> pdfs/NN_name.pdf
#   ./build.sh alle               alle Kapitel einzeln bauen + mergen -> bericht.pdf
#   ./build.sh merge              vorhandene Kapitel-PDFs mergen     -> bericht.pdf
#   ./build.sh gesamt             ein Durchlauf über alles (klickbare Links) -> bericht_gesamt.pdf
#   ./build.sh neu NN name "Titel"  neues Kapitel aus kapitel/_vorlage.tex
#   ./build.sh log NN             Fehler/Warnungen von Kapitel NN erneut zeigen
#   ./build.sh clean              build/ und pdfs/ leeren
#
# Prinzip: main.tex bindet jedes Kapitel per \include ein. Ein Kapitel-Build
# läuft mit \includeonly{kapitel/NN_...}; Kapitel-Nr., Seitenzahlen und
# Querverweise kommen aus den .aux-Dateien der anderen Kapitel (build/kapitel/).
# Ausgabe bleibt bewusst kurz (kleines Kontextfenster).
# ============================================================
set -u
cd "$(dirname "$(readlink -f "$0")")"

BUILD=build
PDFS=pdfs
OUT=bericht.pdf
MAXKB=40   # Warnschwelle Kapitelgröße

mkdir -p "$BUILD/kapitel" "$PDFS"

# --- Kapitel finden: kapitel/NN_name.tex oder NNx_name.tex, sortiert ---
kapitel_liste() {
  find kapitel -maxdepth 1 -type f -name '*.tex' -printf '%f\n' \
    | grep -E '^[0-9]{2}[a-z]?_[A-Za-z0-9_-]+\.tex$' | LC_ALL=C sort | sed 's/\.tex$//'
}

schreibe_kapitelliste() {
  local tmp="$BUILD/kapitelliste.tex.tmp"
  { echo "% automatisch erzeugt von build.sh — nicht bearbeiten"
    for k in $(kapitel_liste); do echo "\\include{kapitel/$k}"; done
  } > "$tmp"
  cmp -s "$tmp" "$BUILD/kapitelliste.tex" && rm "$tmp" || mv "$tmp" "$BUILD/kapitelliste.tex"
}

finde_kapitel() {  # NN -> NN_name
  local k; k=$(kapitel_liste | grep -E "^$1_" | head -1)
  [ -n "$k" ] || { echo "FEHLER: kein Kapitel mit Nummer '$1' (siehe ./build.sh liste)"; exit 1; }
  echo "$k"
}

seiten() { [ -f "$1" ] && pdfinfo "$1" 2>/dev/null | awk '/^Pages:/{print $2}' || echo 0; }

# --- Kurzbericht aus dem Log: nur Fehler, offene Verweise, Anzahl Overfull ---
log_kurz() {
  local log="$1"
  [ -f "$log" ] || { echo "  (kein Log: $log)"; return; }
  grep -A3 -E '^! ' "$log" | grep -E '^! |^l\.[0-9]+' | head -n 12 | sed 's/^/  /'
  grep -oE "(Reference|Citation) \`[^']+' on page [0-9]+ undefined" "$log" \
    | sort -u | head -n 8 | sed 's/^/  WARNUNG: /'
  grep -qE 'There were undefined references|Please \(re\)run Biber' "$log" \
    && echo "  WARNUNG: offene Verweise — evtl. erst Zielkapitel bauen oder ./build.sh alle"
  local ov; ov=$(grep -c '^Overfull' "$log")
  [ "$ov" -gt 0 ] && echo "  Hinweis: $ov x Overfull hbox (Zeile zu lang, meist harmlos)"
  return 0
}

baue_kapitel() {  # $1 = NN_name ; $2 = leise (optional)
  local k="$1" job="k_$1" pdf="$PDFS/$1.pdf"
  local alt; alt=$(seiten "$pdf")
  latexmk -pdf -silent -outdir="$BUILD" -jobname="$job" \
    -interaction=nonstopmode -halt-on-error \
    -usepretex="\\includeonly{kapitel/$k}" main.tex >"$BUILD/$job.latexmk.txt" 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f "$BUILD/$job.pdf" ]; then
    echo "FEHLER  $k"
    log_kurz "$BUILD/$job.log"
    grep -iE 'biber.*(error|fehler)|^ERROR' "$BUILD/$job.latexmk.txt" "$BUILD/$job.blg" 2>/dev/null | head -5 | sed 's/^/  /'
    return 1
  fi
  cp "$BUILD/$job.pdf" "$pdf"
  local neu; neu=$(seiten "$pdf")
  echo "OK      $k  ($neu S.)"
  [ "${2:-}" = leise ] || log_kurz "$BUILD/$job.log"
  local kb=$(( $(stat -c %s "kapitel/$k.tex") / 1024 ))
  [ "$kb" -gt "$MAXKB" ] && echo "  Hinweis: kapitel/$k.tex hat $kb KB — in Teil-Dateien aufteilen (\\input{kapitel/${k}_teil2})"
  if [ "${2:-}" != leise ] && [ "$alt" != 0 ] && [ "$alt" != "$neu" ]; then
    echo "  Hinweis: Seitenzahl $alt -> $neu geändert. Für korrekte Seitenzahlen/Inhaltsverzeichnis: ./build.sh alle"
  fi
  return 0
}

merge() {
  local files=() k fehlt=0
  for k in $(kapitel_liste); do
    if [ -f "$PDFS/$k.pdf" ]; then files+=("$PDFS/$k.pdf"); else echo "FEHLT   $PDFS/$k.pdf"; fehlt=1; fi
  done
  # verwaiste PDFs (Kapitel gelöscht/umbenannt) entfernen
  for f in "$PDFS"/*.pdf; do
    [ -e "$f" ] || continue
    [ -f "kapitel/$(basename "$f" .pdf).tex" ] || { rm "$f"; echo "entfernt verwaist: $f"; }
  done
  [ $fehlt -eq 0 ] || { echo "Merge abgebrochen — fehlende Kapitel erst bauen."; return 1; }
  pdfunite "${files[@]}" "$OUT" || return 1
  local soll=0; for f in "${files[@]}"; do soll=$((soll + $(seiten "$f"))); done
  local ist; ist=$(seiten "$OUT")
  [ "$ist" = "$soll" ] && echo "MERGE OK: $OUT ($ist S., ${#files[@]} Teile)" \
                       || { echo "MERGE FEHLER: $ist S. statt $soll"; return 1; }
}

cmd="${1:-liste}"
schreibe_kapitelliste

case "$cmd" in
  liste)
    printf '%-40s %6s %6s\n' KAPITEL KB SEITEN
    for k in $(kapitel_liste); do
      printf '%-40s %6s %6s\n' "$k" "$(( $(stat -c %s "kapitel/$k.tex") / 1024 ))" "$(seiten "$PDFS/$k.pdf")"
    done
    [ -f "$OUT" ] && echo "Gesamt: $OUT ($(seiten "$OUT") S.)"; true
    ;;
  alle)
    # Durchläufe wiederholen, bis sich keine Seitenzahl mehr ändert (Inhaltsverzeichnis, Startseiten)
    fehler=0
    seitenbild() { for k in $(kapitel_liste); do printf '%s ' "$(seiten "$PDFS/$k.pdf")"; done; }
    for pass in 1 2 3 4; do
      vorher=$(seitenbild)
      echo "--- Durchlauf $pass ---"
      for k in $(kapitel_liste); do baue_kapitel "$k" leise >/dev/null || { baue_kapitel "$k" leise; fehler=1; break; }; done
      [ $fehler -eq 0 ] || break
      [ $pass -ge 2 ] && [ "$vorher" = "$(seitenbild)" ] && break
    done
    [ $fehler -eq 0 ] || { echo "Abbruch: Fehler oben beheben, dann erneut ./build.sh alle"; exit 1; }
    for k in $(kapitel_liste); do
      echo "OK      $k  ($(seiten "$PDFS/$k.pdf") S.)"; log_kurz "$BUILD/k_$k.log"
    done
    merge
    ;;
  merge)  merge ;;
  gesamt)
    latexmk -pdf -silent -outdir="$BUILD" -jobname=gesamt -interaction=nonstopmode -halt-on-error \
      main.tex >"$BUILD/gesamt.latexmk.txt" 2>&1
    rc=$?
    log_kurz "$BUILD/gesamt.log"
    [ $rc -eq 0 ] && cp "$BUILD/gesamt.pdf" bericht_gesamt.pdf \
      && echo "OK: bericht_gesamt.pdf ($(seiten bericht_gesamt.pdf) S.)" || { echo "FEHLER (Log: $BUILD/gesamt.log)"; exit 1; }
    ;;
  neu)
    nr="${2:-}"; name="${3:-}"; titel="${4:-}"
    [[ "$nr" =~ ^[0-9]{2}[a-z]?$ ]] && [ -n "$name" ] && [ -n "$titel" ] \
      || { echo 'Aufruf: ./build.sh neu NN name "Titel"   (z.B. neu 03 speicher "H2-Speicher")'; exit 1; }
    kapitel_liste | grep -qE "^${nr}_" && { echo "FEHLER: Nummer $nr existiert schon"; exit 1; }
    name=$(echo "$name" | sed 's/ä/ae/g;s/ö/oe/g;s/ü/ue/g;s/ß/ss/g;s/Ä/Ae/g;s/Ö/Oe/g;s/Ü/Ue/g' \
           | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9]\+/_/g;s/^_//;s/_$//')
    ziel="kapitel/${nr}_${name}.tex"
    # LaTeX-Sonderzeichen im Titel escapen (& % # _)
    TITEL="$titel" LABEL="$name" NR="$nr" perl -ne \
      'next if /Wird von|Kein .documentclass/;
       (my $t = $ENV{TITEL}) =~ s/([&%#_])/\\$1/g;
       s/Kapitel NN — TITEL/Kapitel $ENV{NR} — $ENV{TITEL}/; s/TITEL/$t/g; s/LABEL/$ENV{LABEL}/g; print' \
      kapitel/_vorlage.tex > "$ziel"
    schreibe_kapitelliste
    echo "NEU: $ziel  (Label: sec:$name)"
    ;;
  log)    log_kurz "$BUILD/k_$(finde_kapitel "${2:?Nummer fehlt}").log" ;;
  clean)  rm -rf "$BUILD" "$PDFS"/*.pdf; echo "build/ und pdfs/ geleert" ;;
  [0-9][0-9]|[0-9][0-9][a-z])
    k=$(finde_kapitel "$cmd") || { echo "$k"; exit 1; }
    for v in $(kapitel_liste); do
      [ "$v" = "$k" ] && break
      [ -f "$BUILD/kapitel/$v.aux" ] || { echo "Hinweis: $v noch nie gebaut — Nummern/Seiten ggf. falsch (einmal ./build.sh alle)"; break; }
    done
    baue_kapitel "$k" || exit 1
    ;;
  *) sed -n '3,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
