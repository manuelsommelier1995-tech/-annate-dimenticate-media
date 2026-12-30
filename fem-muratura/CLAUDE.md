# FEM adattivo per muratura

Obiettivo: metodo FEM non lineare più leggero per murature storiche, a parità di errore. Si procede a step: pannello, arco, volta, infine Duomo di Modena (geometria ancora da preparare). Rispondere in italiano, conciso.

Codice riscritto da zero: non deriva dal precedente `pannello_adattivo.py`, i materiali sono altri e i risultati non sono confrontabili numero per numero.

## ATTENZIONE: difetto nel materiale (`difetto_poisson.py`)
Con nu=0,2 l'apertura di una fessura annulla la compressione parallela (da -1,5 a 0 MPa con 0,05 mm): lo split sulle tensioni effettive trascina il termine di Poisson anche a fessura aperta. Sul pannello n=32 il taglio a 5 mm è 91 kN contro 120 con nu=0. Tutti i valori ottenuti finora dopo la fessurazione (nu=0,2) vanno rifatti dopo la correzione.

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

## Tre idee provate da agenti (`prototipi/`, da lanciare con `PYTHONPATH=.` da qui)
- **A, estrapolazione con danno**: bocciata. Non batte Richardson; estrapolare le fessure dà esiti incoerenti.
- **B, elemento quadratico che commuta dove c'è danno (`qbp`)**: non batte in modo dimostrabile H27 classico. H27 è molto efficiente sul cubo (1,0-1,1 s, errore 0,41%), ma su un secondo caso 3D è peggio di H8.
- **C, salto della storia di carico**: bocciata. Analisi limite conica (nota): stima rapida per eccesso del collasso, utile come controllo a parte.
- Tolleranza di Newton 1e-3 invece di 1e-5: sul cubo dimezza le iterazioni, sul pannello aumenta l'errore.

## Problema di fondo: le fessure non sono affidabili (`affidabilita.py`)
- Danno L1 contro n=24 sul cubo: n=8 84%, n=16 35%.
- Pannello n=64, cambiando solo il passo: taglio fino a 0,86%, danno 9-12%.
- I riferimenti hanno errore proprio: cubo n=24 circa 0,7%, pannello n=128 1,15% rispetto a n=192. Classifiche sotto circa 1% NON significative (vale anche per le tabelle sopra e per Richardson).

## Secondo giro: idee D, E, F (`prototipi/`)
- **D, fessure libere dalla mesh**: stabile su arco e pannello, ma cede in altri controlli (nu=0, ft bassa) e non è più veloce del FEM. Sospesa. Ha scoperto il difetto di Poisson.
- **E, un danno per concio**: stabile, ma il merito è della regolarizzazione. Precedente: Bilby 1994. **Danno a gradiente standard** (`ideaE/conci.py`, tipo 'grad', nu=0) ricontrollato: n=32 contro 96 danno 4%, apertura 15%, taglio 2,3%; n=64 contro 96 danno 1%, apertura 4%; passo /4 identico. È il nuovo modello base (non validato con prove).
- **F, biblioteca di meccanismi corretta**: analisi limite su pixel, senza mesh. Ogni meccanismo dà un limite superiore lineare nelle resistenze e si riusa per tutti i materiali; correzione incrociata. Stima il frattile 5% del moltiplicatore sismico di collasso.

Ricontrollo di F (`verifiche/vf.py`, errore rms %, 6 analisi; ridge e lognormale = concorrenti più forti del Monte Carlo semplice):
| Caso | F | lognormale | ridge |
|---|---|---|---|
| Facciata a zone, campioni nuovi | 3,3 | 5,4 | 4,7 |
| Sezione a zone, campioni nuovi | 6,4 | 12,5 | 11,6 |
| Facciata, resistenza variabile per pixel | 3,1 | 5,5 | 4,9 |
| Sezione 0,25 m, variabile per pixel | 27 (fallisce) | - | - |

