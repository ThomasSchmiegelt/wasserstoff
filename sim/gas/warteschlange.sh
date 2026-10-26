#!/bin/bash
# Arbeitet die FluidX3D-Faelle nacheinander ab (GPU exklusiv). Fortsetzbar: fertige Faelle (ergebnis.json
# vorhanden) werden uebersprungen. Aufsicht: sim/gas/status.json, sim/gas/warteschlange.log.
# Aufruf: nohup sim/gas/warteschlange.sh faelle/A_re27.json ... > /dev/null 2>&1 &
cd "$(dirname "$0")/../.."
for f in "$@"; do
  n=$(basename "$f" .json)
  if [ -f sim/gas/laeufe/$n/ergebnis.json ] && [ -f sim/gas/laeufe/$n/qx.bin ]; then echo "$(date +%T) $n schon fertig" >> sim/gas/warteschlange.log; continue; fi
  if [ -f sim/gas/STOPP ]; then echo "$(date +%T) STOPP-Datei gefunden" >> sim/gas/warteschlange.log; break; fi
  echo "$(date +%T) start $n" >> sim/gas/warteschlange.log
  .venv/bin/python sim/gas/lauf_fluidx3d.py sim/gas/$f > sim/gas/laeufe_$n.out 2>&1
  echo "$(date +%T) ende $n rc=$? $(tail -1 sim/gas/laeufe_$n.out)" >> sim/gas/warteschlange.log
done
echo "$(date +%T) WARTESCHLANGE LEER" >> sim/gas/warteschlange.log
