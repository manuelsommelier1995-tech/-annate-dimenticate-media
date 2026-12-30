# Previsione alla cieca su 53 pareti (scritto e salvato PRIMA di calcolare)
Dati: tabelle 5, 6 e 10 della rassegna https://pmc.ncbi.nlm.nih.gov/articles/PMC8200034/ (`pareti.csv`). Pareti 1-2 (Ispra) gia' viste: escluse dal giudizio.
- Vincoli: testa che non ruota, carico verticale costante (lo stesso schema usato dagli autori nelle formule).
- B, H, s, sigma0, ft, fc, coesione, attrito: dalla tabella, senza ritocchi.
- Non misurati, uguali per tutte: E = 500 fc, Gf = 0,02 N/mm, nu = 0, lunghezza interna 42 mm, elementi circa 42 mm, compressione senza calo dopo fc.
- Spostamento fino a 0,8% di H in 40 passi. Previsione = massimo della forza.
- Giudizio: errore assoluto medio, media e dispersione di V_modello/V_prova. Concorrenti: minimo degli autori (tab. 6), taglio diagonale Turnsek (tab. 10; stessa formula ricalcolata per le pareti 2, 9, 10 che la tabella salta), minimo fra flessione e Turnsek.
- **Successo**: errore assoluto medio piu' basso di TUTTI i concorrenti sulle 51 pareti. Mattoni forati e silicato riportati anche a parte: il modello e' pensato per muratura piena.
- Sensibilita' a E (250 fc, 1000 fc) e Gf (0,01, 0,05) dichiarate a parte, senza scegliere la migliore.