Limiti di F: trazione duttile (può sovrastimare la sicurezza), 3D non a convergenza, solo limite superiore. Precedente più vicino da leggere per intero: Vicente da Silva e Antão 2026, doi 10.1680/jgele.25.00023.

## Idea G: meccanismi corretti con danno a gradiente (`ideaG/`)
`spinta.py`: picco del moltiplicatore sismico con danno a gradiente (nu=0), su pixel, arco di lunghezza. Facciata 0,3745 (h 0,25) contro 0,3698 (h 0,125); parete 0,536 contro 0,509. Passo ininfluente nel caso mediano.
120 materiali per struttura (ft per zona, cov 0,5). Tabelle complete in `ideaG/esito.txt` (rigenerabili con `python esito.py parete facciata`).
- **Fatto principale: il picco fragile vale circa metà dell'analisi limite** (mediana 0,54 parete, 0,51 facciata; fino a circa 0,3 in singoli casi). L'analisi limite con trazione duttile da sola NON è cautelativa.
- **G vince sulla parete, non sulla facciata**: verdetto generale NON dimostrato. Sulla facciata cambia il modo di rottura fra un materiale e l'altro e il rapporto fragile/limite non è costante.
- Restano 13 casi su 120 della facciata (3 della parete) senza discesa del carico osservata: il picco lì è un minorante.
- Precedenti vicini: Zeng 2024 (tesi, multi-fedeltà per pareti in muratura), Benasciutti-Milani 2008/2010 (superfici di risposta), Vicente da Silva-Antão 2026 (meccanismi riusati). Letti solo i riassunti.

