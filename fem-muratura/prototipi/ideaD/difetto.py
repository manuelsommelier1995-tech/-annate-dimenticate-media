"""il danno su tensione effettiva con split s+/s- perde la compressione parallela alla fessura quando nu>0"""
import numpy as np
from fem_muratura import *
for nu in (.2,0.):
    m=Materiale(nu=nu); A=m.ammorbidimento(20.)
    for e1 in (0.,1e-3,4e-3,8e-3): s=m.risposta(np.array([[e1,-1e-3,0.]]),np.array([.1]),np.array([A]))[0][0]; print('nu',nu,'eps fessura',e1,'eps lungo la fessura -1e-3 -> sigma lungo la fessura %.3f MPa (atteso circa -1.5)'%s[1])
x=np.array([.4,1.4,3.,5.,8.])
for nu in (.2,0.):
    g=pannello(32); a=Analisi(g[0],Materiale(nu=nu),*g[1:],solutore='pardiso')
    try: a.run(8.,.1)
    except Exception as e: print(e)
    h=np.array(a.hist); x_=x[x<=h[-1,0]+1e-9]; print('FEM 32 nu',nu,'V',np.round(np.interp(x_,h[:,0],h[:,1])/1e3,1),flush=True)
