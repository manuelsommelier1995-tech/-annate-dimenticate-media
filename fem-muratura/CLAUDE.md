# FEM adattivo per muratura

Obiettivo: metodo FEM non lineare più leggero per murature storiche, a parità di errore. Si procede a step: pannello, arco, volta, infine Duomo di Modena (geometria ancora da preparare). Rispondere in italiano, conciso.

Codice riscritto da zero: non deriva dal precedente `pannello_adattivo.py`, i materiali sono altri e i risultati non sono confrontabili numero per numero.

## File
- `fem_muratura.py`: materiale, mesh (`pannello`, `arco`), solutori, `Analisi(...).run(lam_max, dl)`
- `test_fem.py`: tangente numerica, energia di frattura, confronto fra solutori, lati grossi
- `confronto.py`: una analisi da riga di comando; `tempi.sh`: tutte le misure; `riassunto.py`, `stato_blocchi.py`: tabelle

## Metodo
Danno a sola trazione (Rankine, split s+/s-, crack band), Q4, Newton con tangente consistente. Materiale ipotetico: E 1500 MPa, nu 0,2, ft 0,10 MPa, Gf 0,02 N/mm.
1. **Albero**: bisezione ricorsiva degli elementi, condensazione gerarchica; a ogni iterazione si ricondensano solo le foglie con tangente cambiata e i loro antenati. Stessa soluzione del FEM completo. Vale per geometria qualsiasi.
2. **Lati grossi** (`soglia_lati=0`): i lati fra foglie sane hanno 3 nodi (interpolazione quadratica) e si raffinano quando arriva il danno. Introduce un piccolo errore.

## Risultati (un thread, in sequenza, 2 giri, secondi min-max)
| | Pannello, 32.767 gdl, 1,4 mm | Arco, 8.670 gdl, 1 mm |
|---|---|---|
| FEM completo, SuperLU | 111-113 | 4,5-6,0 |
| FEM completo, Pardiso | 47-58 | 3,8-4,0 |
| Albero | 40-52 | 4,2-5,2 |
| Albero + lati grossi | 34-39 | 5,5-6,0 |

Pannello a 0,7 mm (secondo giro): 49,5 / 28,0 / 17,7 / 10,2 s. Scarto massimo sul taglio con i lati grossi: 0,27%.

## Idee provate e scartate
- **Ricongelare i blocchi danneggiati**: sotto carico monotono sono aperti in media il 31% dei blocchi 16x16 e ne evolvono il 29%. Quasi nulla da richiudere. Da rivalutare con carico ciclico.
- **Fattorizzazione vecchia + GMRES**: circa 20 iterazioni interne per soluzione, più lento.
- **Soglia > 0 sul cambio di tangente**: guadagno dentro il rumore di misura.

## Limiti
- Sull'arco il metodo NON batte Pardiso. A n=24 il carico iniziale dell'arco non converge.
- Due calcoli con passi tagliati in modo diverso differiscono fino a circa 0,1% (percorso di danno).
- Materiali non calibrati; manca lo schiacciamento; solo 2D e carico monotono; albero in Python.
- Nessuna novità dimostrata: condensazione adattiva (Llau 2015, Mezher 2022), rifattorizzazione parziale e riduzione delle interfacce sono note.

## Prossimi passi
1. Prova 3D su blocco piccolo: è lì che la riduzione delle interfacce dovrebbe pesare di più (ipotesi da verificare).
2. Robustezza dell'arco (controllo ad arco di lunghezza) e poi volta.
3. Danno a compressione, confronto con prove sperimentali.
4. Leggere Llau e Mezher per intero.
