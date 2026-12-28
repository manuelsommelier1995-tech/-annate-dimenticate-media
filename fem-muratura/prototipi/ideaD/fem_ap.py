import numpy as np, sys
from fem_muratura import *
def aperture_fem(n,dl,sol='pardiso'):
    g=arco(16*n,n); m=g[0]; a=Analisi(m,Materiale(),*g[1:],solutore=sol).run(1.,dl); h=np.array(a.hist)
    U=np.where(m.gdl>=0,a.u[np.maximum(m.gdl,0)],a.lam*a.u_imp); eps=(m.B@U[m.edof][:,None,:,None])[...,0]; s=eps@Materiale().D
    s1=(s[...,0]+s[...,1])/2+np.hypot((s[...,0]-s[...,1])/2,s[...,2]); d=a.d.reshape(s1.shape)
    w=(d*np.maximum(s1,0)/1500).mean(1)*m.lch; w=w.reshape(16*n,n); return a,h,w
if __name__=='__main__':
    for x in sys.argv[1:]:
        n,dl=x.split(','); n=int(n)
        try: a,h,w=aperture_fem(n,float(dl))
        except Exception as e: print(x,'ERR',e); continue
        th=180-(np.arange(16*n)+.5)*180/16/n; z={}
        for r,c in (('i',0),('e',n-1)):
            for k in range(7):
                v=w[np.clip(np.round(th/30),0,6)==k,c].sum()
                if v>.02: z[r,k*30]=float(round(v,3))
        wi=w[:,0]; 
        print(x,m_:=a.m.ndof,'V',np.round(np.interp([0,.25,.5,.75,1],h[:,0],h[:,1])/1e3,3),'its',a.its,'t %.1f'%a.time,'tagli',a.tagli,'\n   zone',z,'max singolo %.3f a %.1f gradi; 5 maggiori'%(w.max(),th[np.argmax(w.max(1))]),np.round(np.sort(wi)[::-1][:5],3),'n>.02:',(w[:,0]>.02).sum(),flush=True)