## Confronto con prove reali (`prova_reale/`, grafico `confronto.png`)
Fonte: tesi Gatta (Sapienza), sez. 2.2.2, tab. 4.4, 5.4, 5.5; originali Raijmakers-Vermeltfoort 1992 e Anthoine et al. 1995 NON letti. E, ft, fc presi dalla tesi (scelti la' anche per i suoi modelli, quindi previsione solo in parte cieca); Gf non riportata: provata 0,01-0,05 N/mm. Curve lette a occhio, circa 2 kN.
Aggiunto lo schiacciamento (`parete.py`, tangente verificata con `controllo_legge.py`).
| Parete | Prova, kN | Modello, kN | Formula a mano |
|---|---|---|---|
| Ispra bassa, carico verticale costante | 83 | 90 (79-98 con Gf) | 85 (taglio diagonale) |
| Ispra alta, carico verticale costante | 72 | 67 | 67 (pressoflessione) |
| Eindhoven J4D/J5D, altezza bloccata, 0,3 MPa | 51-53 | 150 e sale | - |
| Eindhoven J6D, 1,21 MPa | 72 | 161 e sale | - |
| Eindhoven J7D, 2,12 MPa | 98 | 148 e sale | - |
- **Regge** fino al primo picco con carico verticale costante; mesh ininfluente su quel picco (n 24 e 32). Non batte le formule a mano su pareti semplici.
- **Fallisce** con dilatazione impedita e dopo il picco: la forza risale (bassa: 73 a 86 kN, prova giu' a circa 50). Reazione verticale J4D: modello 288, prova circa 100-110 kN. Ne' ft ne' E ne' Gc dimezzati/aggiunti risolvono. Ipotesi dell'attrito: vedi sotto, spiega solo una parte.
- **Arresto del solutore diverso da crollo**: senza rigidezza residua (`eta=1e-4`) la parete alta si fermava a 58-60 kN per motivi numerici. `ideaG/spinta.py` NON ha rigidezza residua ne' schiacciamento: ricontrollo fatto (`ideaG/ricontrollo.py`, 94 casi, eta=1e-4): variazione mediana 0,1-0,4%, oltre 5% solo in 4 casi della facciata (max +23%); rapporto fragile/limite invariato (0,46-0,58 nei gruppi). Resta senza attrito e senza schiacciamento.
- `crollo.py`: arco di lunghezza, poi danno ritardato per attraversare le rotture improvvise.

## Scorrimento con attrito (`parete.py`, `lento.py`, grafico `attrito.png`)
Sui giunti orizzontali: |t| <= c(1-d) + mu*N, senza dilatanza, ritorno implicito, tangenti verificate. `lento.py` sostituisce l'arco di lunghezza: spostamento imposto, danno e scorrimento ritardati e fatti assestare a ogni passo; attraversa le rotture in 2-50 s; piu' giri o mesh n=36 cambiano il massimo di circa 1-2 kN.
mu=0,58 e c=0,25 MPa fissati PRIMA. Misure trovate dopo (Binda 1995, in tesi Bomben, Trieste, tab. 5) per Ispra: mu 0,58, c 0,23, fc 6,2, E 1491 MPa. Quindi mu=0,4 e' un accomodamento: SCARTATO.
Massimo, kN (su tutto lo spostamento della prova; a Eindhoven spesso e' a fine corsa, non un vero picco):
| Parete | Prova | Senza attrito | mu 0,58 | mu 0,4 |
|---|---|---|---|---|
| J4D/J5D | 51-53 | 150 | 114 | 58 |
| J6D | 72 | 161 | 157 | 92 |
| J7D | 98 | 148 | 149 | 105 |
| Ispra bassa | 83 | 89 | 91 | 82 |
| Ispra alta | 72 | 67 | 67 | 66 |
- **Criterio dichiarato**: Ispra non peggiora in modo sostanziale, Eindhoven migliora ma resta sbagliata con mu=0,58. L'attrito e' tenuto come opzione, NON basta.
- Con mu=0,4 la bassa dopo la rottura resta a 50-56 kN (prova circa 50). Ma J4D ha forma sbagliata: scende a 20 kN a 1,6 mm, prova 51. Scarto medio sulla curva 15-30% a Eindhoven. Alta: cede a 10,8 mm, la prova no.
- Il calo della resistenza a compressione (Gc=5, valore non da fonte) conta quando il carico e' alto: J7D 149 -> 112, con discesa vera dopo il picco.
- Nessuna combinazione provata riproduce tutte e tre le Eindhoven.

## Previsione alla cieca su 51 pareti: CRITERIO NON SUPERATO (`cieca/`)
Protocollo salvato prima dei calcoli (`PROTOCOLLO.md`); dati misurati dalla rassegna PMC8200034; `esito.txt`, `risultati.csv`; rifare con `cieca.py caso`, poi `giudizio.py`.
| Errore assoluto medio | Tutte (51) | Senza 44-53 (41) | Mattoni pieni 31-34 (4) |
|---|---|---|---|
| Modello | 26% | 23% | 63% |
| Minimo fra pressoflessione e Turnsek | **20%** | **12%** | **6%** |
| Minimo degli autori (tab. 6) | 25% | 24% | 6% |
| Solo Turnsek | 41% | 19% | 6% |
- Il modello sovrastima in media del 20% e di oltre il 20% in 27 pareti su 51: NON cautelativo.
- Senza 44-53 la formula a mano e' migliore in modo significativo (11 punti, IC 95% 4-19). Su tutte e 51 la differenza (5 punti) non lo e'.
- Meglio sulle rotture per scorrimento o flessione (16%, pari alla formula); male sul taglio diagonale (28% contro 10%).
- E 250-1000 fc e Gf 0,01-0,05 (8 pareti): media 1,37-1,50, nessuna variante lo salva. Primo picco invece del massimo (scelto dopo): 23% contro 26%.
- 44-53: ft di tab. 5 incoerente con tab. 10 nella fonte. Lo schema dei vincoli e' quello delle formule degli autori, non verificato prova per prova. 35 pareti su 51 non arrivano a fine corsa: li' il massimo e' un minorante, quindi la sovrastima vera puo' essere maggiore.
- **Conseguenza**: il rapporto fragile/limite di circa 0,5 dell'idea G dipende da questa famiglia di modelli non validata: non usarlo come dato.

## Limiti
- Sull'arco il metodo NON batte Pardiso. A n=24 il carico iniziale dell'arco non converge.
- Due calcoli con passi tagliati in modo diverso differiscono fino a circa 0,1% (percorso di danno).
- Materiali non calibrati; schiacciamento e attrito solo in `prova_reale/`; solo carico monotono; albero in Python.
- Nessuna novità dimostrata: condensazione adattiva (Llau 2015, Mezher 2022), rifattorizzazione parziale e riduzione delle interfacce sono note.

- Misurato solo il taglio globale, non ampiezza e posizione delle fessure.

## Biblioteca di meccanismi + correzione: i mattoni sono gia' pubblicati (letti solo i riassunti)
- Meccanismi con resistenze casuali: Augusti-Baratta 1972; Ditlevsen-Bjerager 1989.
- Analisi limite di edifici in muratura + modello sostitutivo + Monte Carlo: Milani-Benasciutti 2010 (10.12989/SEM.2010.34.4.417).
- **Il piu' vicino**: Zeng 2024, tesi (10.7939/r3-wq4j-hf34): formule di norma corrette con pochi FEM, multi-fedelta', pareti in muratura.
- Dove indagare con le prove: Cattari et al. 2015 (10.1007/s10518-014-9648-3). Affidabilita' del telaio equivalente su edifici provati: Haindl 2026 (10.5075/epfl-thesis-11260).
- Non trovata la combinazione esatta su edificio intero con aperture: e' un'applicazione, non un'invenzione. Regola fissata prima: fermarsi qui come ricerca di novita'.

## Dati parete D di Pavia (Magenes 1995; da tesi Gatta, Sapienza, e Bomben, Trieste)
Spessore 250 mm. In pianta (cm): 115 maschio, 94 porta, 182 maschio, 94 porta, 115 maschio = 600. In altezza dal basso: 214,5 / 169 / 123,5 / 136,5 cm (verificare sul disegno, fig. 2.26 Gatta, quali tratti sono fasce).
Carichi verticali 248,4 kN (1o piano) e 236,8 kN (2o); peso 18 kN/m3; forze orizzontali uguali ai due piani; mattoni e giunti come Ispra (fc 6,2; c 0,23; mu 0,57-0,58).
Taglio massimo alla base circa 150 kN. Il valore e' ormai noto: un confronto NON sarebbe piu' alla cieca. Architravi non documentati (Bomben).

## Prossimi passi
1. NON sviluppare oltre il modello di materiale ne' cercare novita' in questa combinazione.
2. Duomo: rilievo/geometria, poi analisi dei meccanismi di collasso (metodo consolidato, secondo norma), con incertezza dei materiali; software riconosciuto come riferimento.
3. Gli strumenti scritti qui (biblioteca di meccanismi) si possono usare come aiuto al calcolo, non come metodo nuovo.

## RIPARTIRE DA QUI
Richiesta dell'utente: alla ripresa, estendere a **tutto l'edificio** (Duomo di Modena).
1. Serve la geometria: chiedere se esiste un rilievo (piante, sezioni, nuvola di punti); altrimenti cercare le dimensioni pubblicate, con fonte per ogni misura.
2. Dividere in parti (facciata, navate, archi, volte, absidi; legame con la Ghirlandina a parte) e calcolare i meccanismi di collasso di ciascuna.
3. Materiali incerti: risultato con margine, e quali misure contano di piu'. Studio preliminare, non verifica ufficiale.
Le fonti scaricate non sono nel repo: PMC8200034 (rassegna) e tesi Bomben https://arts.units.it/bitstream/11368/3074943/2/PhD_Bomben.pdf ; i dati utili sono in `cieca/pareti.csv` e in questo file. Le curve grezze `cieca/ris/` non sono salvate: si rigenerano con `cieca.py` (circa 30 minuti), la sintesi e' in `cieca/risultati.csv`.
