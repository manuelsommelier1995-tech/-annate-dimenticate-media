from biblio import *
# limite inferiore con "ancore": campi equilibrati a domanda minima per lam crescenti
caso=sys.argv[1];fr=[float(a) for a in sys.argv[2].split(',')]
g=dict(facciata=facciata,sezione=sezione)[caso];z=fine(g,.5);nz=z.max()+1
lb=Fela(z,.5,'LB');TH=campioni(nz,2000,1);B=Bib();B.cut,B.pt=pickle.load(open(f'bib_{caso}.pkl','rb'))
med=np.tile(MED,nz);l0=B.pt[0][1]
U=B.sopra(TH)
for a in fr:
    d=lb.demand(med,a*l0)
    if d is None: print('fallito',a);continue
    B.pt.append((d*(1+1e-6),a*l0));print(a,(d/med).reshape(-1,3).round(2).tolist())
    L=B.sotto(TH);print('fratt5%%  [%.4f %.4f] med [%.4f %.4f] scarto medio %.3f'%(np.quantile(L,.05),np.quantile(U,.05),np.median(L),np.median(U),((U-L)/U).mean()),flush=True)
# verita' LB su 12 campioni
rng=np.random.default_rng(5);ii=rng.choice(2000,12,replace=False);v=np.array([lb.solve(TH[i])[0] for i in ii])
print('LB vero ',v.round(3));print('LB bib  ',L[ii].round(3));print('UB bib  ',U[ii].round(3));print('rapporto LBvero/UBbib',(v/U[ii]).round(3))
