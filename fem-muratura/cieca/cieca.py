"""python cieca.py caso [kE= Gf= ...]; vedi PROTOCOLLO.md"""
import os, sys, csv; Q = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, Q + '/../prova_reale'); os.chdir(Q)
import lento
from lento import *
R = {int(r['caso']): r for r in csv.DictReader(open('pareti.csv'), delimiter=';')}
class Muto(Lento): pass
def calcola(k, kE=500., Gf=.02, cap=280., tag='base'):
    r = R[k]; B, H, s, p, ft, fc, c, mu = (float(r[x]) for x in 'B H s sigma0 ft fc c mu'.split()); t0 = time.time(); E = kE * fc
    S = Lento(E, ft, Gf, p, L=B, H=H, t=s, n=round(B / 42), lun=42., fc=fc, libera=True); S.mat.eta, S.tol = 1e-4, 1e-3
    S.con_mu, S.esauriti, S.dp = True, 0, 0.; S.attrito(mu, c); S.passo(0.); C = [(0., 0.)]; fine = 'fine'; um = .008 * H
    for i in range(1, 41):
        x = S.assesta(um * i / 40, 25, 1000., 2e-3)
        if x is None: fine = 'stop'; break
        C.append((um * i / 40, S.hist[-1][1] / 1e3))
        if time.time() - t0 > cap: fine = 'tempo'; break
    C = np.array(C); j = C[:, 1].argmax(); Ve = float(r['Vexp'])
    print('%2d %-22s %-4s prova %.0f modello %.0f (%.2f) a %.1f mm di %.1f | non assestati %d, %s %.0fs' % (k, r['tipo'][:22], r['rottura'], Ve, C[j, 1], C[j, 1] / Ve, C[j, 0], C[-1, 0], S.esauriti, fine, time.time() - t0), flush=True)
    np.savez(f'ris/{tag}_{k}.npz', C=C, fine=fine, d=S.d, es=S.esauriti)
if __name__ == '__main__': calcola(int(sys.argv[1]), **{a.split('=')[0]: (a.split('=')[1] if a.startswith('tag') else float(a.split('=')[1])) for a in sys.argv[2:]})
