from biblio import *
caso=sys.argv[1];NIT=int(sys.argv[2]);q=.05
g=dict(facciata=facciata,sezione=sezione)[caso];z=fine(g,.5);nz=z.max()+1
lb=Fela(z,.5,'LB');ub=Fela(z,.5,'UB');TH=campioni(nz,2000,1);B=Bib()
t0=time.time();print(caso,'zone',nz,'pixel',(z>=0).sum(),'var',lb.nv,ub.nv)
print('mediana',aggiungi(B,lb,ub,np.tile(MED,nz)))
aggiungi(B,lb,ub,TH.min(0)) if 0 else None
hist=[]
for it in range(NIT):
    U=B.sopra(TH);L=B.sotto(TH) 
    qu,ql=np.quantile(U,q),np.quantile(L,q);hist.append((it,ql,qu))
    print(it+1,'frattile5%% [%.4f %.4f]  mediana [%.4f %.4f]  scarto medio %.3f  t=%.0f (solver %.0f)'%(ql,qu,np.median(L),np.median(U),((U-L)/U).mean(),time.time()-t0,lb.t+ub.t),flush=True)
    i=np.argmax(np.where((L<=qu*1.02),U-L,-1)) if it%2 else np.argmax((U-L)/U)
    aggiungi(B,lb,ub,TH[i]);pickle.dump((B.cut,B.pt),open(f'bib_{caso}.pkl','wb'))
pickle.dump((B.cut,B.pt),open(f'bib_{caso}.pkl','wb'))
