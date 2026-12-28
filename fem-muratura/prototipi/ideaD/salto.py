# salto misurato allo stesso modo nei due metodi: spostamento relativo fra due punti a cavallo della fessura (come un fessurimetro)
import numpy as np, sys
from fessure import *
PT={'diag':((440,440),(840,840)),'diag_alto':((300,700),(580,980)),'base':((0,300),(0,0)),'testa':((1280,980),(1280,1280)),'angolo_dx':((880,80),(1080,280)),'angolo_sx':((200,1000),(400,1200))}
def mio(M):
    S=M.S; U=S.u0@M.carico+M.Z@M.a; n=int(round(len(S.el)**.5)); H=1280/n
    def u(P):
        i=np.minimum((np.array(P)/H).astype(int),n-1); e=i[0]*n+i[1]; X=S.xy[S.el[e,:4]]; c=X.mean(0); p=(np.array(P)-c)/(H/2); p=np.clip(p,-1,1)
        for _ in range(3): p=p+np.linalg.solve((q8(*p)[1]@S.xy[S.el[e]]).T,P-M.fis(e,p))
        return M.campo(e,p,M.a,M.carico)[0]
    return {k:mis(u(a),u(b),a,b) for k,(a,b) in PT.items()}
def mis(ua,ub,a,b): n=np.subtract(b,a)/np.hypot(*np.subtract(b,a)); return float(round((ub-ua)@n,4))
def fem(m,U,n):
    H=1280/n
    def u(P):
        i=np.minimum((np.array(P)/H).astype(int),n-1); x,y=np.array(P)/H-i; k=i[1]*(n+1)+i[0]; N=[(1-x)*(1-y),x*(1-y),x*y,(1-x)*y]; return sum(q*U[2*j:2*j+2] for q,j in zip(N,(k,k+1,k+n+2,k+n+1)))
    return {k:mis(u(a),u(b),a,b) for k,(a,b) in PT.items()}
if __name__=='__main__':
    for x in sys.argv[2:]:
        n,p=x.split(',')
        if sys.argv[1][:3]=='fem':
            from fem_muratura import pannello,Analisi,Materiale
            g=pannello(int(n)); m=g[0]; a=Analisi(m,Materiale(),*g[1:],solutore='pardiso').run(float(sys.argv[1][3:] or 1.4),float(p)); U=np.where(m.gdl>=0,a.u[np.maximum(m.gdl,0)],a.lam*a.u_imp); print('FEM',x,'V %.1f'%(a.hist[-1][1]/1e3),'t %.1f'%a.time,fem(m,U,int(n)),flush=True)
        else:
            M=corri('pannello',(int(n),)*2,1.4,int(p)); print('mio',x,'t %.1f'%sum(M.t),mio(M),flush=True)
