# FEM adattivo per muratura

Obiettivo: metodo FEM non lineare più leggero per murature storiche, a parità di errore. Si procede a step: pannello, arco, volta, infine Duomo di Modena (geometria ancora da preparare). Rispondere in italiano, conciso.

Codice riscritto da zero: non deriva dal precedente `pannello_adattivo.py`, i materiali sono altri e i risultati non sono confrontabili numero per numero.

## File
- `fem_muratura.py`: materiale, mesh (`pannello`, `arco`, `pilastro` 3D), solutori, `Analisi(...).run(lam_max, dl)`
- `test_fem.py`: tangente numerica, energia di frattura, confronto fra solutori, lati grossi
- `costo3d.py`: costo di una fattorizzazione 3D; `frontiera.py`: errore contro tempo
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

Attenzione: questi tempi confrontano la STESSA mesh. A parità di errore vedi sotto.

## Prova 3D e verdetto: il metodo ad albero non conviene
`pilastro(n)`: cubo 1280 mm, base incastrata, testa spinta a 30 gradi. Un blocco cambiato si aggiorna in 0,08 s contro 3,8 s di Pardiso (n=24), ma il danno raggiunge il 75% dei blocchi a 0,85 mm e il vantaggio sparisce.

Errore sul taglio rispetto a n=24 completo, fino a 0,9 mm (`frontiera.py`; i calcoli n=24 sono stati lanciati in parallelo, tempi indicativi):
| Calcolo | Tempo | Errore max |
|---|---|---|
| FEM n=8 | 1,4 s | 2,05% |
| FEM n=12 | 7,6 s | 0,88% |
| FEM n=16 | 27 s | 0,46% |
| Albero n=16, facce sempre grosse | 14 s | 1,89% |
| Albero n=24, facce sempre grosse | 57 s | 1,47% |
| Albero n=24, facce adattive | 390 s | 0,61% |
| FEM n=24 (riferimento) | 304 s | - |

Una mesh rada con FEM normale è più veloce E più precisa. Nel 2D l'albero è solo in linea: n=96 Pardiso 23,6 s / 0,45%, albero n=128 33,6 s / 0,27%.
Richardson da mesh rade: valori in `risultati/frontiera.txt`.

**Regola: ogni metodo nuovo va giudicato su errore e tempo insieme, contro mesh più rade, mai a parità di mesh.**

## Idee provate e scartate
- **Ricongelare i blocchi danneggiati**: sotto carico monotono sono aperti in media il 31% dei blocchi 16x16 e ne evolvono il 29%. Quasi nulla da richiudere. Da rivalutare con carico ciclico.
- **Fattorizzazione vecchia + GMRES**: circa 20 iterazioni interne per soluzione, più lento.
- **Soglia > 0 sul cambio di tangente**: guadagno dentro il rumore di misura.

## Limiti
- Sull'arco il metodo NON batte Pardiso. A n=24 il carico iniziale dell'arco non converge.
- Due calcoli con passi tagliati in modo diverso differiscono fino a circa 0,1% (percorso di danno).
- Materiali non calibrati; manca lo schiacciamento; solo carico monotono; albero in Python.
- Nessuna novità dimostrata: condensazione adattiva (Llau 2015, Mezher 2022), rifattorizzazione parziale e riduzione delle interfacce sono note.

- Misurato solo il taglio globale, non ampiezza e posizione delle fessure.

## Prossimi passi
1. Elemento grosso ma accurato (ordine più alto o mesh adattiva che parte rada): obiettivo sul pilastro errore < 0,5% in meno di 7,6 s.
2. Misurare anche l'errore locale sulle fessure.
3. Robustezza dell'arco, danno a compressione, confronto con prove sperimentali.
