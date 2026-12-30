"""Biblioteca di certificati: meccanismi (tagli affini, sopra) + campi di equilibrio (domanda per zona, sotto).
Per QUALSIASI vettore di resistenze th: max_w sum w lam_j [sum w d_j<=th, sum w=1] <= lam(th) <= min_j g0_j+g_j.th"""
import numpy as np, pickle, time, sys
from scipy.optimize import linprog
from fela import *; from casi import *
def fine(g,h): 
    z=g(.5); k=round(.5/h); return np.kron(z,np.ones((k,k),int)) 
class Bib:
    def __init__(s): s.cut=[];s.pt=[]
    def sopra(s,TH): return np.min([a+TH@g for a,g in s.cut],0)
    def sotto(s,TH):
        D=np.array([d for d,l in s.pt]).T; L=np.array([l for d,l in s.pt]); out=[]
        for th in TH:
            r=linprog(-L,A_ub=D/th[:,None],b_ub=np.ones(len(th)),A_eq=np.ones((1,len(L))),b_eq=[1.],method='highs')
            out.append(-r.fun if r.status==0 else 0.)
        return np.array(out)
def aggiungi(B,lb,ub,th,dom=True):
    lu,c=ub.solve(th);B.cut.append(c)
    ll,_=lb.solve(th);d=lb.demand(th,.995*ll) if dom else None
    B.pt.append((th,ll))
    if d is not None: B.pt.append((d*(1+1e-6),.995*ll))
    return ll,lu
