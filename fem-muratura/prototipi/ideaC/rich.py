import numpy as np
for geo,nr,lam,N,cop in (('pilastro',24,.9,18,((8,12),(12,16))),('pannello',128,1.4,56,((32,64),(64,96)))):
    R=np.load(f'rif/{geo}_{nr}_pardiso_0_{lam}_latiNone.npz')['hist']; k=np.arange(1,N+1)*lam/N; I=lambda h:np.interp(k,h[:,0],h[:,1])
    for tol in ('1e-5','1e-3'):
        for a,b in cop:
            try: A,B=(np.load(f'out_{geo}_N_{n}_{N}_{tol}.npz') for n in (a,b))
            except FileNotFoundError: continue
            q=(b/a)**2; e=(q*I(B['V'])-I(A['V']))/(q-1)/I(R)-1
            print(geo,tol,f'Rich {a}+{b} t {A["t"]+B["t"]:.1f} fatt {A["its"]}+{B["its"]} max {abs(e).max()*100:.2f}% fin {e[-1]*100:+.2f}%')
