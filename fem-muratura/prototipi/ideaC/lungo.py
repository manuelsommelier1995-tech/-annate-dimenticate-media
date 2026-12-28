import sys; from salto import *
geo,n,lam,dl=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); g=crea(geo,n)
A=Analisi(g[0],Materiale(),*g[1:],solutore='pardiso',tol=1e-3)
try: A.run(lam,dl)
except Exception as e: print(e)
H=np.array(A.hist); print(geo,n,'t %.1f'%H[-1,3],'fatt',A.its,'tagli',A.tagli); print([(round(h[0],2),round(h[1]/1e3,2)) for h in H[::max(1,len(H)//14)]],H[-1,:2])
