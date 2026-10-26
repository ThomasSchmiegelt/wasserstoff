PAPER-SPALTUNG  (wasserstoff, V0.4, 21.10.2026)
====================================================================
Quelle:   ../paper_bz_flugbetrieb.pdf  (35 Seiten)
Ordner:   dieser (pdfs/) — 15 Einzel-PDFs

Dateien:
  00_titel_abstract.pdf        Titel + Abstract + Inhalt (S. 1-2)
  kapitel01_*.pdf              S. 3
  kapitel02_*.pdf              S. 4-14   (BZ im Flugbetrieb, inkl. neu 2.1
                                          Funktionsprinzip + neu 2.17
                                          Industrie-Programme)
  kapitel03_*.pdf  ..  kapitel14_*.pdf   je 1 Kapitel
  PLAN.txt                   Seitenzuordnung pro Datei

ZURUECK-ZUSAMMENFUEHREN (Merge):
  pdftk alle Dateien nach PLAN-Reihenfolge zu einem PDF zusammenfuehren
  ODER (besser, weil hyperref-Links erhalten):
    pdfunite 00_*.pdf kapitel01*.pdf kapitel02*.pdf ... kapitel14*.pdf \
            > paper_zusammen_gefuegt.pdf
  -> siehe:  paper_zusammen_gefuegt.pdf  (bereits erzeugt, 35 Seiten)
====================================================================
