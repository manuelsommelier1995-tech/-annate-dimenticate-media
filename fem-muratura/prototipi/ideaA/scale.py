"""Richardson per scala: T ottimo di rif = b + T(b-a) su ogni livello di Haar, contro l'indicatore calcolabile coerenza(a,b)"""
import pickle; from campi import *
def camp(geo,n):
    if geo!='arco' : return campo(geo,n)
    s=pickle.load(open(f'rif_arco_{n}.pkl','rb'))['stati'][1.0]; return dict(n=n,d=s[2].astype(float),w=fess(geo,n,s[0],s[2]))
def livelli(f,geo,n,Nb):
    N=1; prec=None; out=[]
    while N<=Nb:
        A=su(f,geo,n,N); out.append(A if prec is None else A-np.kron(prec,np.ones([p//q for p,q in zip(A.shape,prec.shape)]))); prec=A; N*=2
    return out
casi=[('pannello',32,64,128,32),('pannello',64,96,128,32),('pannello',32,64,96,32),('pilastro',8,12,24,8),('pilastro',12,16,24,8),('pilastro',8,12,20,8),('pilastro',16,20,24,8),('arco',4,8,16,4)]
if __name__=='__main__':
    M={}
    for geo,a,b,r,Nb in casi:
        for n in (a,b,r):
            if (geo,n) not in M: M[geo,n]=camp(geo,n)
        for q in 'wd':
            La,Lb,Lr=(livelli(M[geo,n][q],geo,n,Nb) for n in (a,b,r))
            rr=[]
            for x,y,z in zip(La,Lb,Lr):
                D=y-x; T=(D*(z-y)).sum()/(D*D).sum(); coe=(x*y).sum()/np.sqrt((x*x).sum()*(y*y).sum())
                g=(y*z).sum()/(y*y).sum()
                rr.append(f'{T:+.2f}/{coe:.2f}/{g:.2f}')
            print(geo,a,b,'->',r,q,'T*/coer/gain*:',' '.join(rr),f'(T teorico p=2 {1/((b/a)**2-1):.2f})')
