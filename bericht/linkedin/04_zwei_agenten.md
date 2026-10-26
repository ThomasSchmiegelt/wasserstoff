# LinkedIn 4 — Zwei KI-Agenten rechnen eine Brennstoffzelle

**Bild:** Collage aus `bilder/` oder Screenshot `sim/LAUFPROTOKOLL.md`
**Länge:** ca. 1.500 Zeichen

---

Ein Vormittag, eine Brennstoffzelle, zwei KI-Agenten. Was dabei herauskam, und wo es gehakt hat.

Der Auftrag an die Agenten war ein Satz: Membranfestigkeit, Temperatur des Luftgemischs und
Gasverteilung berechnen, für ein Flugzeug. Claude Code hat programmiert und gerechnet. PI, ein lokales
Sprachmodell auf derselben Grafikkarte, sollte die Handrechnungen nachprüfen.

Entstanden sind in rund drei Stunden:
• ein 0D-Betriebspunktmodell mit Höhenatmosphäre und Verdichtergrenze
• eine Strömungsrechnung der ganzen Kathodenplatte in FluidX3D (27 Mio. Zellen)
• ein Membran-FEM mit Gegenrechnung in ElmerFEM
• ein Surrogat für Flugmissionen
• ein Berichtskapitel und diese Texte

Lehrreicher waren die Irrwege, die jetzt im Laufprotokoll stehen:
→ Die reale Reynoldszahl ließ sich auf dem groben Gitter nicht rechnen. Drei Anläufe, dann ein anderer
  Weg (Re-Leiter plus feiner Einzelkanal).
→ Ein Temperaturrand in FluidX3D wirkte nicht. Die Luft blieb einfach kalt, und das fiel nur auf, weil
  ich die Luft absichtlich kalt gestartet hatte.
→ ElmerFEM lieferte erst 0 MPa, dann −47 %, dann +6 %. Drei verschiedene Ursachen.
→ Ein Druckregler war zu ungeduldig und hat die Rechnung zum Explodieren gebracht.
→ PI brauchte drei Anläufe. Beim ersten teilte es sich die Grafikkarte mit der Strömungsrechnung. Beim
  zweiten verbrauchte es 19 Minuten lang seine ganze Ausgabe fürs Nachdenken. Mit einem kurzen Rechenauftrag
  klappte es in 4 Minuten: Die Hauptgrößen stimmen auf 0,2 %. Das Urteil „Membran nicht überlastet“
  war allerdings falsch. Nachrechnen kann das lokale Modell gut, bewerten noch nicht.

Jede dieser Lektionen steht jetzt als „Skill“ für beide Agenten bereit. Beim nächsten Mal fängt keiner
von vorn an.

Mein Fazit: Die Agenten sind schnell. Das Ingenieurwissen steckt in den Prüfungen: Stimmt die
Kanalreibung mit der Analytik? Wird die Luft im Kanal tatsächlich warm? Passen zwei unabhängige FEM-Lösungen
zusammen? Diese Fragen muss man stellen, und die Agenten müssen sie beantworten.

#KI #Engineering #Simulation #Wasserstoff #ClaudeCode #OpenSource
