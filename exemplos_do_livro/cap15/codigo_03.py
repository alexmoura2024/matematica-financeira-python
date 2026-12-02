# Codigo 15B: estudo de convergencia; modelo normal equivalente.
from pathlib import Path
import csv
import numpy as np
import matplotlib.pyplot as plt
rng = np.random.default_rng(2027)
d = 1.1**np.arange(1,4)
mu = -100000 + 48000*(1/d).sum()
sigma = np.sqrt(229e6*(1/d**2).sum())
x = rng.normal(mu,sigma,size=50000)
linhas=[]
for n in (500,5000,50000):
    y=x[:n]; p=(y<0).mean(); z=1.96
    den=1+z*z/n
    centro=(p+z*z/(2*n))/den
    raio=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    ep=y.std(ddof=1)/np.sqrt(n)
    linhas.append((n,y.mean(),ep,p,centro-raio,centro+raio))
with open('cap15_convergencia.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['N','VPL_medio','EP','P_perda','Wilson_inf','Wilson_sup'])
    w.writerows(linhas)
plt.semilogx([r[0] for r in linhas],[r[1] for r in linhas],'o-')
plt.axhline(mu,linestyle='--',label='E[VPL] do modelo')
plt.xlabel('Cenarios (N)');plt.ylabel('VPL medio (R$)')
plt.legend();plt.tight_layout();plt.savefig('cap15_convergencia.png')
plt.close()
print('CSV/PNG salvos; a incerteza de modelo permanece.')
