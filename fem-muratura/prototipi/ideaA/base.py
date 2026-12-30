import sys,pickle; from salti import *
geo=sys.argv[1]; tol=float(sys.argv[3]) if len(sys.argv)>3 else 1e-5
for n in map(int,sys.argv[2].split(',')):
    l,dl=GEO[geo]; t=time.perf_counter(); a=An(geo,n,tol).run(l,dl); T=time.perf_counter()-t
    print(geo,n,'gdl',a.m.ndof,'t %.2f (con prep. %.2f)'%(a.time,T),'its',a.its,'tagli',a.tagli,{k:round(v,2) for k,v in a.t.items()},flush=True)
    pickle.dump(dict(hist=np.array(a.hist),stati=a.stati,its=a.its,t=a.time),open(f'rif_{geo}_{n}.pkl','wb'))
